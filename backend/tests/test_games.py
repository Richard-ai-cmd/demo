from datetime import datetime

from app.database import SessionLocal
from app.models import Game, Tag, User


def seed_game():
    db = SessionLocal()
    user = User(email="author@example.com", password_hash="hash", display_name="Author")
    tag = Tag(name="Arcade")
    game = Game(
        title="Click Star",
        slug="click-star",
        description="Click stars to score.",
        author=user,
        cover_url="/assets/games/click-star/cover.png",
        play_url="/assets/games/click-star/index.html",
        manifest_url="/assets/games/click-star/metadata.json",
        status="published",
        published_at=datetime.utcnow(),
    )
    game.tags.append(tag)
    db.add(game)
    db.commit()
    game_id = game.id
    db.close()
    return game_id


def auth_token(client):
    client.post(
        "/api/auth/register",
        json={"email": "player@example.com", "password": "secret123", "display_name": "Player"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "player@example.com", "password": "secret123"},
    )
    return response.json()["access_token"]


def test_list_games_supports_search_and_tag(client):
    seed_game()
    response = client.get("/api/games?q=click&tag=Arcade")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["title"] == "Click Star"


def test_get_game_and_increment_play_count(client):
    game_id = seed_game()
    detail = client.get(f"/api/games/{game_id}")
    assert detail.status_code == 200
    assert detail.json()["play_count"] == 0

    play = client.post(f"/api/games/{game_id}/play")
    assert play.status_code == 200
    assert play.json()["play_count"] == 1


def test_like_and_favorite_toggle(client):
    game_id = seed_game()
    token = auth_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    like = client.post(f"/api/games/{game_id}/like", headers=headers)
    assert like.status_code == 200
    assert like.json()["liked"] is True
    like_again = client.post(f"/api/games/{game_id}/like", headers=headers)
    assert like_again.json()["liked"] is False

    favorite = client.post(f"/api/games/{game_id}/favorite", headers=headers)
    assert favorite.status_code == 200
    assert favorite.json()["favorited"] is True
    favorite_again = client.post(f"/api/games/{game_id}/favorite", headers=headers)
    assert favorite_again.json()["favorited"] is False
