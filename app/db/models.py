from sqlalchemy import Column, String, Float
from app.db.database import Base

class ProductDB(Base):
    __tablename__ = "products"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    image_path = Column(String, nullable=False)
    tags = Column(String, nullable=True)  # Comma-separated tags
    category = Column(String, nullable=True)
