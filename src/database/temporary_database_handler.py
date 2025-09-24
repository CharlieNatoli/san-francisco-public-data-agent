"""
Temporary Database Handler for session-specific SQLite databases.
Each chat session gets its own temporary database for data analysis.
"""
import sqlite3
import tempfile
import os
import threading
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
import json
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)

def get_environment():
    """Get current environment (imported from secrets.py typically)"""
    return os.environ.get('ENVIRONMENT', 'development')


class TemporaryDatabaseHandler:
    """
    Manages temporary SQLite databases for individual chat sessions.
    Each thread_id gets its own isolated database.
    """
    
    # Class-level storage for instances
    _instances: Dict[str, 'TemporaryDatabaseHandler'] = {}
    _last_accessed: Dict[str, datetime] = {}
    _lock = threading.Lock()
    
    @classmethod
    def get_or_create(cls, thread_id: str) -> 'TemporaryDatabaseHandler':
        """
        Factory method to get existing instance or create new one.
        Ensures one database per thread_id across all API calls.
        """
        with cls._lock:
            if thread_id not in cls._instances:
                cls._instances[thread_id] = cls(thread_id)
                logger.info(f"Created new database handler for thread: {thread_id}")
            
            cls._last_accessed[thread_id] = datetime.now()
            return cls._instances[thread_id]
    
    @classmethod
    async def cleanup_old_sessions(cls, max_age_hours: int = 24):
        """
        Clean up sessions older than max_age_hours.
        Called periodically by background task.
        """
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        threads_to_remove = []
        
        with cls._lock:
            for thread_id, last_access in list(cls._last_accessed.items()):
                if last_access < cutoff:
                    threads_to_remove.append(thread_id)
            
            for thread_id in threads_to_remove:
                try:
                    if thread_id in cls._instances:
                        cls._instances[thread_id].close_connection()
                        # Clean up temp file if it exists
                        if hasattr(cls._instances[thread_id], 'db_path'):
                            db_path = cls._instances[thread_id].db_path
                            if db_path and os.path.exists(db_path):
                                os.unlink(db_path)
                                logger.info(f"Deleted temp database file: {db_path}")
                        
                        del cls._instances[thread_id]
                    
                    if thread_id in cls._last_accessed:
                        del cls._last_accessed[thread_id]
                    
                    logger.info(f"Cleaned up session: {thread_id}")
                except Exception as e:
                    logger.error(f"Error cleaning up session {thread_id}: {e}")
        
        if threads_to_remove:
            logger.info(f"Cleaned up {len(threads_to_remove)} old sessions")
    
    @classmethod
    def cleanup_session(cls, thread_id: str):
        """Manually clean up a specific session"""
        with cls._lock:
            if thread_id in cls._instances:
                try:
                    cls._instances[thread_id].close_connection()
                    # Clean up temp file if it exists
                    if hasattr(cls._instances[thread_id], 'db_path'):
                        db_path = cls._instances[thread_id].db_path
                        if db_path and os.path.exists(db_path):
                            os.unlink(db_path)
                    del cls._instances[thread_id]
                    
                    if thread_id in cls._last_accessed:
                        del cls._last_accessed[thread_id]
                    
                    logger.info(f"Manually cleaned up session: {thread_id}")
                except Exception as e:
                    logger.error(f"Error in manual cleanup for {thread_id}: {e}")
    
    def __init__(self, thread_id: str):
        """
        Initialize a new database handler for a specific thread.
        
        Args:
            thread_id: Unique identifier for the chat session
        """
        self.thread_id = thread_id
        self.conn = None
        self.db_path = None
        self._create_connection()
    
    def _create_connection(self):
        """Create SQLite connection with optimized settings"""
        environment = get_environment()
        
        if environment == "production":
            # Use temp file for production (automatically cleaned by OS)
            temp_file = tempfile.NamedTemporaryFile(
                prefix=f"session_{self.thread_id}_",
                suffix=".db",
                delete=False  # We'll manage deletion ourselves
            )
            self.db_path = temp_file.name
            temp_file.close()
            logger.info(f"Production: Created temp database at {self.db_path}")
        else:
            # Use local directory for development (easier debugging)
            db_dir = Path("./databases")
            db_dir.mkdir(exist_ok=True)
            self.db_path = str(db_dir / f"{self.thread_id}.db")
            logger.info(f"Development: Created database at {self.db_path}")
        
        # Create connection
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        
        # Optimize for performance
        self.conn.execute("PRAGMA journal_mode=WAL")  # Better concurrency
        self.conn.execute("PRAGMA synchronous=NORMAL")  # Faster writes
        self.conn.execute("PRAGMA temp_store=MEMORY")  # Temp tables in RAM
        self.conn.row_factory = sqlite3.Row  # Enable column access by name
        
        logger.info(f"Database connection established for thread: {self.thread_id}")
    
    def write_data(self, json_data: Union[List[Dict], Dict], table_name: str) -> bool:
        """
        Write JSON data to a table in the database.
        
        Args:
            json_data: JSON data to write (list of dicts or single dict)
            table_name: Name of the table to create/replace
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure we have a list
            if isinstance(json_data, dict):
                json_data = [json_data]
            
            # Convert to DataFrame for easy SQL writing
            df = pd.DataFrame(json_data)

            # Date handling is done in download_dataset.py before data arrives here
            # Dates are passed as ISO format strings which SQLite handles well

            # Write to SQLite (replace existing table)
            df.to_sql(table_name, self.conn, if_exists='replace', index=False)
            
            # Update last accessed time
            self._update_last_accessed()
            
            logger.info(f"Wrote {len(df)} rows to table '{table_name}' for thread {self.thread_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error writing data to table '{table_name}': {e}")
            return False
    
    def query_data(self, query_text: str) -> Union[List[Dict], str]:
        """
        Execute a SQL query on the database.
        
        Args:
            query_text: SQL query to execute
            
        Returns:
            Query results as list of dicts, or error message
        """
        try:
            # Update last accessed time
            self._update_last_accessed()
            
            # Check if this is a DDL statement (CREATE, DROP, ALTER) or DML without results (INSERT, UPDATE, DELETE)
            query_normalized = query_text.strip().upper()
            is_ddl_or_dml = (
                query_normalized.startswith('CREATE ') or 
                query_normalized.startswith('DROP ') or 
                query_normalized.startswith('ALTER ') or
                query_normalized.startswith('INSERT ') or
                query_normalized.startswith('UPDATE ') or
                query_normalized.startswith('DELETE ')
            )
            
            if is_ddl_or_dml:
                # Use cursor for DDL/DML statements that don't return result sets
                cursor = self.conn.cursor()
                cursor.execute(query_text)
                self.conn.commit()
                
                # Return empty list to indicate success
                logger.info(f"DDL/DML query executed successfully for thread {self.thread_id}")
                return []
            else:
                # Use pandas for SELECT queries that return data
                result_df = pd.read_sql_query(query_text, self.conn)
                
                # Convert to list of dicts for JSON serialization
                results = result_df.to_dict('records')
                
                logger.info(f"Query executed successfully for thread {self.thread_id}, returned {len(results)} rows")
                return results
            
        except Exception as e:
            error_msg = f"Query error: {str(e)}"
            logger.error(f"Query failed for thread {self.thread_id}: {error_msg}")
            return error_msg
    
    def close_connection(self):
        """Close the database connection"""
        if self.conn:
            try:
                self.conn.close()
                logger.info(f"Database connection closed for thread: {self.thread_id}")
            except Exception as e:
                logger.error(f"Error closing connection: {e}")
    
    def _update_last_accessed(self):
        """Update the last accessed time for this thread"""
        with self.__class__._lock:
            self.__class__._last_accessed[self.thread_id] = datetime.now()
    
    @contextmanager
    def transaction(self):
        """Context manager for database transactions"""
        try:
            yield self.conn
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e