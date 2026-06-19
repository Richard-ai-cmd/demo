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
    assert "/gameweb-test/uploads/" in body["file_url"]
    assert body["file_url"].endswith("/concept.txt")

    db = SessionLocal()
    record = db.get(UploadedAsset, body["id"])
    assert record is not None
    assert record.file_name == "concept.txt"
    assert record.storage_path.startswith("uploads/")
    assert record.storage_path.endswith("/concept.txt")
    db.close()


def test_upload_asset_rejects_unsupported_content_type(client):
    token = auth_token(client)
    response = client.post(
        "/api/assets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("script.exe", b"binary", "application/x-msdownload")},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Unsupported asset type"


def test_upload_asset_rejects_files_over_size_limit(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "max_asset_upload_bytes", 4)
    token = auth_token(client)
    response = client.post(
        "/api/assets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("large.txt", b"too-large", "text/plain")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Asset exceeds size limit"
