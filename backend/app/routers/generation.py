from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import GenerationTask, User
from app.schemas import GenerationTaskCreate, GenerationTaskResponse
from app.services.generation_service import create_generation_task

router = APIRouter(prefix="/api/generation-tasks", tags=["generation"])


@router.post("", response_model=GenerationTaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: GenerationTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_generation_task(db, current_user, payload.prompt, payload.title, payload.tags, payload.asset_ids)


@router.get("/{task_id}", response_model=GenerationTaskResponse)
def get_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/retry", response_model=GenerationTaskResponse)
def retry_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return create_generation_task(db, current_user, task.prompt, None, [])
