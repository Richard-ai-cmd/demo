from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import UploadedAsset, User

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.post("/upload")
async def upload_asset(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_dir = Path(settings.storage_root) / "uploads" / current_user.id
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / Path(file.filename or "asset.bin").name
    target.write_bytes(await file.read())
    asset = UploadedAsset(
        user_id=current_user.id,
        file_name=target.name,
        file_type=file.content_type or "application/octet-stream",
        file_url=f"{settings.public_asset_base_url.rstrip('/')}/uploads/{current_user.id}/{target.name}",
        storage_path=str(target),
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
