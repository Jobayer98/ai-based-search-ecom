from pydantic import BaseModel, Field
from typing import Optional, List
from app.models.product import Product

# Product Response
class ProductResponse(BaseModel):
    status: str
    message: str
    data: list[Product]

class TextSearchRequest(BaseModel):
    query: str = Field(..., description="Search query (product name, description, or tags)", example="premium shoes")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum number of results to return")
    min_score: Optional[float] = Field(default=0.5, ge=0.0, le=1.0, description="Minimum similarity score (0.0-1.0)")
    tags_only: Optional[bool] = Field(default=False, description="Search only in product tags")

class SearchResult(BaseModel):
    id: str
    score: float = Field(description="Similarity score (0.0-1.0)")
    payload: dict = Field(description="Product details")

class TextSearchResponse(BaseModel):
    query: str
    total_results: int
    results: List[SearchResult]
    search_time_ms: float

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
