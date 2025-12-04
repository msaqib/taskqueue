"""
Flask application for the distributed web scraping task queue system.
"""
from flask import Flask, request, jsonify
import logging
from config import Config
from url_tracker import URLTracker
from queue_manager import QueueManager
from storage import DataStorage
from seed_manager import SeedManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize components (shared instances)
try:
    url_tracker = URLTracker()
    queue_manager = QueueManager(url_tracker.redis_client)  # Share Redis client
    data_storage = DataStorage()
    seed_manager = SeedManager(url_tracker, queue_manager)
    logger.info("All components initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize components: {e}")
    raise


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    try:
        # Test Redis connection
        queue_size = queue_manager.get_queue_size()
        visited_count = url_tracker.get_count()
        
        # Test MongoDB connection
        page_count = data_storage.get_total_count()
        
        return jsonify({
            'status': 'healthy',
            'queue_size': queue_size,
            'visited_urls': visited_count,
            'stored_pages': page_count
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500


# Seed URL Management Endpoints

@app.route('/api/seeds', methods=['POST'])
def add_seed_url():
    """Add a single seed URL to the queue."""
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: url'
            }), 400
        
        url = data['url']
        metadata = data.get('metadata', {})
        check_visited = data.get('check_visited', True)
        
        result = seed_manager.add_seed_url(url, metadata, check_visited)
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error adding seed URL: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/seeds/batch', methods=['POST'])
def add_seed_urls():
    """Add multiple seed URLs to the queue."""
    try:
        data = request.get_json()
        
        if not data or 'urls' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: urls'
            }), 400
        
        urls = data['urls']
        if not isinstance(urls, list):
            return jsonify({
                'success': False,
                'error': 'urls must be a list'
            }), 400
        
        metadata = data.get('metadata', {})
        check_visited = data.get('check_visited', True)
        
        result = seed_manager.add_seed_urls(urls, metadata, check_visited)
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error adding seed URLs: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# Queue Management Endpoints (for workers)

@app.route('/api/queue/dequeue', methods=['POST'])
def dequeue_url():
    """
    Dequeue a URL from the queue (for worker nodes).
    Returns a URL and marks it as processing.
    """
    try:
        data = request.get_json() or {}
        timeout = int(data.get('timeout', 0))
        
        queue_item = queue_manager.dequeue_url(timeout)
        
        if queue_item is None:
            return jsonify({
                'success': False,
                'message': 'No URLs available in queue'
            }), 204  # No Content
        
        return jsonify({
            'success': True,
            'data': queue_item
        }), 200
        
    except Exception as e:
        logger.error(f"Error dequeuing URL: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queue/confirm', methods=['POST'])
def confirm_processed():
    """
    Confirm that a URL has been successfully processed (for worker nodes).
    Removes it from the processing set.
    """
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: url'
            }), 400
        
        url = data['url']
        
        if queue_manager.confirm_processed(url):
            return jsonify({
                'success': True,
                'message': 'URL processing confirmed'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to confirm processing'
            }), 500
        
    except Exception as e:
        logger.error(f"Error confirming processed URL: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queue/requeue', methods=['POST'])
def requeue_url():
    """
    Put a URL back into the queue (e.g., if processing failed).
    For worker nodes to use when they encounter errors.
    """
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: url'
            }), 400
        
        url = data['url']
        metadata = data.get('metadata', {})
        
        if queue_manager.requeue_url(url, metadata):
            return jsonify({
                'success': True,
                'message': 'URL requeued successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to requeue URL'
            }), 500
        
    except Exception as e:
        logger.error(f"Error requeueing URL: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/queue/stats', methods=['GET'])
def queue_stats():
    """Get queue statistics."""
    try:
        queue_size = queue_manager.get_queue_size()
        processing_count = queue_manager.get_processing_count()
        
        return jsonify({
            'queue_size': queue_size,
            'processing_count': processing_count
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting queue stats: {e}")
        return jsonify({
            'error': str(e)
        }), 500


# Data Storage Endpoints (for workers)

@app.route('/api/storage/store', methods=['POST'])
def store_page():
    """
    Store a scraped web page (for worker nodes).
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'Missing request body'
            }), 400
        
        required_fields = ['url', 'content']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        url = data['url']
        content = data['content']
        worker_id = data.get('worker_id')
        metadata = data.get('metadata', {})
        
        success = data_storage.store_page(url, content, worker_id, metadata)
        
        if success:
            # Mark URL as visited after successful storage
            url_tracker.mark_visited(url)
            # Confirm processing
            queue_manager.confirm_processed(url)
            
            return jsonify({
                'success': True,
                'message': 'Page stored successfully'
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to store page (may be duplicate)'
            }), 400
        
    except Exception as e:
        logger.error(f"Error storing page: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/storage/page/<path:url>', methods=['GET'])
def get_page(url):
    """Retrieve a stored page by URL."""
    try:
        page = data_storage.get_page(url)
        
        if page:
            return jsonify({
                'success': True,
                'data': page
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Page not found'
            }), 404
        
    except Exception as e:
        logger.error(f"Error retrieving page: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/storage/recent', methods=['GET'])
def get_recent_pages():
    """Get recently stored pages."""
    try:
        limit = int(request.args.get('limit', 100))
        pages = data_storage.get_recent_pages(limit)
        
        return jsonify({
            'success': True,
            'count': len(pages),
            'data': pages
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving recent pages: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/storage/stats', methods=['GET'])
def storage_stats():
    """Get storage statistics."""
    try:
        total_count = data_storage.get_total_count()
        
        return jsonify({
            'total_pages': total_count
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting storage stats: {e}")
        return jsonify({
            'error': str(e)
        }), 500


# URL Tracker Endpoints

@app.route('/api/tracker/check', methods=['POST'])
def check_visited():
    """Check if a URL has been visited."""
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: url'
            }), 400
        
        url = data['url']
        is_visited = url_tracker.is_visited(url)
        
        return jsonify({
            'url': url,
            'visited': is_visited
        }), 200
        
    except Exception as e:
        logger.error(f"Error checking visited URL: {e}")
        return jsonify({
            'error': str(e)
        }), 500


@app.route('/api/tracker/stats', methods=['GET'])
def tracker_stats():
    """Get URL tracker statistics."""
    try:
        visited_count = url_tracker.get_count()
        
        return jsonify({
            'visited_urls': visited_count
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting tracker stats: {e}")
        return jsonify({
            'error': str(e)
        }), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

