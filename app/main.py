from fastapi import FastAPI

from app.db.database import Base, engine
from app.utils.qdrant_client import init_qdrant_client
from app.routers.product import router as product_router

app = FastAPI(title="E-Commerce Search API")

Base.metadata.create_all(bind=engine)
init_qdrant_client()

app.router.prefix = "/api"

app.include_router(product_router)

@app.get("/")
def root():
    return {"message": "E-commerce search API running!"}