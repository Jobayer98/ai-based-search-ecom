from fastapi import APIRouter

from app.models.product import Product
from app.routers.schema import ProductResponse



router = APIRouter(
    prefix="/products",
    tags=["Products"],
    responses={
        200: {
            "description": "Success",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Products retrieved successfully",
                        "data": [],
                    }
                }
            },
        },
    },
)

@router.post("/")
def create_product(product: Product):
    return ProductResponse(
        status="success",
        message="Product created successfully",
        data=[product],
    )

@router.get("/")
def get_products():
    return ProductResponse(
        status="success",
        message="Products retrieved successfully",
        data=[],
    )


@router.get("/{product_id}")
def get_product(product_id: int):
    return ProductResponse(
        status="success",
        message="Product retrieved successfully",
        data=Product(
            id=product_id,
            name="Product 1",
            description="Product 1 description",
            price=100.0,
            image_url="https://example.com/product1.jpg",
        ),
    )

@router.patch("/{product_id}")
def update_product(product_id: int, product: Product):
    return ProductResponse(
        status="success",
        message="Product updated successfully",
        data= Product(
            id=product_id,
            name=product.name,
            description=product.description,
            price=product.price,
            image_url=product.image_url,
        ),
    )

@router.delete("/{product_id}")
def delete_product(product_id: int):
    return ProductResponse(
        status="success",
        message="Product deleted successfully",
        data= {
            "id": product_id,
        },
    )