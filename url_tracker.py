"""
Visited URL Tracker using Redis for deduplication.
"""
import hashlib
import redis
from config import Config


class URLTracker:
    """Tracks visited URLs using Redis to prevent duplicate scraping."""
    
    def __init__(self, redis_client=None):
        """
        Initialize the URL tracker.
        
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
    
    def _hash_url(self, url: str) -> str:
        """
        Generate a hash for a URL.
        
        Args:
            url: The URL to hash
            
        Returns:
            SHA256 hash of the URL
        """
        return hashlib.sha256(url.encode('utf-8')).hexdigest()
    
    def is_visited(self, url: str) -> bool:
        """
        Check if a URL has been visited.
        
        Args:
            url: The URL to check
            
        Returns:
            True if URL has been visited, False otherwise
        """
        url_hash = self._hash_url(url)
        return self.redis_client.exists(f"{Config.VISITED_URLS_SET}:{url_hash}") > 0
    
    def mark_visited(self, url: str) -> bool:
        """
        Mark a URL as visited.
        
        Args:
            url: The URL to mark as visited
            
        Returns:
            True if successfully marked, False if already exists
        """
        url_hash = self._hash_url(url)
        key = f"{Config.VISITED_URLS_SET}:{url_hash}"
        
        # Use SETNX to only set if not exists
        result = self.redis_client.setnx(key, url)
        
        if result:
            # Set expiration (optional, remove if you want permanent tracking)
            # self.redis_client.expire(key, 86400 * 30)  # 30 days
        
        return result
    
    def mark_batch_visited(self, urls: list) -> int:
        """
        Mark multiple URLs as visited in batch.
        
        Args:
            urls: List of URLs to mark as visited
            
        Returns:
            Number of URLs successfully marked (not previously visited)
        """
        pipeline = self.redis_client.pipeline()
        
        for url in urls:
            url_hash = self._hash_url(url)
            key = f"{Config.VISITED_URLS_SET}:{url_hash}"
            pipeline.setnx(key, url)
        
        results = pipeline.execute()
        return sum(1 for r in results if r)
    
    def get_count(self) -> int:
        """
        Get the total count of visited URLs.
        
        Returns:
            Number of visited URLs
        """
        pattern = f"{Config.VISITED_URLS_SET}:*"
        return len(self.redis_client.keys(pattern))

