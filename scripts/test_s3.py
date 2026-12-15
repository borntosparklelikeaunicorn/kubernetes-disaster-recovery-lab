
import hashlib
from pathlib import Path

import boto3
from botocore.config import Config


# Читаем локальные настройки MinIO
project_dir = Path(__file__).resolve().parent.parent
env_file = project_dir / ".env.minio"

if not env_file.exists():
    raise SystemExit("Не найден файл .env.minio")

credentials = {}

for line in env_file.read_text(encoding="utf-8-sig").splitlines():
    line = line.strip()
    if not line or line.startswith("#"):
        continue

    key, separator, value = line.partition("=")
    if separator:
        credentials[key.strip()] = value.strip().strip("\"'")

access_key = credentials["MINIO_ROOT_USER"]
secret_key = credentials["MINIO_ROOT_PASSWORD"]


# Подключаемся к S3
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id=access_key,
    aws_secret_access_key=secret_key,
    region_name="us-east-1",
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
    ),
)

bucket = "velero-backups"
object_key = "tests/s3-test.txt"

# Создаём тестовые данные
original_data = b"VK Education - MinIO S3 test"

# Проверяем существование бакета
s3.head_bucket(Bucket=bucket)
print(f"Bucket {bucket}: OK")

# Загружаем данные
s3.put_object(
    Bucket=bucket,
    Key=object_key,
    Body=original_data,
)
print("Upload: OK")

# Скачиваем обратно
response = s3.get_object(
    Bucket=bucket,
    Key=object_key,
)
restored_data = response["Body"].read()
print("Download: OK")

# Сравниваем контрольные суммы
hash_before = hashlib.sha256(original_data).hexdigest()
hash_after = hashlib.sha256(restored_data).hexdigest()

print(f"SHA256 before: {hash_before}")
print(f"SHA256 after:  {hash_after}")

if hash_before != hash_after:
    raise SystemExit("RESULT: FAIL")

print("RESULT: PASS")
