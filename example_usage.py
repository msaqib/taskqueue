"""
Example usage of the Task Queue Server API.
This script demonstrates how to interact with the server.
"""
import requests
import json

# Server base URL
BASE_URL = "http://localhost:5000"


def health_check():
    """Check server health."""
    print("Checking server health...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def add_seed_urls():
    """Add seed URLs to the queue."""
    print("Adding seed URLs...")
    
    # Single URL
    response = requests.post(
        f"{BASE_URL}/api/seeds",
        json={
            "url": "https://example.com",
            "metadata": {"source": "manual"},
            "check_visited": True
        }
    )
    print(f"Single URL: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    # Multiple URLs
    response = requests.post(
        f"{BASE_URL}/api/seeds/batch",
        json={
            "urls": [
                "https://example.org",
                "https://example.net",
                "https://example.edu"
            ],
            "metadata": {"source": "batch"},
            "check_visited": True
        }
    )
    print(f"Batch URLs: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def get_queue_stats():
    """Get queue statistics."""
    print("Getting queue statistics...")
    response = requests.get(f"{BASE_URL}/api/queue/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def dequeue_url():
    """Simulate a worker dequeueing a URL."""
    print("Dequeueing URL (worker simulation)...")
    response = requests.post(
        f"{BASE_URL}/api/queue/dequeue",
        json={"timeout": 1}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Dequeued: {json.dumps(data, indent=2)}")
        return data.get('data', {}).get('url')
    else:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()
    return None


def store_page(url):
    """Simulate a worker storing scraped data."""
    if not url:
        print("No URL to store")
        return
    
    print(f"Storing scraped page for {url}...")
    response = requests.post(
        f"{BASE_URL}/api/storage/store",
        json={
            "url": url,
            "content": {
                "html": "<html><body>Example content</body></html>",
                "title": "Example Page",
                "text": "Example content"
            },
            "worker_id": "example-worker-1",
            "metadata": {"scraped_at": "2024-01-01T00:00:00Z"}
        }
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def get_storage_stats():
    """Get storage statistics."""
    print("Getting storage statistics...")
    response = requests.get(f"{BASE_URL}/api/storage/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def get_recent_pages():
    """Get recently stored pages."""
    print("Getting recent pages...")
    response = requests.get(f"{BASE_URL}/api/storage/recent?limit=5")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Count: {data.get('count', 0)}")
    print(f"Response: {json.dumps(data, indent=2)}")
    print()


def check_url_visited():
    """Check if a URL has been visited."""
    print("Checking if URL has been visited...")
    response = requests.post(
        f"{BASE_URL}/api/tracker/check",
        json={"url": "https://example.com"}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def get_tracker_stats():
    """Get URL tracker statistics."""
    print("Getting tracker statistics...")
    response = requests.get(f"{BASE_URL}/api/tracker/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


if __name__ == "__main__":
    print("=" * 60)
    print("Task Queue Server - Example Usage")
    print("=" * 60)
    print()
    
    try:
        # Health check
        health_check()
        
        # Add seed URLs
        add_seed_urls()
        
        # Get queue stats
        get_queue_stats()
        
        # Worker simulation: dequeue and process
        url = dequeue_url()
        
        if url:
            # Store the scraped page
            store_page(url)
        
        # Get statistics
        get_queue_stats()
        get_storage_stats()
        get_tracker_stats()
        
        # Check visited URL
        check_url_visited()
        
        # Get recent pages
        get_recent_pages()
        
        print("=" * 60)
        print("Example completed!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to server.")
        print("Make sure the server is running on http://localhost:5000")
    except Exception as e:
        print(f"Error: {e}")

