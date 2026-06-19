from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import UploadedAsset, User
from app.storage.object_storage import ObjectStorage

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.post("/upload")
async def upload_asset(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content_type = file.content_type or "application/octet-stream"
    allowed_types = {item.strip() for item in settings.allowed_asset_content_types.split(",") if item.strip()}
    if content_type not in allowed_types:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported asset type")

    content = await file.read()
    if len(content) > settings.max_asset_upload_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Asset exceeds size limit")

    safe_name = (file.filename or "asset.bin").split("/")[-1].split("\\")[-1]
    stored = ObjectStorage().put_object(f"uploads/{current_user.id}/{safe_name}", content, content_type)
    asset = UploadedAsset(
        user_id=current_user.id,
        file_name=safe_name,
        file_type=content_type,
        file_url=stored.url,
        storage_path=stored.key,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {
        "id": asset.id,
        "file_name": asset.file_name,
        "file_type": asset.file_type,
        "file_url": asset.file_url,
    }
