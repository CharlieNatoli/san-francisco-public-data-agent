"""
Rate limiter for production usage limits using Firestore.
Fails loudly if configuration is missing.
"""
from datetime import datetime, timezone, date
from typing import Optional, Dict, Any
from google.cloud import firestore
from google.api_core import exceptions as firestore_exceptions
from src.secrets import get_environment, SecretsManager
from src.utils.logger import log


class RateLimitExceeded(Exception):
    """Exception raised when rate limit is exceeded."""
    def __init__(self, ip_address: str, daily_limit: int, reset_time: str):
        self.ip_address = ip_address
        self.daily_limit = daily_limit
        self.reset_time = reset_time
        super().__init__(f"Rate limit exceeded for {ip_address}. Limit: {daily_limit} requests per day. Resets at {reset_time}")


class RateLimiter:
    """
    Firestore-based rate limiter for production usage.
    Only active in production environment.
    """
    
    def __init__(self, daily_limit: int = 2):
        """Initialize rate limiter."""
        self.environment = get_environment()
        self.enabled = self.environment == 'production'
        self.daily_limit = daily_limit
        self.secrets_manager = SecretsManager()
        
        log(f"🚦 RateLimiter initialized. Enabled: {self.enabled} (env: {self.environment})", True)
        
        if self.enabled:
            # FAIL LOUDLY if configuration is missing
            if not self.secrets_manager.project_id:
                raise ValueError("🚦❌ GOOGLE_CLOUD_PROJECT_ID is required for rate limiting in production")
            
            try:
                self.db = firestore.Client(project=self.secrets_manager.project_id)
                # Test connection - FAIL LOUDLY if not accessible
                self.db.collection('_test').limit(1).get()
                log("🚦 Successfully connected to Firestore for rate limiting", True)
            except Exception as e:
                # FAIL LOUDLY - don't allow requests if rate limiting is broken
                raise RuntimeError(f"🚦❌ Failed to initialize Firestore for rate limiting: {e}")
    
    def is_enabled(self) -> bool:
        """Check if rate limiting is enabled."""
        return self.enabled
    
    async def check_and_increment(self, ip_address: str) -> None:
        """
        Check if IP is within rate limit and increment counter.
        
        Args:
            ip_address: Client IP address
            
        Raises:
            RateLimitExceeded: If rate limit is exceeded
            RuntimeError: If Firestore operations fail
        """
        if not self.enabled:
            return  # Skip in development
        
        if not ip_address:
            log("🚦 No IP address provided, allowing request", False)
            return  # Allow if no IP (shouldn't happen but be defensive)
        
        today = date.today().isoformat()  # "2025-01-15"
        
        try:
            # Use transaction for atomic read-modify-write
            @firestore.transactional
            def update_rate_limit(transaction, doc_ref):
                doc = doc_ref.get(transaction=transaction)
                current_time = datetime.now(timezone.utc)
                
                if not doc.exists:
                    # First request from this IP today
                    transaction.set(doc_ref, {
                        'ip_address': ip_address,
                        'daily_count': 1,
                        'date': today,
                        'first_request_at': current_time,
                        'last_request_at': current_time
                    })
                    log(f"🚦 First request from {ip_address} today", False)
                    return
                
                data = doc.to_dict()
                
                # Check if it's a new day (reset counter)
                if data.get('date') != today:
                    transaction.update(doc_ref, {
                        'daily_count': 1,
                        'date': today,
                        'first_request_at': current_time,
                        'last_request_at': current_time
                    })
                    log(f"🚦 Reset counter for {ip_address} (new day)", False)
                    return
                
                # Same day - check limit
                current_count = data.get('daily_count', 0)
                
                if current_count >= self.daily_limit:
                    # Rate limit exceeded
                    reset_time = "midnight UTC"  # Could make this more precise
                    raise RateLimitExceeded(ip_address, self.daily_limit, reset_time)
                
                # Increment counter
                transaction.update(doc_ref, {
                    'daily_count': current_count + 1,
                    'last_request_at': current_time
                })
                log(f"🚦 Request {current_count + 1}/{self.daily_limit} from {ip_address}", False)
            
            # Execute transaction
            doc_ref = self.db.collection('rate_limits').document(ip_address)
            transaction = self.db.transaction()
            update_rate_limit(transaction, doc_ref)
            
        except RateLimitExceeded:
            # Re-raise rate limit exceptions
            raise
        except Exception as e:
            # FAIL LOUDLY for any other Firestore errors
            log(f"🚦❌ Rate limiting failed for {ip_address}: {e}", True)
            raise RuntimeError(f"Rate limiting system failure: {e}")
    
    def get_usage_stats(self, ip_address: str) -> Optional[Dict[str, Any]]:
        """Get current usage stats for an IP address."""
        if not self.enabled:
            return None
        
        try:
            doc_ref = self.db.collection('rate_limits').document(ip_address)
            doc = doc_ref.get()
            
            if not doc.exists:
                return {
                    'ip_address': ip_address,
                    'daily_count': 0,
                    'daily_limit': self.daily_limit,
                    'remaining': self.daily_limit,
                    'date': date.today().isoformat()
                }
            
            data = doc.to_dict()
            current_count = data.get('daily_count', 0)
            
            return {
                'ip_address': ip_address,
                'daily_count': current_count,
                'daily_limit': self.daily_limit,
                'remaining': max(0, self.daily_limit - current_count),
                'date': data.get('date'),
                'first_request_at': data.get('first_request_at'),
                'last_request_at': data.get('last_request_at')
            }
            
        except Exception as e:
            log(f"🚦❌ Failed to get usage stats for {ip_address}: {e}", True)
            return None


# Global instance for the application
rate_limiter = RateLimiter()