from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db.database import Base, engine
from app.utils.qdrant_client import init_qdrant_client
from app.routers.product_router import router as product_router
from app.routers.ui_router import router as ui_router

app = FastAPI(title="E-Commerce Search API")

Base.metadata.create_all(bind=engine)
init_qdrant_client()

# Templates & static
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/product_images", StaticFiles(directory="product_images"), name="product_images")
templates = Jinja2Templates(directory="app/templates")

# Routers
app.include_router(product_router, prefix="/api")
app.include_router(ui_router)

@app.get("/")
def root():
    return {"message": "E-commerce search API running!"}