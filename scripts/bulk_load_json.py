"""
Bulk load products from JSON file
"""

import sys
import os
import json
import uuid

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.database import get_db
from app.db.models import ProductDB
from app.services.embedding_service import embed_text
from app.utils.qdrant_client import client, COLLECTION

def load_products_from_json(json_file_path: str):
    """Load products from JSON file"""
    
    with open(json_file_path, 'r') as f:
        products = json.load(f)
    
    if not isinstance(products, list):
        raise ValueError("JSON file must contain a list of products")
    
    db = next(get_db())
    
    try:
        for index, product in enumerate(products):
            product_id = str(uuid.uuid4())
            
            # Required fields
            name = product['name']
            description = product['description']
            price = float(product['price'])
            image_url = product['image_url']
            
            # Optional fields
            category = product.get('category')
            tags = product.get('tags')
            
            print(f"Processing {index + 1}/{len(products)}: {name}")
            
            # Save to database
            db_product = ProductDB(
                id=product_id,
                name=name,
                description=description,
                price=price,
                image_path=image_url,
                category=category,
                tags=tags
            )
            db.add(db_product)
            
            # Create embeddings
            text_content = f"{name} {description} {category or ''} {tags or ''}".strip()
            text_vec = embed_text(text_content)
            
            # Add to Qdrant
            client.upsert(
                collection_name=COLLECTION,
                points=[{
                    "id": product_id,
                    "vector": text_vec,
                    "payload": {
                        "id": product_id,
                        "name": name,
                        "description": description,
                        "price": price,
                        "image_path": image_url,
                        "category": category,
                        "tags": tags
                    }
                }]
            )
        
        db.commit()
        print(f"✅ Successfully loaded {len(products)} products!")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error loading products: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Bulk load products from JSON")
    parser.add_argument("json_file", help="Path to JSON file")
    
    args = parser.parse_args()
    load_products_from_json(args.json_file)