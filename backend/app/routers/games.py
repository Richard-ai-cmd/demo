from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_optional_user
from app.models import User
from app.schemas import GameDetailResponse, GameListResponse, TagListResponse
from app.services.game_service import (
    delete_user_game,
    get_game_detail,
    increment_play_count,
    list_catalog_tags,
    list_favorite_games,
    list_games,
    list_user_games,
    set_game_publication_status,
    toggle_favorite,
    toggle_like,
)

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("", response_model=GameListResponse)
def games(
    q: str | None = None,
    tag: str | None = None,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return GameListResponse(items=list_games(db, q=q, tag=tag, user=current_user))


@router.get("/tags", response_model=TagListResponse)
def catalog_tags(db: Session = Depends(get_db)):
    return TagListResponse(items=list_catalog_tags(db))


@router.get("/mine", response_model=GameListResponse)
def my_games(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return GameListResponse(items=list_user_games(db, current_user))


@router.get("/favorites", response_model=GameListResponse)
def favorite_games(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return GameListResponse(items=list_favorite_games(db, current_user))


@router.get("/{game_id}", response_model=GameDetailResponse)
def game_detail(
    game_id: str,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    game = get_game_detail(db, game_id, current_user)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@router.post("/{game_id}/play")
def record_play(game_id: str, db: Session = Depends(get_db)):
    try:
        game = increment_play_count(db, game_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc
    return {"play_count": game.play_count}


@router.post("/{game_id}/like")
def like_game(game_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if get_game_detail(db, game_id, current_user) is None:
        raise HTTPException(status_code=404, detail="Game not found")
    try:
        return {"liked": toggle_like(db, current_user, game_id)}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc


@router.post("/{game_id}/favorite")
def favorite_game(game_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if get_game_detail(db, game_id, current_user) is None:
        raise HTTPException(status_code=404, detail="Game not found")
    try:
        return {"favorited": toggle_favorite(db, current_user, game_id)}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc


@router.post("/{game_id}/publish", response_model=GameDetailResponse)
async def publish_game(
    game_id: str,
    cover: UploadFile | None = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await set_game_publication_status(db, game_id, current_user, "published", cover)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Only the author can publish this game") from exc
    except OverflowError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc
    except ValueError as exc:
        if str(exc) == "Unsupported cover type":
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc
        raise HTTPException(status_code=404, detail="Game not found") from exc


@router.post("/{game_id}/unpublish", response_model=GameDetailResponse)
async def unpublish_game(game_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return await set_game_publication_status(db, game_id, current_user, "draft")
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Only the author can unpublish this game") from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_game(game_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        delete_user_game(db, game_id, current_user)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Only the author can delete this game") from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
