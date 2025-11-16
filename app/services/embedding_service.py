from sentence_transformers import SentenceTransformer
from PIL import Image
import logging

logger = logging.getLogger(__name__)
model = SentenceTransformer("clip-ViT-B-32")

def embed_text(text: str):
    try:
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        return model.encode(text).tolist()
    except Exception as e:
        logger.error(f"Text embedding failed: {str(e)}")
        raise

def embed_image(image_path: str):
    try:
        img = Image.open(image_path)
        return model.encode(img).tolist()
    except Exception as e:
        logger.error(f"Image embedding failed for {image_path}: {str(e)}")
        raise

def merge_vectors(text_vec, img_vec):
    try:
        if len(text_vec) != len(img_vec):
            raise ValueError("Vector dimensions must match")
        return [(t + i) / 2 for t, i in zip(text_vec, img_vec)]
    except Exception as e:
        logger.error(f"Vector merging failed: {str(e)}")
        raise
