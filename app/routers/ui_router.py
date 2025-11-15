from fastapi.templating import Jinja2Templates
from fastapi import APIRouter, Request, UploadFile, Form
from fastapi.responses import HTMLResponse
from app.utils.qdrant_client import client, COLLECTION
from app.services.embedding_service import embed_text, embed_image
from app.utils.file_utils import download_temp_image
from app.utils.s3_utils import upload_to_s3

from sqlalchemy.orm import Session
from fastapi import Depends
from app.db.database import get_db
from app.db.models import ProductDB
import uuid

router = APIRouter(tags=["UI"])

templates = Jinja2Templates(directory="app/templates")

# Home page with buttons
@router.get("/ui", response_class=HTMLResponse)
def ui_home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# Upload Form UI
@router.get("/ui/upload", response_class=HTMLResponse)
def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})


# Handle Upload
@router.post("/ui/upload", response_class=HTMLResponse)
async def handle_upload(
    request: Request,
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    image: UploadFile = Form(...),
    db: Session = Depends(get_db)
):
    product_id = str(uuid.uuid4())
    image_url = upload_to_s3(image)

    # Download temporary image for embedding
    temp_img_path = download_temp_image(image_url)

    # Save product in Postgres
    product = ProductDB(
        id=product_id,
        name=name,
        description=description,
        price=price,
        image_path=image_url
    )
    db.add(product)
    db.commit()

    # Embeddings
    text_vec = embed_text(name + " " + description)
    img_vec = embed_image(temp_img_path)
    vector = [(t + i) / 2 for t, i in zip(text_vec, img_vec)]

    client.upsert(
        collection_name=COLLECTION,
        points=[{
            "id": product_id,
            "vector": vector,
            "payload": {
                "id": product_id,
                "name": name,
                "description": description,
                "price": price,
                "image_path": image_url
            }
        }]
    )

    return templates.TemplateResponse("upload.html", {
        "request": request,
        "success": "Product uploaded successfully!"
    })


# Text Search UI
@router.post("/ui/search/text", response_class=HTMLResponse)
async def search_text(request: Request, query: str = Form(...)):
    vector = embed_text(query)

    results = client.search(COLLECTION, vector, limit=4, score_threshold=0.6)
    products = [r.payload for r in results]

    return templates.TemplateResponse("search_results.html", {
        "request": request,
        "products": products,
        "query": query
    })


# Image Search UI
@router.post("/ui/search/image", response_class=HTMLResponse)
async def search_image(request: Request, image: UploadFile = Form(...)):
    # Save uploaded file temporarily
    temp_filename = f"temp_images/{uuid.uuid4()}.jpg"
    import os
    os.makedirs("temp_images", exist_ok=True)
    
    with open(temp_filename, "wb") as buffer:
        content = await image.read()
        buffer.write(content)
    
    try:
        vector = embed_image(temp_filename)
        results = client.search(COLLECTION, vector, limit=4, score_threshold=0.8)
        products = [r.payload for r in results]
    finally:
        # Clean up temporary file
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

    return templates.TemplateResponse("search_results.html", {
        "request": request,
        "products": products,
        "query": "Image Search"
    })
