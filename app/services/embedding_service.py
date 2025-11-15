from sentence_transformers import SentenceTransformer
from PIL import Image

model = SentenceTransformer("clip-ViT-B-32")

def embed_text(text: str):
    return model.encode(text).tolist()

def embed_image(image_path: str):
    img = Image.open(image_path)
    return model.encode(img).tolist()

def merge_vectors(text_vec, img_vec):
    return [(t + i) / 2 for t, i in zip(text_vec, img_vec)]
