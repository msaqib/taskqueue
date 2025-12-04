"""
Data Storage using MongoDB for storing scraped web pages.
"""
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, ConnectionFailure
from datetime import datetime
from config import Config
import logging

logger = logging.getLogger(__name__)


class DataStorage:
    """Manages data storage in MongoDB for scraped web pages."""
    
    def __init__(self, mongo_client=None):
        """
        Initialize the data storage.
        
        Args:
            mongo_client: Optional MongoClient instance. If not provided, creates a new one.
        """
        if mongo_client is None:
            try:
                self.mongo_client = MongoClient(Config.MONGODB_URI)
                # Test connection
                self.mongo_client.admin.command('ping')
            except ConnectionFailure as e:
                logger.error(f"Failed to connect to MongoDB: {e}")
                raise
        
        self.db = self.mongo_client[Config.MONGODB_DB_NAME]
        self.collection = self.db.scraped_pages
        
        # Create indexes for better query performance
        self._create_indexes()
    
    def _create_indexes(self):
        """Create database indexes for efficient queries."""
        try:
            # Unique index on URL to prevent duplicates
            self.collection.create_index("url", unique=True)
            # Index on timestamp for time-based queries
            self.collection.create_index("timestamp")
            # Index on worker_id if you want to track which worker scraped what
            self.collection.create_index("worker_id")
        except Exception as e:
            logger.warning(f"Error creating indexes (may already exist): {e}")
    
    def store_page(self, url: str, content: dict, worker_id: str = None, metadata: dict = None) -> bool:
        """
        Store a scraped web page.
        
        Args:
            url: The URL of the scraped page
            content: Dictionary containing scraped data (e.g., {'html': ..., 'title': ..., etc.})
            worker_id: Optional identifier for the worker that scraped this page
            metadata: Optional additional metadata
            
        Returns:
            True if successfully stored, False otherwise
        """
        try:
            document = {
                'url': url,
                'content': content,
                'timestamp': datetime.utcnow(),
                'worker_id': worker_id,
                'metadata': metadata or {}
            }
            
            self.collection.insert_one(document)
            logger.info(f"Stored page: {url}")
            return True
            
        except DuplicateKeyError:
            logger.warning(f"Duplicate URL, skipping: {url}")
            return False
        except Exception as e:
            logger.error(f"Error storing page {url}: {e}")
            return False
    
    def get_page(self, url: str) -> dict:
        """
        Retrieve a stored page by URL.
        
        Args:
            url: The URL to retrieve
            
        Returns:
            Dictionary containing the stored page data, or None if not found
        """
        try:
            document = self.collection.find_one({'url': url})
            if document:
                # Convert ObjectId to string for JSON serialization
                document['_id'] = str(document['_id'])
            return document
        except Exception as e:
            logger.error(f"Error retrieving page {url}: {e}")
            return None
    
    def get_pages_by_worker(self, worker_id: str, limit: int = 100) -> list:
        """
        Get pages scraped by a specific worker.
        
        Args:
            worker_id: The worker identifier
            limit: Maximum number of pages to return
            
        Returns:
            List of page documents
        """
        try:
            cursor = self.collection.find({'worker_id': worker_id}).limit(limit).sort('timestamp', -1)
            pages = []
            for doc in cursor:
                doc['_id'] = str(doc['_id'])
                pages.append(doc)
            return pages
        except Exception as e:
            logger.error(f"Error retrieving pages for worker {worker_id}: {e}")
            return []
    
    def get_recent_pages(self, limit: int = 100) -> list:
        """
        Get recently scraped pages.
        
        Args:
            limit: Maximum number of pages to return
            
        Returns:
            List of page documents, sorted by timestamp (newest first)
        """
        try:
            cursor = self.collection.find().limit(limit).sort('timestamp', -1)
            pages = []
            for doc in cursor:
                doc['_id'] = str(doc['_id'])
                pages.append(doc)
            return pages
        except Exception as e:
            logger.error(f"Error retrieving recent pages: {e}")
            return []
    
    def get_total_count(self) -> int:
        """
        Get the total number of stored pages.
        
        Returns:
            Total count of stored pages
        """
        try:
            return self.collection.count_documents({})
        except Exception as e:
            logger.error(f"Error getting page count: {e}")
            return 0
    
    def delete_page(self, url: str) -> bool:
        """
        Delete a stored page by URL.
        
        Args:
            url: The URL to delete
            
        Returns:
            True if successfully deleted, False otherwise
        """
        try:
            result = self.collection.delete_one({'url': url})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting page {url}: {e}")
            return False

