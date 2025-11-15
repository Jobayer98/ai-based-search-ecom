from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance


collection_name = "products"

client = QdrantClient(
        url="http://localhost:6333"
    )

def init_qdrant_client():
   if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=512,
                distance=Distance.COSINE
            )
        )