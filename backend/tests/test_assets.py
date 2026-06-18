from pathlib import Path

from app.database import SessionLocal
from app.models import UploadedAsset


def auth_token(client):
    client.post(
        "/api/auth/register",
        json={"email": "asset@example.com", "password": "secret123", "display_name": "Asset User"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "asset@example.com", "password": "secret123"},
    )
    return response.json()["access_token"]


def test_upload_asset_writes_file_and_metadata(client):
    token = auth_token(client)
    response = client.post(
        "/api/assets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("concept.txt", b"asset-content", "text/plain")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"]
    assert body["file_url"].endswith("/concept.txt")

    db = SessionLocal()
    record = db.get(UploadedAsset, body["id"])
    assert record is not None
    assert record.file_name == "concept.txt"
    assert Path(record.storage_path).exists()
    db.close()
