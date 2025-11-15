import os
import sys
import uuid
import requests
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.db.database import SessionLocal
from app.db.models import ProductDB
from app.services.embedding_service import embed_text, embed_image, merge_vectors
from app.utils.qdrant_client import client, COLLECTION

# 50 mock products
PRODUCTS = [
  {
    "name": "Classic White Sneakers",
    "description": "Comfortable everyday sneakers with soft rubber sole.",
    "price": 59.99,
    "image_url": "https://picsum.photos/id/21/400/400"
  },
  {
    "name": "Black Running Shoes",
    "description": "Lightweight breathable running shoes for daily training.",
    "price": 89.99,
    "image_url": "https://picsum.photos/id/237/400/400"
  },
  {
    "name": "Blue Denim Jacket",
    "description": "Slim-fit denim jacket with a modern look.",
    "price": 79.99,
    "image_url": "https://picsum.photos/id/1020/400/400"
  },
  {
    "name": "Leather Wallet",
    "description": "Handcrafted brown leather wallet with 6 card slots.",
    "price": 29.99,
    "image_url": "https://picsum.photos/id/1062/400/400"
  },
  {
    "name": "Wireless Bluetooth Headphones",
    "description": "Noise-cancelling headphones with deep bass.",
    "price": 129.99,
    "image_url": "https://picsum.photos/id/1080/400/400"
  },
  {
    "name": "Casual Grey T-Shirt",
    "description": "Soft cotton t-shirt suitable for daily wear.",
    "price": 19.99,
    "image_url": "https://picsum.photos/id/1003/400/400"
  },
  {
    "name": "Gaming Mouse RGB",
    "description": "Ergonomic gaming mouse with customizable RGB lighting.",
    "price": 39.99,
    "image_url": "https://picsum.photos/id/180/400/400"
  },
  {
    "name": "Mechanical Keyboard",
    "description": "Blue-switch mechanical keyboard with LED backlight.",
    "price": 74.99,
    "image_url": "https://picsum.photos/id/0/400/400"
  },
  {
    "name": "Stainless Steel Water Bottle",
    "description": "Durable insulated bottle that keeps drinks cold for 12 hours.",
    "price": 14.99,
    "image_url": "https://picsum.photos/id/11/400/400"
  },
  {
    "name": "Smart Fitness Band",
    "description": "Track heart rate, sleep, steps and workouts.",
    "price": 49.99,
    "image_url": "https://picsum.photos/id/28/400/400"
  },
  {
    "name": "Polarized Sunglasses",
    "description": "UV-protective outdoor sunglasses with stylish frame.",
    "price": 34.99,
    "image_url": "https://picsum.photos/id/64/400/400"
  },
  {
    "name": "Wireless Charger Pad",
    "description": "Fast charging pad compatible with all QI devices.",
    "price": 24.99,
    "image_url": "https://picsum.photos/id/55/400/400"
  },
  {
    "name": "Minimalist Backpack",
    "description": "Water-resistant bag for office and travel use.",
    "price": 49.99,
    "image_url": "https://picsum.photos/id/29/400/400"
  },
  {
    "name": "Portable Bluetooth Speaker",
    "description": "Compact speaker with powerful sound and long battery life.",
    "price": 39.99,
    "image_url": "https://picsum.photos/id/1084/400/400"
  },
  {
    "name": "Green Hoodie",
    "description": "Cozy cotton hoodie with front pockets.",
    "price": 44.99,
    "image_url": "https://picsum.photos/id/1002/400/400"
  },
  {
    "name": "Analog Wristwatch",
    "description": "Classic wristwatch with leather band.",
    "price": 89.99,
    "image_url": "https://picsum.photos/id/250/400/400"
  },
  {
    "name": "Black Office Chair",
    "description": "Ergonomic mesh office chair with adjustable height.",
    "price": 149.99,
    "image_url": "https://picsum.photos/id/1060/400/400"
  },
  {
    "name": "Monitor 24 inch",
    "description": "Full HD display suitable for gaming and productivity.",
    "price": 159.99,
    "image_url": "https://picsum.photos/id/30/400/400"
  },
  {
    "name": "Laptop Stand",
    "description": "Aluminum adjustable laptop stand for better ergonomics.",
    "price": 22.99,
    "image_url": "https://picsum.photos/id/32/400/400"
  },
  {
    "name": "Brown Boots",
    "description": "Durable outdoor boots made with genuine leather.",
    "price": 99.99,
    "image_url": "https://picsum.photos/id/279/400/400"
  },
  {
    "name": "Red Sports Bottle",
    "description": "Leak-proof bottle for gym and outdoor activities.",
    "price": 12.99,
    "image_url": "https://picsum.photos/id/169/400/400"
  },
  {
    "name": "USB-C Hub",
    "description": "7-in-1 hub with HDMI, USB and card reader support.",
    "price": 34.99,
    "image_url": "https://picsum.photos/id/74/400/400"
  },
  {
    "name": "Electric Toothbrush",
    "description": "Rechargeable toothbrush with soft bristles.",
    "price": 29.99,
    "image_url": "https://picsum.photos/id/86/400/400"
  },
  {
    "name": "Men's Formal Shirt",
    "description": "Slim fit long-sleeve shirt for office wear.",
    "price": 39.99,
    "image_url": "https://picsum.photos/id/1001/400/400"
  },
  {
    "name": "Women's Handbag",
    "description": "Elegant handbag with multiple compartments.",
    "price": 54.99,
    "image_url": "https://picsum.photos/id/1069/400/400"
  },
  {
    "name": "Grey Sweatpants",
    "description": "Comfortable athletic sweatpants for men.",
    "price": 24.99,
    "image_url": "https://picsum.photos/id/1000/400/400"
  },
  {
    "name": "Wireless Earbuds",
    "description": "Compact earbuds with touch controls.",
    "price": 59.99,
    "image_url": "https://picsum.photos/id/32/400/400"
  },
  {
    "name": "Digital Alarm Clock",
    "description": "LED clock with snooze and night mode.",
    "price": 19.99,
    "image_url": "httpsum.photos/id/127/400/400"
  },
  {
    "name": "Smartphone Tripod",
    "description": "Flexible tripod stand for phones.",
    "price": 14.99,
    "image_url": "https://picsum.photos/id/33/400/400"
  },
  {
    "name": "Travel Duffel Bag",
    "description": "Spacious duffel bag for short trips.",
    "price": 44.99,
    "image_url": "https://picsum.photos/id/65/400/400"
  },
  {
    "name": "Black Jeans",
    "description": "Slim-fit stretchable black denim jeans.",
    "price": 34.99,
    "image_url": "https://picsum.photos/id/82/400/400"
  },
  {
    "name": "Men's Flip Flops",
    "description": "Comfortable rubber flip flops.",
    "price": 9.99,
    "image_url": "https://picsum.photos/id/98/400/400"
  },
  {
    "name": "Wireless Keyboard",
    "description": "Portable Bluetooth keyboard.",
    "price": 39.99,
    "image_url": "https://picsum.photos/id/17/400/400"
  },
  {
    "name": "Kitchen Blender",
    "description": "High-speed blender for smoothies.",
    "price": 79.99,
    "image_url": "https://picsum.photos/id/292/400/400"
  },
  {
    "name": "Coffee Mug",
    "description": "Ceramic mug with matte finish.",
    "price": 7.99,
    "image_url": "https://picsum.photos/id/17/400/400"
  },
  {
    "name": "Camping Tent",
    "description": "Lightweight waterproof tent for 2 people.",
    "price": 119.99,
    "image_url": "https://picsum.photos/id/1040/400/400"
  },
  {
    "name": "Sports Gloves",
    "description": "Anti-slip gloves for gym and outdoor sports.",
    "price": 14.99,
    "image_url": "https://picsum.photos/id/422/400/400"
  },
  {
    "name": "Yoga Mat",
    "description": "Non-slip soft yoga mat.",
    "price": 25.99,
    "image_url": "https://picsum.photos/id/431/400/400"
  },
  {
    "name": "LED Table Lamp",
    "description": "Modern lamp with adjustable brightness.",
    "price": 29.99,
    "image_url": "https://picsum.photos/id/47/400/400"
  },
  {
    "name": "Hair Dryer",
    "description": "Fast-drying hair blower with 3 speed settings.",
    "price": 34.99,
    "image_url": "https://picsum.photos/id/49/400/400"
  },
  {
    "name": "Pet Dog Bed",
    "description": "Soft washable dog bed.",
    "price": 45.99,
    "image_url": "https://picsum.photos/id/1025/400/400"
  },
  {
    "name": "Cotton Bath Towel",
    "description": "Ultra absorbent bath towel.",
    "price": 12.49,
    "image_url": "https://picsum.photos/id/104/400/400"
  },
  {
    "name": "Silver Necklace",
    "description": "Elegant silver-plated pendant necklace.",
    "price": 29.99,
    "image_url": "https://picsum.photos/id/103/400/400"
  },
  {
    "name": "Action Camera",
    "description": "Waterproof sports action camera.",
    "price": 89.99,
    "image_url": "https://picsum.photos/id/121/400/400"
  },
  {
    "name": "Laptop Sleeve",
    "description": "Shockproof laptop sleeve for 13-15 inch devices.",
    "price": 18.99,
    "image_url": "https://picsum.photos/id/229/400/400"
  },
  {
    "name": "Desk Organizer",
    "description": "Multi-section organizer for office desk.",
    "price": 14.99,
    "image_url": "https://picsum.photos/id/219/400/400"
  },
  {
    "name": "Floor Lamp",
    "description": "Minimalist standing lamp with warm lighting.",
    "price": 69.99,
    "image_url": "https://picsum.photos/id/83/400/400"
  },
  {
    "name": "Black Leather Jacket",
    "description": "Premium biker-style jacket.",
    "price": 129.99,
    "image_url": "https://picsum.photos/id/112/400/400"
  }
]

# Helper: Download image
def download_image(url, folder="product_images"):
    os.makedirs(folder, exist_ok=True)
    file_path = f"{folder}/{uuid.uuid4()}.jpg"
    
    img_data = requests.get(url).content
    with open(file_path, "wb") as handler:
        handler.write(img_data)
    
    return file_path


# Seed function
def seed_products():
    db: Session = SessionLocal()

    print("🌱 Seeding products into PostgreSQL & Qdrant...")

    for item in PRODUCTS:
        product_id = str(uuid.uuid4())

        # 1️⃣ Download image
        image_path = download_image(item["image_url"])

        # 2️⃣ Insert into PostgreSQL
        product = ProductDB(
            id=product_id,
            name=item["name"],
            description=item["description"],
            price=item["price"],
            image_path=image_path
        )
        db.add(product)
        db.commit()

        # 3️⃣ Generate embeddings
        text_vec = embed_text(f"{item['name']} {item['description']}")
        img_vec = embed_image(image_path)
        final_vec = merge_vectors(text_vec, img_vec)

        # 4️⃣ Insert into Qdrant
        client.upsert(
            collection_name=COLLECTION,
            points=[{
                "id": product_id,
                "vector": final_vec,
                "payload": {
                    "id": product_id,
                    "name": item["name"],
                    "description": item["description"],
                    "price": item["price"],
                    "image_path": image_path
                }
            }]
        )

        print(f"✔ Inserted: {item['name']}")

    db.close()
    print("\n🌟 Seeding completed successfully!")


if __name__ == "__main__":
    seed_products()
