import os
from typing import Optional
from google.cloud import secretmanager
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

def get_environment():
    return os.environ.get('ENVIRONMENT', 'production')

class SecretsManager:
    """
    Manages secrets for both local development and Cloud Run environments.
    """
    
    def __init__(self):
        self.environment = get_environment()
        self.project_id = "data-analysis-agent-472416"  ## TODO - how to not hardcode this?
        
        if self.environment == 'production' and self.project_id:
            # Initialize Secret Manager client for production
            self.client = secretmanager.SecretManagerServiceClient()
        else:
            self.client = None
            
    def get_secret(self, secret_id: str, version: str = "latest") -> Optional[str]:
        """
        Retrieves a secret value. Uses Secret Manager in production,
        environment variables in development.
        
        Args:
            secret_id: The ID of the secret
            version: The version of the secret (default: "latest")
            
        Returns:
            The secret value as a string, or None if not found
        """
        
        # In development, use environment variables
        if self.environment == 'development':
            # Try to get from environment variable
            # Convention: SECRET_ID becomes SECRET_ID in env var
            env_var_name = secret_id.upper().replace('-', '_')
            value = os.getenv(env_var_name)
            
            if value is None:
                logger.warning(f"Secret {secret_id} not found in environment variables")
            return value
        
        # In production, use Secret Manager
        elif self.environment == 'production':
            try:
                # Build the resource name
                # Format: projects/{project}/secrets/{secret}/versions/{version}
                name = f"projects/{self.project_id}/secrets/{secret_id}/versions/{version}"

                # print(f"Accessing secret {name}")
                
                # Access the secret version
                response = self.client.access_secret_version(request={"name": name})
                
                # Return the secret payload as a string
                return response.payload.data.decode("UTF-8")
                
            except Exception as e:
                logger.error(f"Error accessing secret {secret_id}: {str(e)}")
                return None
        
        else:
            logger.warning(f"Unknown environment: {self.environment}")
            return None
    

# Create a singleton instance
secrets_manager = SecretsManager()