from fastapi import FastAPI
from app.utils.qdrant_client import init_qdrant_client



app = FastAPI()

init_qdrant_client()

app.router.prefix = "/api/products"

@app.get("/")
def read_root():
    return {"Hello": "World"}