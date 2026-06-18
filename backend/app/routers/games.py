from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import GameDetailResponse, GameListResponse
from app.services.game_service import (
    get_game_detail,
    increment_play_count,
    list_games,
    toggle_favorite,
    toggle_like,
)

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("", response_model=GameListResponse)
def games(q: str | None = None, tag: str | None = None, db: Session = Depends(get_db)):
    return GameListResponse(items=list_games(db, q=q, tag=tag))


@router.get("/{game_id}", response_model=GameDetailResponse)
def game_detail(game_id: str, db: Session = Depends(get_db)):
    game = get_game_detail(db, game_id)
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
    if get_game_detail(db, game_id) is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return {"liked": toggle_like(db, current_user, game_id)}


@router.post("/{game_id}/favorite")
def favorite_game(game_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if get_game_detail(db, game_id) is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return {"favorited": toggle_favorite(db, current_user, game_id)}
