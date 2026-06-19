from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Game, GenerationTask, User
from app.schemas import GenerationTaskCreate, GenerationTaskListResponse, GenerationTaskResponse
from app.services.generation_service import (
    create_generation_task,
    delete_generation_task_history,
    enqueue_generation_task,
    parse_json_list,
)

router = APIRouter(prefix="/api/generation-tasks", tags=["generation"])


def task_status_message(task: GenerationTask) -> str:
    if task.status == "failed":
        return "Generation failed"
    if task.status == "succeeded":
        return "Draft saved"
    if task.progress < 20:
        return "Task queued"
    if task.progress < 45:
        return "Preparing assets"
    if task.progress < 75:
        return "Generating bundle"
    if task.progress < 95:
        return "Saving draft"
    return "Finalizing"


def serialize_task(db: Session, task: GenerationTask) -> GenerationTaskResponse:
    response = GenerationTaskResponse.model_validate(task)
    response.status_message = task_status_message(task)
    if task.result_game_id:
        game = db.get(Game, task.result_game_id)
        response.publication_status = game.status if game else None
    return response


@router.post("", response_model=GenerationTaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: GenerationTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = create_generation_task(db, current_user, payload.prompt, payload.title, payload.tags, payload.asset_ids)
    response = serialize_task(db, task)
    enqueue_generation_task(task.id)
    return response


@router.get("", response_model=GenerationTaskListResponse)
def list_tasks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tasks = (
        db.query(GenerationTask)
        .filter(GenerationTask.user_id == current_user.id)
        .order_by(GenerationTask.created_at.desc())
        .all()
    )
    return GenerationTaskListResponse(items=[serialize_task(db, task) for task in tasks])


@router.get("/{task_id}", response_model=GenerationTaskResponse)
def get_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return serialize_task(db, task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    delete_generation_task_history(db, task)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{task_id}/retry", response_model=GenerationTaskResponse)
def retry_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(GenerationTask, task_id)
    if task is None or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    retry = create_generation_task(
        db,
        current_user,
        task.prompt,
        task.title or "Generated Game",
        parse_json_list(task.input_tags),
        parse_json_list(task.input_asset_ids),
    )
    response = serialize_task(db, retry)
    enqueue_generation_task(retry.id)
    return response
