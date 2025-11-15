import requests
import uuid
import os


def download_temp_image(url, folder="temp_images"):
    os.makedirs(folder, exist_ok=True)
    file_path = f"{folder}/{uuid.uuid4()}.jpg"

    img_data = requests.get(url).content
    with open(file_path, "wb") as f:
        f.write(img_data)
    return file_path
