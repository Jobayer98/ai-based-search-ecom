from fastapi import APIRouter, UploadFile, Form, File, Depends
import uuid, os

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
    products = db.query(ProductDB).all()
    product_items = [Product.model_validate(p) for p in products]
    return ProductResponse(
        status="success",
        message="Products retrieved successfully",
        data=product_items,
    )

@router.post("/")
async def create_product(
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):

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

@router.post("/search/text")
async def search_text(payload: TextSearchRequest):
    vector = embed_text(payload.query)

    results = client.search(
        collection_name=COLLECTION,
        query_vector=vector,
        limit=payload.limit,
        score_threshold=0.6
    )

    return {"products": [r.payload for r in results]}

@router.post("/search/image")
async def search_image(file: UploadFile, limit: int = 10):
    # Save uploaded file temporarily
    temp_filename = f"temp_images/{uuid.uuid4()}.jpg"
    os.makedirs("temp_images", exist_ok=True)
    
    with open(temp_filename, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    try:
        vector = embed_image(temp_filename)
        
        results = client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            limit=limit
        )
        
        return {"products": [r.payload for r in results]}
    finally:
        # Clean up temporary file
        if os.path.exists(temp_filename):
            os.remove(temp_filename)
