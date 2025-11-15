from fastapi import FastAPI

app = FastAPI()

app.router.prefix = "/api/products"

@app.get("/")
def read_root():
    return {"Hello": "World"}