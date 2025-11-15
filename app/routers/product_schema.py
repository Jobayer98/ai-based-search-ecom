from pydantic import BaseModel

from app.models.product import Product

# Product Response
class ProductResponse(BaseModel):
    status: str
    message: str
    data: list[Product] | Product | dict[str, int]

class TextSearchRequest(BaseModel):
    query: str
    limit: int = 5

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
