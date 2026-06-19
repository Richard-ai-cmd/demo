from datetime import datetime
from pathlib import Path

from app.config import settings
from app.database import SessionLocal
from app.models import Favorite, Game, GenerationTask, Tag, User
from app.services.auth_service import hash_password
from app.storage.object_storage import ObjectStorage


def seed_game(status="published", author_email="author@example.com", title="Click Star", tag_name="Arcade"):
    db = SessionLocal()
    user = User(email=author_email, password_hash=hash_password("secret123"), display_name="Author")
    tag = db.query(Tag).filter(Tag.name == tag_name).first() or Tag(name=tag_name)
    game = Game(
        title=title,
        slug=f"{title.lower().replace(' ', '-')}-{status}-{author_email.split('@')[0]}",
        description="Click stars to score.",
        author=user,
        cover_url="/assets/games/click-star/cover.png",
        play_url="/assets/games/click-star/index.html",
        manifest_url="/assets/games/click-star/metadata.json",
        status=status,
        published_at=datetime.utcnow() if status == "published" else None,
    )
    game.tags.append(tag)
    db.add(game)
    db.commit()
    game_id = game.id
    db.close()
    return game_id


def favorite_game_for_user(game_id, user_email):
    db = SessionLocal()
    user = db.query(User).filter(User.email == user_email).first()
    assert user is not None
    db.add(Favorite(user_id=user.id, game_id=game_id))
    db.commit()
    db.close()


def delete_source_task_for_game(game_id):
    db = SessionLocal()
    game = db.get(Game, game_id)
    assert game is not None
    if game.source_task_id:
        task = db.get(GenerationTask, game.source_task_id)
        if task:
            db.delete(task)
    else:
        task = db.query(GenerationTask).filter(GenerationTask.result_game_id == game_id).first()
        if task:
            db.delete(task)
    db.commit()
    db.close()


def seed_game_with_task(author_email="author@example.com"):
    db = SessionLocal()
    user = User(email=author_email, password_hash=hash_password("secret123"), display_name="Author")
    task = GenerationTask(user=user, prompt="older maze idea", status="succeeded", progress=100, logs="[]")
    tag = Tag(name="Arcade")
    game = Game(
        title="Taskless Arcade",
        slug="taskless-arcade",
        description="Still manageable after task deletion.",
        author=user,
        cover_url="/assets/games/taskless/cover.png",
        play_url="/assets/games/taskless/index.html",
        manifest_url="/assets/games/taskless/metadata.json",
        status="published",
        source_task_id=task.id,
        published_at=datetime.utcnow(),
    )
    game.tags.append(tag)
    db.add_all([task, game])
    db.flush()
    task.result_game_id = game.id
    db.commit()
    game_id = game.id
    db.close()
    return game_id


def auth_token(client, email="player@example.com", display_name="Player"):
    client.post(
        "/api/auth/register",
        json={"email": email, "password": "secret123", "display_name": display_name},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": "secret123"},
    )
    return response.json()["access_token"]


def author_token_for_seeded_game(client):
    return auth_token(client, email="author@example.com", display_name="Author")


def test_list_games_supports_search_and_tag(client):
    seed_game()
    response = client.get("/api/games?q=click&tag=Arcade")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["title"] == "Click Star"


def test_list_games_returns_engagement_state_for_current_user(client):
    game_id = seed_game()
    token = auth_token(client)
    favorite_game_for_user(game_id, "player@example.com")

    response = client.get("/api/games", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["favorite_count"] == 1
    assert item["favorited"] is True
    assert item["like_count"] == 0
    assert item["liked"] is False


def test_list_favorite_games_returns_current_users_saved_catalog(client):
    saved_game_id = seed_game(title="Saved Star", tag_name="Arcade")
    seed_game(title="Other Star", author_email="other@example.com", tag_name="Puzzle")
    seed_game(title="Draft Favorite", author_email="draft@example.com", status="draft", tag_name="Arcade")
    token = auth_token(client)
    favorite_game_for_user(saved_game_id, "player@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/games/favorites", headers=headers)

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == saved_game_id
    assert items[0]["title"] == "Saved Star"
    assert items[0]["favorited"] is True
    assert items[0]["favorite_count"] == 1


def test_my_games_survives_generation_task_deletion(client):
    game_id = seed_game_with_task()
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}
    delete_source_task_for_game(game_id)

    response = client.get("/api/games/mine", headers=headers)

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == game_id
    assert items[0]["title"] == "Taskless Arcade"
    assert items[0]["status"] == "published"

    unpublished = client.post(f"/api/games/{game_id}/unpublish", headers=headers)

    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "draft"


def test_my_games_includes_source_prompt_for_regeneration(client):
    game_id = seed_game_with_task()
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}

    response = client.get("/api/games/mine", headers=headers)

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["id"] == game_id
    assert item["source_prompt"] == "older maze idea"


def test_my_games_omits_source_prompt_after_task_deletion(client):
    game_id = seed_game_with_task()
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}
    delete_source_task_for_game(game_id)

    response = client.get("/api/games/mine", headers=headers)

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["id"] == game_id
    assert item["source_prompt"] is None


def test_list_tags_returns_all_published_catalog_tags(client):
    seed_game(title="Click Star", tag_name="Arcade")
    seed_game(title="Puzzle Grid", author_email="puzzle@example.com", tag_name="Puzzle")

    response = client.get("/api/games/tags")

    assert response.status_code == 200
    assert response.json()["items"] == ["Arcade", "Puzzle"]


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


def test_author_can_unpublish_and_publish_game(client):
    game_id = seed_game(status="published")
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}

    unpublished = client.post(f"/api/games/{game_id}/unpublish", headers=headers)

    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "draft"
    assert unpublished.json()["published_at"] is None
    assert client.get("/api/games").json()["items"] == []

    published = client.post(f"/api/games/{game_id}/publish", headers=headers)

    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None
    assert client.get("/api/games").json()["items"][0]["id"] == game_id


def test_author_can_upload_cover_when_publishing_game(client):
    game_id = seed_game(status="draft")
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}

    published = client.post(
        f"/api/games/{game_id}/publish",
        headers=headers,
        files={"cover": ("cover.png", b"custom-cover", "image/png")},
    )

    assert published.status_code == 200
    body = published.json()
    assert body["status"] == "published"
    assert body["cover_url"].endswith(f"/gameweb-test/covers/{game_id}/cover.png")
    public_items = client.get("/api/games").json()["items"]
    assert public_items[0]["cover_url"] == body["cover_url"]


def test_author_can_delete_own_game(client):
    game_id = seed_game(status="published")
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}

    deleted = client.delete(f"/api/games/{game_id}", headers=headers)

    assert deleted.status_code == 204
    assert client.get("/api/games").json()["items"] == []
    assert client.get("/api/games/mine", headers=headers).json()["items"] == []
    assert client.get(f"/api/games/{game_id}", headers=headers).status_code == 404


def test_author_delete_game_removes_artifact_storage_but_keeps_history(client):
    game_id = seed_game_with_task()
    headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}
    db = SessionLocal()
    try:
        game = db.get(Game, game_id)
        task = db.query(GenerationTask).filter(GenerationTask.result_game_id == game_id).first()
        task_id = game.source_task_id or task.id
    finally:
        db.close()
    ObjectStorage().put_object(f"games/{task_id}/index.html", b"html", "text/html")
    ObjectStorage().put_object(f"games/{task_id}/cover.svg", b"svg", "image/svg+xml")
    index_path = Path(settings.storage_root) / settings.object_storage_bucket / "games" / task_id / "index.html"
    cover_path = Path(settings.storage_root) / settings.object_storage_bucket / "games" / task_id / "cover.svg"
    assert index_path.exists()
    assert cover_path.exists()

    deleted = client.delete(f"/api/games/{game_id}", headers=headers)

    assert deleted.status_code == 204
    assert not index_path.exists()
    assert not cover_path.exists()
    db = SessionLocal()
    try:
        assert db.query(GenerationTask).filter(GenerationTask.id == task_id).first() is not None
    finally:
        db.close()


def test_publish_actions_reject_non_author(client):
    game_id = seed_game(status="published")
    headers = {"Authorization": f"Bearer {auth_token(client)}"}

    unpublished = client.post(f"/api/games/{game_id}/unpublish", headers=headers)

    assert unpublished.status_code == 403


def test_delete_game_rejects_non_author(client):
    game_id = seed_game(status="published")
    headers = {"Authorization": f"Bearer {auth_token(client)}"}

    deleted = client.delete(f"/api/games/{game_id}", headers=headers)

    assert deleted.status_code == 403


def test_unpublished_game_is_hidden_from_public_but_visible_to_author(client):
    game_id = seed_game(status="draft")
    author_headers = {"Authorization": f"Bearer {author_token_for_seeded_game(client)}"}

    list_response = client.get("/api/games")
    public_detail = client.get(f"/api/games/{game_id}")
    public_play = client.post(f"/api/games/{game_id}/play")
    author_detail = client.get(f"/api/games/{game_id}", headers=author_headers)

    assert list_response.json()["items"] == []
    assert public_detail.status_code == 404
    assert public_play.status_code == 404
    assert author_detail.status_code == 200
    assert author_detail.json()["status"] == "draft"
    assert author_detail.json()["is_owner"] is True
