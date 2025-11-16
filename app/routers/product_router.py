from fastapi import APIRouter, UploadFile, Form, File, Depends, HTTPException, Query
import uuid, os
import logging

logger = logging.getLogger(__name__)

from app.db.database import get_db
from app.db.models import ProductDB

from app.utils.s3_utils import upload_to_s3
from app.utils.qdrant_client import client, COLLECTION
from app.services.embedding_service import embed_text, embed_image, merge_vectors, hybrid_search_score, keyword_match_score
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


@router.get("/search/text", response_model=TextSearchResponse, summary="Hybrid search products by text", description="Search products using hybrid approach combining semantic similarity and keyword matching for improved accuracy.")
async def search_text(
    query: str = Query(..., description="Search query (product name, description, or tags)", example="premium shoes"),
    limit: int = Query(default=10, ge=1, le=50, description="Maximum number of results to return"),
    min_score: float = Query(default=0.3, ge=0.0, le=1.0, description="Minimum hybrid score (0.0-1.0)"),
    semantic_weight: float = Query(default=0.7, ge=0.0, le=1.0, description="Weight for semantic vs keyword search (0.7 = 70% semantic, 30% keyword)"),
    tags_only: bool = Query(default=False, description="Search only in product tags")
):
    import time
    start_time = time.time()
    
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="Search query cannot be empty")
        
        search_query = query.lower().strip()
        
        # Semantic search component
        if tags_only:
            vector = embed_text(search_query)
        else:
            enhanced_query = f"product {search_query} item"
            vector = embed_text(enhanced_query)

        # Get more results for hybrid re-ranking
        semantic_results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            limit=limit * 3,  # Get more candidates for re-ranking
            score_threshold=0.2  # Lower threshold for initial filtering
        )

        # Hybrid scoring and re-ranking
        hybrid_results = []
        for r in semantic_results:
            # Skip if tags_only and query not in tags
            if tags_only:
                product_tags = r.payload.get('tags', '').lower()
                if search_query not in product_tags:
                    continue
            
            # Calculate keyword matching score
            product_text = f"{r.payload.get('name', '')} {r.payload.get('description', '')} {r.payload.get('category', '')} {r.payload.get('tags', '')}"
            keyword_score = keyword_match_score(search_query, product_text)
            
            # Combine scores
            hybrid_score = hybrid_search_score(r.score, keyword_score, semantic_weight)
            
            if hybrid_score >= min_score:
                hybrid_results.append({
                    'result': r,
                    'hybrid_score': hybrid_score,
                    'semantic_score': r.score,
                    'keyword_score': keyword_score
                })
        
        # Sort by hybrid score and limit results
        hybrid_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        hybrid_results = hybrid_results[:limit]
        
        search_results = [
            SearchResult(
                id=hr['result'].id,
                score=round(hr['hybrid_score'], 4),
                payload=hr['result'].payload
            ) for hr in hybrid_results
        ]
        
        search_time = round((time.time() - start_time) * 1000, 2)
        
        return TextSearchResponse(
            query=f"{query} (hybrid: {int(semantic_weight*100)}% semantic, {int((1-semantic_weight)*100)}% keyword)",
            total_results=len(search_results),
            results=search_results,
            search_time_ms=search_time
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Hybrid search failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed. Please try again.")


@router.post("/search/image", response_model=TextSearchResponse, summary="Search products by image with hybrid scoring", description="Upload an image to find visually similar products with optional text refinement for hybrid search.")
async def search_image(
    file: UploadFile = File(...), 
    limit: int = 10,
    text_query: str = Query(default="", description="Optional text to refine image search results")
):
    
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
        
        # Get image search results
        results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            limit=limit * 2 if text_query.strip() else limit,
            score_threshold=0.6
        )
        
        # Apply hybrid scoring if text query provided
        if text_query.strip():
            hybrid_results = []
            for r in results:
                product_text = f"{r.payload.get('name', '')} {r.payload.get('description', '')} {r.payload.get('category', '')} {r.payload.get('tags', '')}"
                keyword_score = keyword_match_score(text_query.strip(), product_text)
                hybrid_score = hybrid_search_score(r.score, keyword_score, 0.8)  # Favor image similarity
                
                hybrid_results.append({
                    'result': r,
                    'hybrid_score': hybrid_score
                })
            
            hybrid_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
            hybrid_results = hybrid_results[:limit]
            
            search_results = [
                SearchResult(
                    id=hr['result'].id,
                    score=round(hr['hybrid_score'], 4),
                    payload=hr['result'].payload
                ) for hr in hybrid_results
            ]
        else:
            search_results = [
                SearchResult(
                    id=r.id,
                    score=round(r.score, 4),
                    payload=r.payload
                ) for r in results
            ]

        search_time = round((time.time() - start_time) * 1000, 2)
        
        return TextSearchResponse(
            query=f"Image Search{' + ' + text_query if text_query.strip() else ''}",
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
