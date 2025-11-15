from pydantic import BaseModel, ConfigDict

class Product(BaseModel):
    id: str
    name: str
    description: str
    price: float
    image_path: str

    model_config = ConfigDict(from_attributes=True)

