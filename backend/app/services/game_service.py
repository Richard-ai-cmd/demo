from datetime import datetime

from fastapi import UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Favorite, Game, GenerationTask, Like, Tag, User
from app.schemas import GameDetailResponse, GameListItem
from app.services.generation_service import delete_generation_artifacts
from app.storage.object_storage import ObjectStorage


def to_game_item(game: Game, user: User | None = None) -> GameListItem:
    session = Session.object_session(game)
    like_query = session.query(Like).filter(Like.game_id == game.id)
    favorite_query = session.query(Favorite).filter(Favorite.game_id == game.id)
    liked = bool(user and like_query.filter(Like.user_id == user.id).first())
    favorited = bool(user and favorite_query.filter(Favorite.user_id == user.id).first())
    source_task = session.get(GenerationTask, game.source_task_id) if game.source_task_id else None
    if source_task is None:
        source_task = session.query(GenerationTask).filter(GenerationTask.result_game_id == game.id).first()
    return GameListItem(
        id=game.id,
        title=game.title,
        description=game.description,
        source_prompt=source_task.prompt if source_task else None,
        author_name=game.author.display_name,
        author_id=game.author_id,
        cover_url=game.cover_url,
        play_url=game.play_url,
        tags=[tag.name for tag in game.tags],
        status=game.status,
        play_count=game.play_count,
        like_count=like_query.count(),
        favorite_count=favorite_query.count(),
        liked=liked,
        favorited=favorited,
        published_at=game.published_at,
    )


def list_games(db: Session, q: str | None = None, tag: str | None = None, user: User | None = None) -> list[GameListItem]:
    query = db.query(Game).filter(Game.status == "published")
    if q:
        query = query.filter(or_(Game.title.ilike(f"%{q}%"), Game.description.ilike(f"%{q}%")))
    if tag:
        query = query.join(Game.tags).filter(Tag.name == tag)
    return [to_game_item(game, user) for game in query.order_by(Game.published_at.desc()).all()]


def list_user_games(db: Session, user: User) -> list[GameListItem]:
    games = (
        db.query(Game)
        .filter(Game.author_id == user.id)
        .order_by(Game.created_at.desc())
        .all()
    )
    return [to_game_item(game, user) for game in games]


def list_favorite_games(db: Session, user: User) -> list[GameListItem]:
    games = (
        db.query(Game)
        .join(Favorite, Favorite.game_id == Game.id)
        .filter(Favorite.user_id == user.id, Game.status == "published")
        .order_by(Favorite.created_at.desc())
        .all()
    )
    return [to_game_item(game, user) for game in games]


def list_catalog_tags(db: Session) -> list[str]:
    rows = (
        db.query(Tag.name)
        .join(Tag.games)
        .filter(Game.status == "published")
        .distinct()
        .order_by(Tag.name.asc())
        .all()
    )
    return [row[0] for row in rows]


def can_view_game(game: Game, user: User | None = None) -> bool:
    return game.status == "published" or bool(user and game.author_id == user.id)


def get_game_detail(db: Session, game_id: str, user: User | None = None) -> GameDetailResponse | None:
    game = db.get(Game, game_id)
    if game is None or not can_view_game(game, user):
        return None
    item = to_game_item(game, user)
    return GameDetailResponse(
        **item.model_dump(),
        manifest_url=game.manifest_url,
        is_owner=bool(user and game.author_id == user.id),
    )


def increment_play_count(db: Session, game_id: str) -> Game:
    game = db.get(Game, game_id)
    if game is None or game.status != "published":
        raise ValueError("Game not found")
    game.play_count += 1
    db.commit()
    db.refresh(game)
    return game


def toggle_like(db: Session, user: User, game_id: str) -> bool:
    game = db.get(Game, game_id)
    if game is None or not can_view_game(game, user):
        raise ValueError("Game not found")
    existing = db.query(Like).filter(Like.user_id == user.id, Like.game_id == game_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return False
    db.add(Like(user_id=user.id, game_id=game_id))
    db.commit()
    return True


def toggle_favorite(db: Session, user: User, game_id: str) -> bool:
    game = db.get(Game, game_id)
    if game is None or not can_view_game(game, user):
        raise ValueError("Game not found")
    existing = db.query(Favorite).filter(Favorite.user_id == user.id, Favorite.game_id == game_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return False
    db.add(Favorite(user_id=user.id, game_id=game_id))
    db.commit()
    return True


async def set_game_publication_status(
    db: Session,
    game_id: str,
    user: User,
    status: str,
    cover: UploadFile | None = None,
) -> GameDetailResponse:
    game = db.get(Game, game_id)
    if game is None:
        raise ValueError("Game not found")
    if game.author_id != user.id:
        raise PermissionError("Only the author can change publication status")
    if status == "published":
        if cover is not None:
            game.cover_url = await store_game_cover(game_id, cover)
        game.status = "published"
        game.published_at = datetime.utcnow()
    elif status == "draft":
        game.status = "draft"
        game.published_at = None
    else:
        raise ValueError("Unsupported publication status")
    db.commit()
    db.refresh(game)
    detail = get_game_detail(db, game_id, user)
    if detail is None:
        raise ValueError("Game not found")
    return detail


async def store_game_cover(game_id: str, cover: UploadFile) -> str:
    content_type = cover.content_type or "application/octet-stream"
    allowed_types = {item.strip() for item in settings.allowed_asset_content_types.split(",") if item.strip()}
    if not content_type.startswith("image/") or content_type not in allowed_types:
        raise ValueError("Unsupported cover type")
    content = await cover.read()
    if len(content) > settings.max_asset_upload_bytes:
        raise OverflowError("Cover exceeds size limit")
    safe_name = (cover.filename or "cover").split("/")[-1].split("\\")[-1]
    if "." not in safe_name:
        extension = content_type.split("/")[-1].replace("jpeg", "jpg")
        safe_name = f"{safe_name}.{extension}"
    stored = ObjectStorage().put_object(f"covers/{game_id}/{safe_name}", content, content_type)
    return stored.url


def delete_user_game(db: Session, game_id: str, user: User) -> None:
    game = db.get(Game, game_id)
    if game is None:
        raise ValueError("Game not found")
    if game.author_id != user.id:
        raise PermissionError("Only the author can delete this game")
    source_task = db.get(GenerationTask, game.source_task_id) if game.source_task_id else None
    if source_task is None:
        source_task = db.query(GenerationTask).filter(GenerationTask.result_game_id == game.id).first()
    if source_task is not None:
        delete_generation_artifacts(source_task)
        source_task.result_game_id = None
    elif game.source_task_id:
        ObjectStorage().delete_prefix(f"games/{game.source_task_id}/")
    db.query(Like).filter(Like.game_id == game_id).delete(synchronize_session=False)
    db.query(Favorite).filter(Favorite.game_id == game_id).delete(synchronize_session=False)
    game.tags.clear()
    db.delete(game)
    db.commit()
