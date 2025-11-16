from fastapi import APIRouter, UploadFile, Form, File, Depends, HTTPException, Query
import uuid, os
import logging

logger = logging.getLogger(__name__)

from app.db.database import get_db
from app.db.models import ProductDB

from app.utils.s3_utils import upload_to_s3
from app.utils.qdrant_client import client, COLLECTION
from app.services.embedding_service import embed_text, embed_image, merge_vectors
from app.utils.file_utils import download_temp_image
from sqlalchemy.orm import Session
from app.routers.product_schema import TextSearchRequest, ProductResponse, TextSearchResponse, SearchResult
from app.models.product import Product

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

os.makedirs("product_images", exist_ok=True)

@router.get("/", summary="Get all products", description="Retrieve a list of all products with pagination and filtering options.")
def get_products(
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
    category: str = Query(default=None, description="Filter by category"),
    min_price: float = Query(default=None, ge=0, description="Minimum price filter"),
    max_price: float = Query(default=None, ge=0, description="Maximum price filter"),
    db: Session = Depends(get_db)
):
    try:
        # Build query with filters
        query = db.query(ProductDB)
        
        if category:
            query = query.filter(ProductDB.category.ilike(f"%{category}%"))
        if min_price is not None:
            query = query.filter(ProductDB.price >= min_price)
        if max_price is not None:
            query = query.filter(ProductDB.price <= max_price)
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * limit
        products = query.offset(offset).limit(limit).all()
        
        product_items = [Product.model_validate(p) for p in products]
        
        return {
            "status": "success",
            "message": f"Retrieved {len(product_items)} products",
            "data": product_items,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "pages": (total + limit - 1) // limit
            }
        }
    except Exception as e:
        logger.error(f"Failed to retrieve products: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve products")

@router.post("/", summary="Create a new product", description="Upload a new product with image, name, description, price, category, and optional tags for better searchability.")
async def create_product(
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    category: str = Form("", description="Product category (e.g., 'shoes', 'clothing', 'electronics')"),
    tags: str = Form("", description="Comma-separated tags (e.g., 'cheap,premium,best')"),
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Validate inputs
    if not name.strip():
        raise HTTPException(status_code=400, detail="Product name is required")
    if price <= 0:
        raise HTTPException(status_code=400, detail="Price must be greater than 0")
    if not image.content_type or not image.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Only image files are allowed")
    
    try:
        product_id = str(uuid.uuid4())

        # Save image
        image_url = upload_to_s3(image)

        # Download temporary image for embedding
        temp_img_path = download_temp_image(image_url)

        # Save product in Postgres
        db_product = ProductDB(
            id=product_id,
            name=name,
            description=description,
            price=price,
            image_path=image_url,
            tags=tags.strip() if tags else None,
            category=category.strip() if category else None
        )
        db.add(db_product)
        db.commit()
        db.refresh(db_product)

        # Embeddings - include category and tags in text embedding
        text_content = f"{name} {description} {category} {tags}".strip()
        text_vec = embed_text(text_content)
        img_vec = embed_image(temp_img_path)
        final_vec = merge_vectors(text_vec, img_vec)

        client.upsert(
            collection_name=COLLECTION,
            points=[{
                "id": product_id,
                "vector": final_vec,
                "payload": {
                    "id": product_id,
                    "name": name,
                    "description": description,
                    "price": price,
                    "image_path": image_url,
                    "tags": tags,
                    "category": category
                }
            }]
        )

        return {
            "message": "Product uploaded successfully!",
            "product": Product.model_validate(db_product)
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Product creation failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create product. Please try again.")


@router.get("/search/text", response_model=TextSearchResponse, summary="Search products by text", description="Search products using natural language queries. Supports searching by name, description, and tags.")
async def search_text(
    query: str = Query(..., description="Search query (product name, description, or tags)", example="premium shoes"),
    limit: int = Query(default=10, ge=1, le=50, description="Maximum number of results to return"),
    min_score: float = Query(default=0.5, ge=0.0, le=1.0, description="Minimum similarity score (0.0-1.0)"),
    tags_only: bool = Query(default=False, description="Search only in product tags")
):
    import time
    start_time = time.time()
    
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="Search query cannot be empty")
        
        # Enhanced query processing
        search_query = query.lower().strip()
        
        # If tags_only is True, search only in tags
        if tags_only:
            # For tag-only search, we still use the full embedding but filter results
            vector = embed_text(search_query)
        else:
            # Enhanced query with context
            enhanced_query = f"product {search_query} item"
            vector = embed_text(enhanced_query)

        results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            limit=limit,
            score_threshold=min_score
        )

        # Filter by tags if tags_only is enabled
        filtered_results = []
        for r in results:
            if tags_only:
                product_tags = r.payload.get('tags', '').lower()
                if search_query in product_tags:
                    filtered_results.append(r)
            else:
                filtered_results.append(r)
        
        search_results = [
            SearchResult(
                id=r.id,
                score=round(r.score, 4),
                payload=r.payload
            ) for r in filtered_results
        ]
        
        search_time = round((time.time() - start_time) * 1000, 2)
        
        return TextSearchResponse(
            query=query,
            total_results=len(search_results),
            results=search_results,
            search_time_ms=search_time
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Text search failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed. Please try again.")


@router.post("/search/image", response_model=TextSearchResponse, summary="Search products by image", description="Upload an image to find visually similar products using AI-powered image recognition.")
async def search_image(file: UploadFile = File(...), limit: int = 10):
    
    # Validate file
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Only image files are allowed")
    
    if file.size and file.size > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(status_code=400, detail="File size must be less than 10MB")
    
    temp_filename = None
    try:
        import time
        start_time = time.time()
        # Save uploaded file temporarily
        temp_filename = f"temp_images/{uuid.uuid4()}.jpg"
        os.makedirs("temp_images", exist_ok=True)
        
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
            
        with open(temp_filename, "wb") as buffer:
            buffer.write(content)
        
        vector = embed_image(temp_filename)
        
        results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            limit=limit,
            score_threshold=0.7
        )
        
        out = []
        for r in results:
            out.append({
                "id": r.id,
                "score": r.score,
                "payload": r.payload
            })
        
        search_results = [
            SearchResult(
                id=r.id,
                score=round(r.score, 4),
                payload=r.payload
            ) for r in results
        ]

        search_time = round((time.time() - start_time) * 1000, 2)
        
        return TextSearchResponse(
            query="Image Search",
            total_results=len(search_results),
            results=search_results,
            search_time_ms=search_time
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Image search failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Image search failed. Please try again.")
    finally:
        # Clean up temporary file
        if temp_filename and os.path.exists(temp_filename):
            try:
                os.remove(temp_filename)
            except Exception as e:
                logger.warning(f"Failed to cleanup temp file {temp_filename}: {str(e)}")
