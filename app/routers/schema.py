from pydantic import BaseModel

from app.models.product import Product

# Product Response
class ProductResponse(BaseModel):
    status: str
    message: str
    data: list[Product] | Product | dict[str, int]