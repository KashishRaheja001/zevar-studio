"""Cloudflare R2 storage for uploads and generated images."""
from __future__ import annotations

from pathlib import Path

_s3 = None

from ..config import settings


def _use_r2() -> bool:
    return bool(settings.r2_endpoint and settings.r2_access_key_id and settings.r2_secret_access_key)


def _client():
    import boto3
    from botocore.config import Config

    global _s3
    if _s3 is None:
        _s3 = boto3.client(
            "s3",
            endpoint_url=settings.r2_endpoint,
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            region_name="auto",
            config=Config(retries={"max_attempts": 3}),
        )
    return _s3


def upload_bytes(data: bytes, key: str, content_type: str = "image/jpeg") -> str:
    if _use_r2():
        _client().put_object(
            Bucket=settings.r2_bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        return f"{settings.r2_endpoint}/{settings.r2_bucket}/{key}"
    # Local fallback: write to data/uploads
    from pathlib import Path

    abs_path = settings.data_dir / key
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(data)
    return f"/media/{key}"


def download_bytes(key: str) -> bytes:
    if _use_r2():
        resp = _client().get_object(Bucket=settings.r2_bucket, Key=key)
        return resp["Body"].read()
    from pathlib import Path

    abs_path = settings.data_dir / key
    return abs_path.read_bytes()


def delete_key(key: str) -> None:
    if _use_r2():
        try:
            _client().delete_object(Bucket=settings.r2_bucket, Key=key)
        except Exception:
            pass
    else:
        from pathlib import Path

        try:
            (settings.data_dir / key).unlink(missing_ok=True)
        except OSError:
            pass


def public_url(key: str) -> str:
    if _use_r2():
        return f"{settings.r2_endpoint}/{settings.r2_bucket}/{key}"
    return f"/media/{key}"
