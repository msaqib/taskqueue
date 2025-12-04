# Distributed Web Scraping Task Queue Server

A Flask-based server for managing distributed web scraping tasks. This server acts as the central coordinator, managing URL queues, tracking visited URLs, and storing scraped data.

## Architecture

The system consists of two main parts:

### 1. Central Server (The Coordinator & Storage)

**A. Fetcher/Seed Manager:**
- Initializes the crawling process
- Takes seed URLs and places them into the URL Queue
- Performs initial filtering (checks if URLs have been visited)

**B. Data Storage:**
- Stores fetched, parsed, and processed data using MongoDB
- Receives scraped web pages from worker nodes
- Provides query capabilities for stored data

**C. Visited URL Tracker (Deduplication):**
- Prevents scraping the same page repeatedly
- Uses Redis to store URL hashes for fast lookups
- Ensures efficient deduplication across the system

### 2. The Queue (The Communication Backbone)

**URL Queue:**
- FIFO (First-In, First-Out) buffer using Redis list
- Central server publishes URLs, worker nodes consume them
- Implements safe message delivery:
  - URLs are removed from queue only after worker confirms success
  - Failed URLs can be requeued automatically
  - Tracks processing status to prevent loss

## Prerequisites

- Python 3.8+
- MongoDB (running and accessible)
- Redis (running and accessible)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd taskqueue
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Start MongoDB and Redis:
- Make sure MongoDB is running on `localhost:27017` (or your configured URI)
- Make sure Redis is running on `localhost:6379` (or your configured host/port)

## Configuration

Edit `.env` file with your settings:

```env
# Flask Configuration
SECRET_KEY=your-secret-key-here

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DB_NAME=web_scraper_db

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
```

## Running the Server

```bash
python app.py
```

The server will start on `http://0.0.0.0:5000` (accessible at `http://localhost:5000`).

## API Endpoints

### Health Check
- **GET** `/health` - Check server health and component status

### Seed URL Management

#### Add Single Seed URL
- **POST** `/api/seeds`
  - Request body:
    ```json
    {
      "url": "https://example.com",
      "metadata": {},
      "check_visited": true
    }
    ```
  - Response:
    ```json
    {
      "success": true,
      "message": "Seed URL added to queue",
      "url": "https://example.com"
    }
    ```

#### Add Multiple Seed URLs
- **POST** `/api/seeds/batch`
  - Request body:
    ```json
    {
      "urls": ["https://example.com", "https://example.org"],
      "metadata": {},
      "check_visited": true
    }
    ```
  - Response:
    ```json
    {
      "total": 2,
      "added": 2,
      "skipped": 0,
      "failed": 0,
      "results": [...]
    }
    ```

### Queue Management (for Worker Nodes)

#### Dequeue URL
- **POST** `/api/queue/dequeue`
  - Request body (optional):
    ```json
    {
      "timeout": 0
    }
    ```
  - Response:
    ```json
    {
      "success": true,
      "data": {
        "url": "https://example.com",
        "timestamp": 1234567890.123,
        "metadata": {}
      }
    }
    ```

#### Confirm URL Processed
- **POST** `/api/queue/confirm`
  - Request body:
    ```json
    {
      "url": "https://example.com"
    }
    ```

#### Requeue URL (on failure)
- **POST** `/api/queue/requeue`
  - Request body:
    ```json
    {
      "url": "https://example.com",
      "metadata": {}
    }
    ```

#### Get Queue Statistics
- **GET** `/api/queue/stats`
  - Response:
    ```json
    {
      "queue_size": 150,
      "processing_count": 5
    }
    ```

### Data Storage (for Worker Nodes)

#### Store Scraped Page
- **POST** `/api/storage/store`
  - Request body:
    ```json
    {
      "url": "https://example.com",
      "content": {
        "html": "<html>...</html>",
        "title": "Example",
        "text": "Example content"
      },
      "worker_id": "worker-1",
      "metadata": {}
    }
    ```

#### Get Stored Page
- **GET** `/api/storage/page/<url>`
  - Returns the stored page data

#### Get Recent Pages
- **GET** `/api/storage/recent?limit=100`
  - Returns recently stored pages

#### Get Storage Statistics
- **GET** `/api/storage/stats`
  - Response:
    ```json
    {
      "total_pages": 1000
    }
    ```

### URL Tracker

#### Check if URL Visited
- **POST** `/api/tracker/check`
  - Request body:
    ```json
    {
      "url": "https://example.com"
    }
    ```
  - Response:
    ```json
    {
      "url": "https://example.com",
      "visited": true
    }
    ```

#### Get Tracker Statistics
- **GET** `/api/tracker/stats`
  - Response:
    ```json
    {
      "visited_urls": 5000
    }
    ```

## Worker Node Integration

Worker nodes should follow this workflow:

1. **Dequeue a URL:**
   ```bash
   curl -X POST http://localhost:5000/api/queue/dequeue
   ```

2. **Scrape the page** (worker's responsibility)

3. **Store the scraped data:**
   ```bash
   curl -X POST http://localhost:5000/api/storage/store \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://example.com",
       "content": {...},
       "worker_id": "worker-1"
     }'
   ```
   Note: Storing automatically confirms processing and marks URL as visited.

4. **If scraping fails, requeue:**
   ```bash
   curl -X POST http://localhost:5000/api/queue/requeue \
     -H "Content-Type: application/json" \
     -d '{"url": "https://example.com"}'
   ```

## Project Structure

```
taskqueue/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── queue_manager.py       # Redis queue management
├── url_tracker.py         # Visited URL tracking
├── storage.py             # MongoDB data storage
├── seed_manager.py        # Seed URL management
├── requirements.txt       # Python dependencies
├── .env.example          # Example environment variables
├── .gitignore            # Git ignore file
└── README.md             # This file
```

## Features

- ✅ FIFO URL queue using Redis
- ✅ Safe message delivery (prevents URL loss)
- ✅ URL deduplication using Redis hash tracking
- ✅ MongoDB storage for scraped data
- ✅ Seed URL management with validation
- ✅ RESTful API for all operations
- ✅ Health check endpoint
- ✅ Statistics and monitoring endpoints
- ✅ Configurable via environment variables

## Error Handling

The server includes comprehensive error handling:
- Invalid URL validation
- Duplicate URL detection
- Connection failure handling
- JSON parsing errors
- Missing required fields

## Development

To run in development mode:
```bash
python app.py
```

The server runs in debug mode by default. For production, set `debug=False` in `app.py` and use a production WSGI server like Gunicorn.

## License

[Add your license here]
