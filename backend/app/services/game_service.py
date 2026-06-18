from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Favorite, Game, Like, Tag, User
from app.schemas import GameDetailResponse, GameListItem


def to_game_item(game: Game) -> GameListItem:
    return GameListItem(
        id=game.id,
        title=game.title,
        description=game.description,
        author_name=game.author.display_name,
        cover_url=game.cover_url,
        play_url=game.play_url,
        tags=[tag.name for tag in game.tags],
        play_count=game.play_count,
        published_at=game.published_at,
    )


def list_games(db: Session, q: str | None = None, tag: str | None = None) -> list[GameListItem]:
    query = db.query(Game).filter(Game.status == "published")
    if q:
        query = query.filter(or_(Game.title.ilike(f"%{q}%"), Game.description.ilike(f"%{q}%")))
    if tag:
        query = query.join(Game.tags).filter(Tag.name == tag)
    return [to_game_item(game) for game in query.order_by(Game.published_at.desc()).all()]


def get_game_detail(db: Session, game_id: str, user: User | None = None) -> GameDetailResponse | None:
    game = db.get(Game, game_id)
    if game is None:
        return None
    item = to_game_item(game)
    like_query = db.query(Like).filter(Like.game_id == game_id)
    favorite_query = db.query(Favorite).filter(Favorite.game_id == game_id)
    liked = bool(user and like_query.filter(Like.user_id == user.id).first())
    favorited = bool(user and favorite_query.filter(Favorite.user_id == user.id).first())
    return GameDetailResponse(
        **item.model_dump(),
        manifest_url=game.manifest_url,
        like_count=like_query.count(),
        favorite_count=favorite_query.count(),
        liked=liked,
        favorited=favorited,
    )


def increment_play_count(db: Session, game_id: str) -> Game:
    game = db.get(Game, game_id)
    if game is None:
        raise ValueError("Game not found")
    game.play_count += 1
    db.commit()
    db.refresh(game)
    return game


def toggle_like(db: Session, user: User, game_id: str) -> bool:
    existing = db.query(Like).filter(Like.user_id == user.id, Like.game_id == game_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return False
    db.add(Like(user_id=user.id, game_id=game_id))
    db.commit()
    return True


def toggle_favorite(db: Session, user: User, game_id: str) -> bool:
    existing = db.query(Favorite).filter(Favorite.user_id == user.id, Favorite.game_id == game_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return False
    db.add(Favorite(user_id=user.id, game_id=game_id))
    db.commit()
    return True
