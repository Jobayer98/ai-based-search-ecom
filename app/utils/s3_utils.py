import boto3
import uuid
import os
from botocore.exceptions import NoCredentialsError

AWS_REGION = os.getenv("AWS_REGION")
AWS_S3_BUCKET = os.getenv("AWS_S3_BUCKET")

s3 = boto3.client(
    "s3",
    region_name=AWS_REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
)

def upload_to_s3(file, folder="products"):
    """
    file: UploadFile (FastAPI)
    returns -> public S3 URL
    """
    file_extension = file.filename.split(".")[-1]
    file_key = f"{folder}/{uuid.uuid4()}.{file_extension}"

    try:
        s3.upload_fileobj(
            file.file,
            AWS_S3_BUCKET,
            file_key,
            ExtraArgs={"ACL": "public-read"}  # allow public URL access
        )
        url = f"https://{AWS_S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{file_key}"
        return url

    except NoCredentialsError:
        raise Exception("AWS credentials not found")
