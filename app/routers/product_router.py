from fastapi import APIRouter, UploadFile, Form, File, Depends, HTTPException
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
from app.routers.product_schema import TextSearchRequest, ProductResponse
from app.models.product import Product

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

os.makedirs("product_images", exist_ok=True)

@router.get("/")
def get_products(db: Session = Depends(get_db)):
    try:
        products = db.query(ProductDB).all()
        product_items = [Product.model_validate(p) for p in products]
        return ProductResponse(
            status="success",
            message="Products retrieved successfully",
            data=product_items,
        )
    except Exception as e:
        logger.error(f"Failed to retrieve products: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve products")

@router.post("/")
async def create_product(
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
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
            image_path=image_url
        )
        db.add(db_product)
        db.commit()
        db.refresh(db_product)

        # Embeddings
        text_vec = embed_text(name + " " + description)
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
                    "image_path": image_url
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

@router.post("/search/text")
async def search_text(payload: TextSearchRequest):
    try:
        if not payload.query.strip():
            raise HTTPException(status_code=400, detail="Search query cannot be empty")
        
        vector = embed_text(payload.query)

        results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            limit=payload.limit,
            score_threshold=0.5
        )

        out = []
        
        for r in results:
            out.append({
                "id": r.id,
                "score": r.score,
                "payload": r.payload
            })
        
        return out
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Text search failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed. Please try again.")

@router.post("/search/image")
async def search_image(file: UploadFile, limit: int = 5):
    # Validate file
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Only image files are allowed")
    
    if file.size and file.size > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(status_code=400, detail="File size must be less than 10MB")
    
    temp_filename = None
    try:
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
            limit=limit
        )
        
        out = []
        for r in results:
            out.append({
                "id": r.id,
                "score": r.score,
                "payload": r.payload
            })
        
        return out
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
