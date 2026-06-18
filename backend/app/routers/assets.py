from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile

from app.config import settings
from app.dependencies import get_current_user
from app.models import User

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.post("/upload")
async def upload_asset(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    user_dir = Path(settings.storage_root) / "uploads" / current_user.id
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / Path(file.filename or "asset.bin").name
    target.write_bytes(await file.read())
    return {"file_name": target.name, "file_url": f"{settings.public_asset_base_url.rstrip('/')}/uploads/{current_user.id}/{target.name}"}
