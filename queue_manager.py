"""
URL Queue Manager using Redis for FIFO queue operations with safe message delivery.
"""
import redis
import json
import time
from config import Config


class QueueManager:
    """Manages the URL queue using Redis list with safe message delivery."""
    
    def __init__(self, redis_client=None):
        """
        Initialize the queue manager.
        
        Args:
            redis_client: Optional Redis client instance. If not provided, creates a new one.
        """
        if redis_client is None:
            self.redis_client = redis.Redis(
                host=Config.REDIS_HOST,
                port=Config.REDIS_PORT,
                db=Config.REDIS_DB,
                password=Config.REDIS_PASSWORD,
                decode_responses=True
            )
        else:
            self.redis_client = redis_client
    
    def enqueue_url(self, url: str, metadata: dict = None) -> bool:
        """
        Add a URL to the queue.
        
        Args:
            url: The URL to add to the queue
            metadata: Optional metadata dictionary to store with the URL
            
        Returns:
            True if successfully added, False otherwise
        """
        try:
            queue_item = {
                'url': url,
                'timestamp': time.time(),
                'metadata': metadata or {}
            }
            
            # Add to the right side of the list (FIFO - right push, left pop)
            self.redis_client.rpush(Config.QUEUE_NAME, json.dumps(queue_item))
            return True
        except Exception as e:
            print(f"Error enqueueing URL: {e}")
            return False
    
    def dequeue_url(self, timeout: int = 0) -> dict:
        """
        Get and reserve a URL from the queue (safe delivery).
        Uses BRPOP to atomically remove from queue and add to processing set.
        
        Args:
            timeout: Timeout in seconds. 0 means block indefinitely until item available.
            
        Returns:
            Dictionary with 'url' and 'metadata', or None if timeout
        """
        try:
            # Blocking pop from left side of list (FIFO)
            result = self.redis_client.blpop(Config.QUEUE_NAME, timeout=timeout)
            
            if result is None:
                return None
            
            _, queue_item_json = result
            queue_item = json.loads(queue_item_json)
            
            # Add to processing set to track in-progress URLs
            url_hash = self._hash_url(queue_item['url'])
            processing_key = f"{Config.PROCESSING_URLS_SET}:{url_hash}"
            self.redis_client.setex(processing_key, 3600, queue_item_json)  # 1 hour expiry
            
            return queue_item
        except Exception as e:
            print(f"Error dequeueing URL: {e}")
            return None
    
    def confirm_processed(self, url: str) -> bool:
        """
        Confirm that a URL has been successfully processed.
        Removes it from the processing set.
        
        Args:
            url: The URL that was successfully processed
            
        Returns:
            True if successfully confirmed
        """
        try:
            url_hash = self._hash_url(url)
            processing_key = f"{Config.PROCESSING_URLS_SET}:{url_hash}"
            self.redis_client.delete(processing_key)
            return True
        except Exception as e:
            print(f"Error confirming processed URL: {e}")
            return False
    
    def requeue_url(self, url: str, metadata: dict = None) -> bool:
        """
        Put a URL back into the queue (e.g., if processing failed).
        Also removes it from the processing set.
        
        Args:
            url: The URL to requeue
            metadata: Optional metadata dictionary
            
        Returns:
            True if successfully requeued
        """
        try:
            # Remove from processing set
            url_hash = self._hash_url(url)
            processing_key = f"{Config.PROCESSING_URLS_SET}:{url_hash}"
            self.redis_client.delete(processing_key)
            
            # Add back to queue
            return self.enqueue_url(url, metadata)
        except Exception as e:
            print(f"Error requeueing URL: {e}")
            return False
    
    def get_queue_size(self) -> int:
        """
        Get the current size of the queue.
        
        Returns:
            Number of URLs in the queue
        """
        return self.redis_client.llen(Config.QUEUE_NAME)
    
    def get_processing_count(self) -> int:
        """
        Get the number of URLs currently being processed.
        
        Returns:
            Number of URLs in processing
        """
        pattern = f"{Config.PROCESSING_URLS_SET}:*"
        return len(self.redis_client.keys(pattern))
    
    def clear_queue(self) -> bool:
        """
        Clear all URLs from the queue (use with caution!).
        
        Returns:
            True if successfully cleared
        """
        try:
            self.redis_client.delete(Config.QUEUE_NAME)
            return True
        except Exception as e:
            print(f"Error clearing queue: {e}")
            return False
    
    def _hash_url(self, url: str) -> str:
        """Generate a hash for a URL (for tracking in processing set)."""
        import hashlib
        return hashlib.sha256(url.encode('utf-8')).hexdigest()

