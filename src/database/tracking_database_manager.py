"""
TrackingDatabaseManager for production usage monitoring.
Tracks conversations and messages to Google Firestore.
"""
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
import uuid
from google.cloud import firestore
from src.secrets import get_environment, SecretsManager
from src.utils.logger import log


class TrackingDatabaseManager:
    """
    Manages connections to Google Firestore for usage tracking.
    Only tracks data in production environment.
    """
    
    def __init__(self):
        """Initialize database manager. Only active in production."""
        self.environment = get_environment()
        self.enabled = self.environment == 'production'
        self.secrets_manager = SecretsManager()

        log(f"🛤 TrackingDatabaseManager initialized. Enabled: {self.enabled} (env: {self.environment})", True)
        
        if self.enabled:
            self.project_id = self.secrets_manager.project_id
            
            if not self.project_id:
                log("🛤❌ Missing GOOGLE_CLOUD_PROJECT_ID. Tracking disabled.", True)
                self.enabled = False
            else:
                try:
                    self.db = firestore.Client(project=self.project_id)
                    # Test connection
                    self.db.collection('_test').limit(1).get()
                    log("🛤 Successfully connected to Firestore", True)
                except Exception as e:
                    log(f"🛤❌ Failed to initialize Firestore connection: {e}", True)
                    self.enabled = False
        
        log(f"🛤 TrackingDatabaseManager initialized. Enabled: {self.enabled} (env: {self.environment})", True)
    
    def is_enabled(self) -> bool:
        """Check if tracking is enabled."""
        return self.enabled
    
    def start_conversation(self, thread_id: str, client_ip: Optional[str] = None, 
                          user_agent: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None):
        """
        Start a new conversation or update existing one.
        """
        if not self.enabled:
            return None
        
        try:
            conversation_ref = self.db.collection('conversations').document(thread_id)
            conversation_doc = conversation_ref.get()
            
            current_time = datetime.now(timezone.utc)
            
            if conversation_doc.exists:
                # Update last_activity_at
                conversation_ref.update({
                    'last_activity_at': current_time
                })
                log(f"🛤 Updated existing conversation: {thread_id}", False)
                return
            
            # Create new conversation
            conversation_data = {
                'thread_id': thread_id,
                'client_ip': client_ip,
                'user_agent': user_agent,
                'environment': self.environment,
                'started_at': current_time,
                'last_activity_at': current_time,
                'total_messages': 0,
                'total_tool_calls': 0,
                'metadata': metadata or {}
            }
            
            conversation_ref.set(conversation_data)
            log(f"🛤 Started new conversation: {thread_id}", False)
                
        except Exception as e:
            log(f"🛤❌ Failed to start conversation: {e}", True)
    
    def log_message(self, thread_id: str, message_type: str, 
                   content: Optional[str] = None, tool_name: Optional[str] = None, 
                   tool_args: Optional[Dict[str, Any]] = None, has_error: bool = False,
                   error_message: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None):
        """Log a message/event to Firestore."""
        if not self.enabled:
            return
        
        try:
            # Create message document
            message_id = str(uuid.uuid4())
            message_data = {
                'thread_id': thread_id,
                'message_type': message_type,
                'content': content,
                'tool_name': tool_name,
                'tool_args': tool_args,
                'has_error': has_error,
                'error_message': error_message,
                'created_at': datetime.now(timezone.utc),
                'metadata': metadata or {}
            }
            
            # Store message in subcollection
            message_ref = (self.db
                          .collection('conversations')
                          .document(thread_id)
                          .collection('messages')
                          .document(message_id))
            message_ref.set(message_data)
            
            # Update conversation counters
            conversation_ref = self.db.collection('conversations').document(thread_id)
            
            # Use transaction to safely update counters
            @firestore.transactional
            def update_conversation_stats(transaction, conv_ref):
                conversation = conv_ref.get(transaction=transaction)
                if conversation.exists:
                    data = conversation.to_dict()
                    updates = {
                        'last_activity_at': datetime.now(timezone.utc),
                        'total_messages': data.get('total_messages', 0) + 1
                    }
                    if message_type == 'tool_call':
                        updates['total_tool_calls'] = data.get('total_tool_calls', 0) + 1
                    
                    transaction.update(conv_ref, updates)
            
            transaction = self.db.transaction()
            update_conversation_stats(transaction, conversation_ref)
            
            log(f"🛤 Logged message: {message_type} for conversation {thread_id}", False)
                
        except Exception as e:
            log(f"🛤❌ Failed to log message: {e}", True)
    
    def get_conversation_stats(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get stats for a conversation."""
        if not self.enabled:
            return None
        
        try:
            conversation_ref = self.db.collection('conversations').document(thread_id)
            conversation_doc = conversation_ref.get()
            
            if not conversation_doc.exists:
                return None
            
            conversation_data = conversation_doc.to_dict()
            
            # Get message counts from subcollection
            messages_ref = conversation_ref.collection('messages')
            
            # Count different message types
            total_messages = len(messages_ref.get())
            tool_calls = len(messages_ref.where('message_type', '==', 'tool_call').get())
            errors = len(messages_ref.where('has_error', '==', True).get())
            
            return {
                'thread_id': conversation_data.get('thread_id'),
                'started_at': conversation_data.get('started_at'),
                'last_activity_at': conversation_data.get('last_activity_at'),
                'total_messages': conversation_data.get('total_messages', 0),
                'total_tool_calls': conversation_data.get('total_tool_calls', 0),
                'actual_messages': total_messages,
                'actual_tool_calls': tool_calls,
                'error_count': errors,
                'client_ip': conversation_data.get('client_ip'),
                'user_agent': conversation_data.get('user_agent'),
                'environment': conversation_data.get('environment')
            }
                
        except Exception as e:
            log(f"🛤❌ Failed to get conversation stats: {e}", True)
            return None
    
    def get_recent_conversations(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent conversations for analytics."""
        if not self.enabled:
            return []
        
        try:
            conversations_ref = (self.db
                               .collection('conversations')
                               .order_by('started_at', direction=firestore.Query.DESCENDING)
                               .limit(limit))
            
            conversations = []
            for doc in conversations_ref.stream():
                data = doc.to_dict()
                conversations.append(data)
            
            return conversations
                
        except Exception as e:
            log(f"🛤❌ Failed to get recent conversations: {e}", True)
            return []
    
    def close(self):
        """Close database connections (no-op for Firestore)."""
        pass
