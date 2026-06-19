import json
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import shutil

from app.config import settings


CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8",
}


@dataclass
class StoredObject:
    key: str
    url: str
    content_type: str
    size_bytes: int


@dataclass
class PublishedArtifact:
    play_url: str
    manifest_url: str
    cover_url: str
    manifest: dict


class ObjectStorage:
    def __init__(
        self,
        root: str | None = None,
        bucket: str | None = None,
        provider: str | None = None,
        public_base_url: str | None = None,
        minio_client=None,
    ) -> None:
        self.root = Path(root or settings.storage_root)
        self.bucket = bucket or settings.object_storage_bucket
        self.provider = provider or settings.object_storage_provider
        configured_base = public_base_url or settings.object_storage_public_base_url
        asset_base = configured_base or f"{settings.public_asset_base_url.rstrip('/')}/{self.bucket}"
        self.public_base_url = asset_base.rstrip("/")
        self.minio_client = minio_client or self._build_minio_client()

    def _build_minio_client(self):
        if self.provider == "local":
            return None
        if self.provider != "minio":
            raise ValueError(f"Unsupported object storage provider: {self.provider}")
        if not settings.object_storage_endpoint_url:
            raise ValueError("object_storage.endpoint_url is required when provider = 'minio'")
        try:
            from minio import Minio
        except ImportError as exc:
            raise RuntimeError("minio is required for MinIO object storage") from exc
        endpoint = settings.object_storage_endpoint_url.removeprefix("http://").removeprefix("https://").rstrip("/")
        return Minio(
            endpoint,
            access_key=settings.object_storage_access_key_id,
            secret_key=settings.object_storage_secret_access_key,
            secure=settings.object_storage_endpoint_url.startswith("https://"),
            region=settings.object_storage_region,
        )

    def put_object(self, key: str, content: bytes, content_type: str | None = None) -> StoredObject:
        normalized_key = key.replace("\\", "/").lstrip("/")
        resolved_content_type = content_type or CONTENT_TYPES.get(Path(normalized_key).suffix, "application/octet-stream")
        if self.minio_client is not None:
            self.minio_client.put_object(
                self.bucket,
                normalized_key,
                BytesIO(content),
                len(content),
                content_type=resolved_content_type,
            )
        else:
            target = self.root / self.bucket / normalized_key
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        return StoredObject(
            key=normalized_key,
            url=f"{self.public_base_url}/{normalized_key}",
            content_type=resolved_content_type,
            size_bytes=len(content),
        )

    def read_object(self, key: str) -> bytes | None:
        normalized_key = key.replace("\\", "/").lstrip("/")
        if self.minio_client is not None:
            response = self.minio_client.get_object(self.bucket, normalized_key)
            try:
                return response.read()
            finally:
                close = getattr(response, "close", None)
                if callable(close):
                    close()
                release_conn = getattr(response, "release_conn", None)
                if callable(release_conn):
                    release_conn()
        target = self.root / self.bucket / normalized_key
        if not target.exists() or not target.is_file():
            return None
        return target.read_bytes()

    def delete_object(self, key: str) -> None:
        normalized_key = key.replace("\\", "/").lstrip("/")
        if not normalized_key:
            return
        if self.minio_client is not None:
            self.minio_client.remove_object(self.bucket, normalized_key)
            return
        bucket_root = (self.root / self.bucket).resolve()
        target = (bucket_root / normalized_key).resolve()
        try:
            target.relative_to(bucket_root)
        except ValueError:
            return
        if target.is_file():
            target.unlink()

    def delete_prefix(self, prefix: str) -> None:
        normalized_prefix = prefix.replace("\\", "/").lstrip("/")
        if not normalized_prefix:
            return
        if not normalized_prefix.endswith("/"):
            normalized_prefix = f"{normalized_prefix}/"
        if self.minio_client is not None:
            for item in self.minio_client.list_objects(self.bucket, prefix=normalized_prefix, recursive=True):
                object_name = getattr(item, "object_name", None)
                if object_name:
                    self.minio_client.remove_object(self.bucket, object_name)
            return
        bucket_root = (self.root / self.bucket).resolve()
        target = (bucket_root / normalized_prefix).resolve()
        try:
            target.relative_to(bucket_root)
        except ValueError:
            return
        if target.is_dir():
            shutil.rmtree(target)

    def publish_game_bundle(self, game_id: str, bundle) -> PublishedArtifact:
        objects = {
            name: self.put_object(
                f"games/{game_id}/{name}",
                content,
                CONTENT_TYPES.get(Path(name).suffix, "application/octet-stream"),
            )
            for name, content in bundle.files.items()
        }
        bundled_assets = []
        for asset in bundle.manifest.get("assets", []):
            if not isinstance(asset, dict):
                continue
            bundle_path = asset.get("bundle_path")
            if not bundle_path or bundle_path not in objects:
                bundled_assets.append(asset)
                continue
            stored = objects[bundle_path]
            bundled_assets.append(
                {
                    **asset,
                    "object_key": stored.key,
                    "url": stored.url,
                    "content_type": stored.content_type,
                    "size_bytes": stored.size_bytes,
                }
            )
        if bundled_assets:
            bundle.manifest["assets"] = bundled_assets
        manifest = {
            **bundle.manifest,
            "storage": {
                "provider": self.provider,
                "bucket": self.bucket,
                "public_base_url": f"{self.public_base_url}/games/{game_id}",
                "objects": {
                    name: {
                        "key": stored.key,
                        "url": stored.url,
                        "content_type": stored.content_type,
                        "size_bytes": stored.size_bytes,
                    }
                    for name, stored in objects.items()
                },
            },
        }
        metadata_info = {
            "key": f"games/{game_id}/metadata.json",
            "url": f"{self.public_base_url}/games/{game_id}/metadata.json",
            "content_type": CONTENT_TYPES[".json"],
            "size_bytes": 0,
        }
        for _ in range(5):
            manifest["storage"]["objects"]["metadata.json"] = metadata_info
            metadata_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
            manifest_object = self.put_object(f"games/{game_id}/metadata.json", metadata_bytes, CONTENT_TYPES[".json"])
            next_info = {
                "key": manifest_object.key,
                "url": manifest_object.url,
                "content_type": manifest_object.content_type,
                "size_bytes": manifest_object.size_bytes,
            }
            if next_info == metadata_info:
                break
            metadata_info = next_info
        manifest["storage"]["objects"]["metadata.json"] = metadata_info
        return PublishedArtifact(
            play_url=objects["index.html"].url,
            manifest_url=metadata_info["url"],
            cover_url=objects["cover.svg"].url,
            manifest=manifest,
        )
