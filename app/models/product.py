from pydantic import BaseModel, ConfigDict
from typing import Optional, List

class Product(BaseModel):
    id: str
    name: str
    description: str
    price: float
    image_path: str
    tags: Optional[str] = None
    category: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
    
    @property
    def tag_list(self) -> List[str]:
        return [tag.strip() for tag in (self.tags or "").split(",") if tag.strip()]

