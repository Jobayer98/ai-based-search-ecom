from fastapi import FastAPI

from app.utils.qdrant_client import init_qdrant_client
from app.routers.product import router as product_router



app = FastAPI()

init_qdrant_client()

app.router.prefix = "/api"

app.include_router(product_router)