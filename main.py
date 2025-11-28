import boto3
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from botocore.exceptions import ClientError

load_dotenv()

app = FastAPI(title="Rule File Server", version="1.0.0")


# AWS S3 Configuration
AWS_ACCESS_KEY_ID = os.getenv("ACCESS_KEY")
AWS_SECRET_ACCESS_KEY = os.getenv("SECRET_KEY")
AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-2")
BUCKET_NAME = "suricata-rules-iitm"
FOLDER_PATH = "./rules"


# Create S3 client
s3 = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)

def check_s3_connection():
    try:
        s3.list_objects_v2(Bucket=BUCKET_NAME, MaxKeys=1)
        print("✔ S3 connection successful!")
    except Exception as e:
        print("❌ S3 connection failed:", e)
        exit(1)

@app.get("/list-tar-files")
def list_tar_files():
    prefix = "rules/"   # your folder

    try:
        response = s3.list_objects_v2(Bucket=BUCKET_NAME, Prefix=prefix)
        if "Contents" not in response:
            return {"files": []}

        tar_files = [
            item["Key"]
            for item in response["Contents"]
            if item["Key"].endswith(".tar.gz")
        ]

        return {"files": tar_files}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/download/{file_path:path}")
def download_file(file_path: str):
    try:
        file_obj = s3.get_object(Bucket=BUCKET_NAME, Key=file_path)
        file_stream = file_obj["Body"]

        return StreamingResponse(
            file_stream,
            media_type="application/gzip",
            headers={
                "Content-Disposition": f"attachment; filename={file_path.split('/')[-1]}"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    check_s3_connection()
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
