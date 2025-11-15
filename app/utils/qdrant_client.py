from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance


COLLECTION = "products"

client = QdrantClient(
        url="http://localhost:6333"
    )

def init_qdrant_client():
   if not client.collection_exists(COLLECTION):
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(
                size=512,
                distance=Distance.COSINE
            )
        )