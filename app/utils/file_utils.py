import uuid
import os

def save_upload_file(upload_file, folder="product_images"):
    os.makedirs(folder, exist_ok=True)
    file_ext = upload_file.filename.split(".")[-1]
    file_name = f"{uuid.uuid4()}.{file_ext}"
    file_path = f"{folder}/{file_name}"

    with open(file_path, "wb") as f:
        f.write(upload_file.file.read())

    return file_path
