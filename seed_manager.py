"""
Seed URL Manager/Fetcher for initializing the crawling process.
"""
from urllib.parse import urlparse
import logging
from url_tracker import URLTracker
from queue_manager import QueueManager
from config import Config

logger = logging.getLogger(__name__)


class SeedManager:
    """Manages seed URLs and initializes the crawling process."""
    
    def __init__(self, url_tracker: URLTracker = None, queue_manager: QueueManager = None):
        """
        Initialize the seed manager.
        
        Args:
            url_tracker: URLTracker instance for checking visited URLs
            queue_manager: QueueManager instance for adding URLs to queue
        """
        self.url_tracker = url_tracker or URLTracker()
        self.queue_manager = queue_manager or QueueManager()
    
    def _is_valid_url(self, url: str) -> bool:
        """
        Validate if a URL is properly formatted.
        
        Args:
            url: The URL to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not url or not isinstance(url, str):
            return False
        
        if len(url) > Config.MAX_URL_LENGTH:
            logger.warning(f"URL too long: {len(url)} characters")
            return False
        
        try:
            result = urlparse(url)
            # Check if URL has at least scheme and netloc
            return all([result.scheme in ['http', 'https'], result.netloc])
        except Exception as e:
            logger.error(f"Error validating URL {url}: {e}")
            return False
    
    def add_seed_url(self, url: str, metadata: dict = None, check_visited: bool = True) -> dict:
        """
        Add a single seed URL to the queue if not already visited.
        
        Args:
            url: The seed URL to add
            metadata: Optional metadata dictionary
            check_visited: Whether to check if URL has been visited before
            
        Returns:
            Dictionary with 'success', 'message', and 'url' keys
        """
        # Validate URL
        if not self._is_valid_url(url):
            return {
                'success': False,
                'message': 'Invalid URL format',
                'url': url
            }
        
        # Check if already visited
        if check_visited and self.url_tracker.is_visited(url):
            return {
                'success': False,
                'message': 'URL already visited',
                'url': url
            }
        
        # Add to queue
        if self.queue_manager.enqueue_url(url, metadata):
            # Mark as visited to prevent immediate re-queueing
            self.url_tracker.mark_visited(url)
            
            return {
                'success': True,
                'message': 'Seed URL added to queue',
                'url': url
            }
        else:
            return {
                'success': False,
                'message': 'Failed to add URL to queue',
                'url': url
            }
    
    def add_seed_urls(self, urls: list, metadata: dict = None, check_visited: bool = True) -> dict:
        """
        Add multiple seed URLs to the queue.
        
        Args:
            urls: List of seed URLs to add
            metadata: Optional metadata dictionary (applied to all URLs)
            check_visited: Whether to check if URLs have been visited before
            
        Returns:
            Dictionary with statistics: 'total', 'added', 'skipped', 'failed', 'results'
        """
        results = {
            'total': len(urls),
            'added': 0,
            'skipped': 0,
            'failed': 0,
            'results': []
        }
        
        for url in urls:
            result = self.add_seed_url(url, metadata, check_visited)
            results['results'].append(result)
            
            if result['success']:
                results['added'] += 1
            elif result['message'] == 'URL already visited':
                results['skipped'] += 1
            else:
                results['failed'] += 1
        
        logger.info(f"Seed URLs processed: {results['added']} added, {results['skipped']} skipped, {results['failed']} failed")
        
        return results
    
    def filter_new_urls(self, urls: list) -> list:
        """
        Filter out URLs that have already been visited.
        
        Args:
            urls: List of URLs to filter
            
        Returns:
            List of URLs that haven't been visited yet
        """
        new_urls = []
        for url in urls:
            if self._is_valid_url(url) and not self.url_tracker.is_visited(url):
                new_urls.append(url)
        
        return new_urls

