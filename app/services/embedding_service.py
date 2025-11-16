from sentence_transformers import SentenceTransformer
from PIL import Image
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

logger = logging.getLogger(__name__)
model = SentenceTransformer("clip-ViT-B-32")
tfidf = TfidfVectorizer(stop_words='english', max_features=1000)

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

def hybrid_search_score(semantic_score, keyword_score, semantic_weight=0.7):
    """Combine semantic and keyword scores for hybrid search"""
    return semantic_weight * semantic_score + (1 - semantic_weight) * keyword_score

def extract_keywords(text):
    """Extract keywords from text for BM25-style matching"""
    import re
    words = re.findall(r'\b\w+\b', text.lower())
    return ' '.join(words)

def keyword_match_score(query_text, product_text):
    """Calculate keyword matching score using TF-IDF similarity"""
    try:
        texts = [extract_keywords(query_text), extract_keywords(product_text)]
        tfidf_matrix = tfidf.fit_transform(texts)
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(similarity)
    except Exception as e:
        logger.warning(f"Keyword matching failed: {str(e)}")
        return 0.0
