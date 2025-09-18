import os
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional, List
from google.cloud import storage
from google.cloud.exceptions import NotFound
from src.secrets import get_environment

logger = logging.getLogger(__name__)

class StorageManager:
    """
    Manages storage operations with automatic switching between local and GCS.
    
    Detects environment based on Cloud Run environment variables.
    Reference: https://cloud.google.com/run/docs/container-contract
    """
    
    def __init__(self, bucket_name: Optional[str] = None, local_path: str = "/data/sf_datasets"):
        """
        Initialize StorageManager with automatic environment detection.
        
        Args:
            bucket_name: GCS bucket name (required for production)
            local_path: Local directory path for development
        """
        self.local_path = Path("/data/sf_datasets")
        # TODO - dont hardcode?
        self.bucket_name = " data-analysis-agent-472416-sf-agent-data"
        
        # Detect if running in Cloud Run using K_SERVICE environment variable
        # Reference: https://cloud.google.com/run/docs/container-contract#env-vars

        # TODO - how to not hardcode this? cooridnate wit hthe secrets manager?
        self.is_cloud_run = get_environment() == "production"

        print("🪣 Is cloud run: ", self.is_cloud_run)
        print("🪣 Bucket name: ", self.bucket_name)
        print("🪣 Local path: ", self.local_path)
        if self.is_cloud_run:
            if not self.bucket_name:
                raise ValueError("GCS_BUCKET_NAME environment variable must be set in Cloud Run")
            
            # Initialize GCS client - will use default credentials in Cloud Run
            # Reference: https://cloud.google.com/run/docs/securing/service-identity
            self.client = storage.Client()
            self.bucket = self.client.bucket(self.bucket_name)
            print(f"🪣 Created bucket: {self.bucket}")
            print("🪣 Bucket name: ", self.bucket_name) 

            logger.info(f"StorageManager initialized for Cloud Run with bucket: {self.bucket_name}")
            logger.info(f"Service: {os.getenv('K_SERVICE')}, Revision: {os.getenv('K_REVISION')}")
        else:
            # Local development mode
            self.local_path.mkdir(parents=True, exist_ok=True)
            self.client = None
            self.bucket = None
            logger.info(f"StorageManager initialized for local development at: {self.local_path}")
    
    def save_json(self, data: Any, filename: str, folder: str = "") -> str:
        """
        Save JSON data to storage (local or GCS).
        
        Args:
            data: Data to save (must be JSON serializable)
            filename: Name of the file (without .json extension if not provided)
            folder: Optional folder/prefix for organization
        
        Returns:
            Path or GCS URI where data was saved
        """
        if not filename.endswith('.json'):
            filename = f"{filename}.json"
        
        json_data = json.dumps(data, indent=2)
        
        if self.is_cloud_run:
            # Save to GCS
            blob_path = f"{folder}/{filename}" if folder else filename
            print(f"🪣 Bucket path: {blob_path}")
            blob = self.bucket.blob(blob_path)
            print(f"🪣 Blob: {blob}")
            blob.upload_from_string(
                json_data,
                content_type='application/json'
            )
            print(f"🪣 Blob uploaded")
            
            uri = f"gs://{self.bucket_name}/{blob_path}"
            logger.info(f"Saved to GCS: {uri}")
            return uri
        else:
            # Save locally
            file_path = self.local_path / folder / filename if folder else self.local_path / filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'w') as f:
                f.write(json_data)
            
            logger.info(f"Saved locally: {file_path}")
            return str(file_path)
    
    def read_json(self, filename: str, folder: str = "") -> Dict[str, Any]:
        """
        Read JSON data from storage (local or GCS).
        
        Args:
            filename: Name of the file
            folder: Optional folder/prefix
        
        Returns:
            Parsed JSON data
        
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        if not filename.endswith('.json'):
            filename = f"{filename}.json"
        
        if self.is_cloud_run:
            # Read from GCS
            blob_path = f"{folder}/{filename}" if folder else filename
            blob = self.bucket.blob(blob_path)
            
            try:
                content = blob.download_as_text()
                logger.info(f"Read from GCS: gs://{self.bucket_name}/{blob_path}")
                return json.loads(content)
            except NotFound:
                raise FileNotFoundError(f"File not found in GCS: gs://{self.bucket_name}/{blob_path}")
        else:
            # Read locally
            file_path = self.local_path / folder / filename if folder else self.local_path / filename
            
            if not file_path.exists():
                raise FileNotFoundError(f"File not found locally: {file_path}")
            
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            logger.info(f"Read locally: {file_path}")
            return data
    
    # TODO - consider if list, delete, and exists are needed
    def list_files(self, prefix: str = "", suffix: str = ".json") -> List[str]:
        """
        List files in storage.
        
        Args:
            prefix: Optional prefix/folder to filter
            suffix: File extension to filter (default: .json)
        
        Returns:
            List of file paths/names
        """
        if self.is_cloud_run:
            # List from GCS
            blobs = self.bucket.list_blobs(prefix=prefix)
            files = [blob.name for blob in blobs if blob.name.endswith(suffix)]
            logger.info(f"Listed {len(files)} files from GCS with prefix '{prefix}'")
            return files
        else:
            # List locally
            search_path = self.local_path / prefix if prefix else self.local_path
            files = []
            if search_path.exists():
                files = [str(f.relative_to(self.local_path)) 
                        for f in search_path.rglob(f"*{suffix}")]
            logger.info(f"Listed {len(files)} files locally from {search_path}")
            return files
    
    def delete_file(self, filename: str, folder: str = "") -> bool:
        """
        Delete a file from storage.
        
        Args:
            filename: Name of the file
            folder: Optional folder/prefix
        
        Returns:
            True if deleted, False if file didn't exist
        """
        if not filename.endswith('.json'):
            filename = f"{filename}.json"
        
        if self.is_cloud_run:
            # Delete from GCS
            blob_path = f"{folder}/{filename}" if folder else filename
            blob = self.bucket.blob(blob_path)
            
            if blob.exists():
                blob.delete()
                logger.info(f"Deleted from GCS: gs://{self.bucket_name}/{blob_path}")
                return True
            return False
        else:
            # Delete locally
            file_path = self.local_path / folder / filename if folder else self.local_path / filename
            
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted locally: {file_path}")
                return True
            return False
    
    def file_exists(self, filename: str, folder: str = "") -> bool:
        """
        Check if a file exists in storage.
        
        Args:
            filename: Name of the file
            folder: Optional folder/prefix
        
        Returns:
            True if file exists, False otherwise
        """
        if not filename.endswith('.json'):
            filename = f"{filename}.json"
        
        if self.is_cloud_run:
            blob_path = f"{folder}/{filename}" if folder else filename
            blob = self.bucket.blob(blob_path)
            return blob.exists()
        else:
            file_path = self.local_path / folder / filename if folder else self.local_path / filename
            return file_path.exists()