# E-commerce Hybrid Search

AI-powered product search combining semantic understanding with keyword matching for superior accuracy.

## Features

- **Hybrid Search**: Combines CLIP embeddings with TF-IDF for optimal results
- **Multi-modal**: Text, image, and image+text search capabilities
- **Configurable Weighting**: Adjustable semantic vs keyword balance
- **Real-time**: Fast vector search with Qdrant
- **Web UI**: Clean interface for easy product management and search

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL
- **Vector DB**: Qdrant
- **AI Models**: CLIP (sentence-transformers)
- **Search**: Hybrid (semantic + TF-IDF)
- **Storage**: AWS S3
- **Frontend**: Jinja2 templates, Bootstrap

## Quick Start

1. **Setup Environment**
```bash
pip install -r requirements.txt
```

2. **Start Services**
```bash
docker-compose up -d
```

3. **Run Application**
```bash
uvicorn app.main:app --reload
```

4. **Access UI**: http://localhost:8000/ui

## API Endpoints

### Search
- `GET /products/search/text` - Hybrid text search
- `POST /products/search/image` - Image + optional text search

### Products
- `GET /products/` - List products with filters
- `POST /products/` - Create product with image

## Hybrid Search Parameters

- `semantic_weight`: Balance between semantic (0.7) and keyword (0.3) scoring
- `min_score`: Minimum hybrid score threshold (0.3)
- `limit`: Maximum results (10)

## Configuration

Set environment variables in `.env`:
```
DATABASE_URL=postgresql://user:pass@localhost/db
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_BUCKET_NAME=your_bucket
```

## Docker Setup

```bash
# Start Qdrant and PostgreSQL
docker-compose up -d

# Build and run app
docker build -t ecommerce-search .
docker run -p 8000:8000 ecommerce-search
```

## Search Examples

**Text Search**: "premium leather shoes"
**Image Search**: Upload product image
**Hybrid**: Upload image + add "red" or "luxury" text filter

## Architecture

```
FastAPI → Qdrant (vectors) + PostgreSQL (metadata)
       ↓
CLIP embeddings + TF-IDF → Hybrid scoring → Ranked results
```