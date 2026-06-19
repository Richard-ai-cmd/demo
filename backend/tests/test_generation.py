import json
from pathlib import Path
import time


def auth_token(client):
    client.post(
        "/api/auth/register",
        json={"email": "creator@example.com", "password": "secret123", "display_name": "Creator"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "creator@example.com", "password": "secret123"},
    )
    return response.json()["access_token"]


def test_create_generation_task_creates_draft_game(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a meteor dodging game", "title": "Meteor Dodge", "tags": ["Action"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "running"
    assert body["status_message"] == "Task queued"
    assert body["progress"] == 10
    assert body["result_game_id"] is None

    task = wait_for_task(client, token, body["id"])
    assert task["status"] == "succeeded"
    assert task["status_message"] == "Draft saved"
    assert task["progress"] == 100
    assert task["result_game_id"] is not None
    assert task["publication_status"] == "draft"
    assert task["artifact_manifest"]["storage"]["provider"] == "local"
    assert task["artifact_manifest"]["storage"]["bucket"] == "gameweb-test"
    assert task["artifact_manifest"]["storage"]["objects"]["index.html"]["url"].endswith("/gameweb-test/games/" + body["id"] + "/index.html")

    games = client.get("/api/games?q=Meteor")
    assert games.status_code == 200
    assert games.json()["items"] == []

    mine = client.get("/api/games/mine", headers={"Authorization": f"Bearer {token}"})
    assert mine.status_code == 200
    assert mine.json()["items"][0]["title"] == "Meteor Dodge"
    assert mine.json()["items"][0]["status"] == "draft"
    assert mine.json()["items"][0]["published_at"] is None
    assert mine.json()["items"][0]["description"] != "make a meteor dodging game"
    assert "dodge" in mine.json()["items"][0]["description"].lower()
    assert mine.json()["items"][0]["play_url"].endswith("/gameweb-test/games/" + body["id"] + "/index.html")


def wait_for_task(client, token, task_id, expected_status="succeeded", timeout=5.0):
    deadline = time.time() + timeout
    headers = {"Authorization": f"Bearer {token}"}
    last_body = None
    while time.time() < deadline:
        response = client.get(f"/api/generation-tasks/{task_id}", headers=headers)
        assert response.status_code == 200
        last_body = response.json()
        if last_body["status"] == expected_status:
            return last_body
        time.sleep(0.05)
    raise AssertionError(f"Task {task_id} did not reach {expected_status}: {last_body}")


def test_create_generation_task_returns_real_pollable_running_task(client):
    token = auth_token(client)

    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a visible progress clicker", "title": "Progress Clicker", "tags": ["Arcade"]},
    )

    assert response.status_code == 201
    created = response.json()
    assert created["id"].startswith("local-") is False
    assert created["status"] == "running"
    assert created["status_message"] == "Task queued"
    logs = json.loads(created["logs"])
    assert logs[0]["agent"] == "Orchestrator"
    assert logs[0]["message"] == "Task queued"

    fetched = client.get(f"/api/generation-tasks/{created['id']}", headers={"Authorization": f"Bearer {token}"})
    assert fetched.status_code == 200
    assert fetched.json()["id"] == created["id"]

    finished = wait_for_task(client, token, created["id"])
    assert finished["status_message"] == "Draft saved"


def test_create_generation_task_requires_title(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a five in a row game", "tags": ["Board"]},
    )

    assert response.status_code == 422

    blank_title = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a five in a row game", "title": "   ", "tags": ["Board"]},
    )
    assert blank_title.status_code == 422


def test_create_generation_task_requires_login(client):
    response = client.post(
        "/api/generation-tasks",
        json={"prompt": "make a clicker", "title": "No Auth", "tags": ["Arcade"]},
    )
    assert response.status_code == 401


def test_create_generation_task_attaches_uploaded_assets(client):
    token = auth_token(client)
    upload = client.post(
        "/api/assets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("sprite.txt", b"sprite-data", "text/plain")},
    )
    assert upload.status_code == 200
    asset_id = upload.json()["id"]

    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "prompt": "make a click game using the uploaded sprite",
            "title": "Asset Clicker",
            "tags": ["Arcade"],
            "asset_ids": [asset_id],
        },
    )

    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    assert "Assets attached" in task["logs"]


def test_generation_logs_compact_status_flow_from_task_creation_to_draft_save(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a clicker", "title": "Logged Clicker", "tags": ["Arcade"]},
    )

    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    logs = json.loads(task["logs"])
    messages = [entry["message"] for entry in logs]
    agents = [entry["agent"] for entry in logs]
    assert messages == [
        "Task queued",
        "Assets prepared",
        "Design prepared",
        "Programming completed",
        "QA completed",
        "Game bundle generated",
        "Artifact stored",
        "Draft saved",
    ]
    assert agents == [
        "Orchestrator",
        "Asset Agent",
        "Design Agent",
        "Programming Agent",
        "QA Agent",
        "Orchestrator",
        "Storage Agent",
        "Orchestrator",
    ]
    assert task["status_message"] == "Draft saved"


def test_generation_injects_uploaded_assets_into_game_bundle(client):
    token = auth_token(client)
    upload = client.post(
        "/api/assets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("hero.png", b"fake-png", "image/png")},
    )
    assert upload.status_code == 200

    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "prompt": "make a clicker using the uploaded hero art",
            "title": "Asset Injection Clicker",
            "tags": ["Arcade"],
            "asset_ids": [upload.json()["id"]],
        },
    )

    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    asset = task["artifact_manifest"]["assets"][0]
    assert asset["bundle_path"] == "assets/hero.png"
    assert asset["object_key"].endswith(f"games/{task['id']}/assets/hero.png")
    assert asset["url"].endswith(f"/gameweb-test/games/{task['id']}/assets/hero.png")
    assert task["artifact_manifest"]["storage"]["objects"]["assets/hero.png"]["url"] == asset["url"]

    html = client.get(f"/assets/gameweb-test/games/{task['id']}/index.html")
    assert html.status_code == 200
    assert 'src="assets/hero.png"' in html.text


def test_generation_reads_uploaded_asset_content_from_object_storage(monkeypatch):
    from app.models import UploadedAsset
    from app.services import generation_service

    class FakeObjectStorage:
        def read_object(self, key):
            assert key == "uploads/user-1/sprite.png"
            return b"sprite-bytes"

    monkeypatch.setattr(generation_service, "ObjectStorage", FakeObjectStorage)
    asset = UploadedAsset(
        user_id="user-1",
        file_name="sprite.png",
        file_type="image/png",
        file_url="https://cdn.example.com/uploads/user-1/sprite.png",
        storage_path="uploads/user-1/sprite.png",
    )

    assert generation_service.read_uploaded_asset_content(asset) == b"sprite-bytes"


def test_generation_task_history_lists_current_user_tasks(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a clicker", "title": "History Clicker", "tags": ["Arcade"]},
    )
    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])

    history = client.get("/api/generation-tasks", headers={"Authorization": f"Bearer {token}"})

    assert history.status_code == 200
    items = history.json()["items"]
    assert len(items) == 1
    assert items[0]["prompt"] == "make a clicker"
    assert items[0]["status"] == "succeeded"
    assert items[0]["result_game_id"] == task["result_game_id"]
    assert items[0]["publication_status"] == "draft"


def test_generation_task_history_reflects_game_publication_status(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a clicker", "title": "Publishable Clicker", "tags": ["Arcade"]},
    )
    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    game_id = task["result_game_id"]

    unpublished = client.post(f"/api/games/{game_id}/unpublish", headers={"Authorization": f"Bearer {token}"})
    assert unpublished.status_code == 200
    history = client.get("/api/generation-tasks", headers={"Authorization": f"Bearer {token}"})

    assert history.status_code == 200
    assert history.json()["items"][0]["publication_status"] == "draft"


def test_generation_task_history_can_delete_own_task(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a clicker", "title": "Disposable Clicker", "tags": ["Arcade"]},
    )
    assert response.status_code == 201
    task_id = response.json()["id"]
    wait_for_task(client, token, task_id)

    deleted = client.delete(f"/api/generation-tasks/{task_id}", headers={"Authorization": f"Bearer {token}"})

    assert deleted.status_code == 204
    history = client.get("/api/generation-tasks", headers={"Authorization": f"Bearer {token}"})
    assert history.status_code == 200
    assert history.json()["items"] == []
    detail = client.get(f"/api/generation-tasks/{task_id}", headers={"Authorization": f"Bearer {token}"})
    assert detail.status_code == 404


def test_generation_task_history_delete_removes_artifacts_and_generated_game(client):
    from app.config import settings
    from app.database import SessionLocal
    from app.models import Game, GenerationTask

    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a disposable bundle", "title": "Disposable Bundle", "tags": ["Arcade"]},
    )
    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    task_id = task["id"]
    game_id = task["result_game_id"]
    index_path = Path(settings.storage_root) / settings.object_storage_bucket / "games" / task_id / "index.html"
    cover_path = Path(settings.storage_root) / settings.object_storage_bucket / "games" / task_id / "cover.svg"
    assert index_path.exists()
    assert cover_path.exists()

    deleted = client.delete(f"/api/generation-tasks/{task_id}", headers={"Authorization": f"Bearer {token}"})

    assert deleted.status_code == 204
    assert not index_path.exists()
    assert not cover_path.exists()
    db = SessionLocal()
    try:
        assert db.get(GenerationTask, task_id) is None
        assert db.get(Game, game_id) is None
    finally:
        db.close()


def test_generation_task_history_delete_rejects_other_users(client):
    owner_token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"prompt": "make a clicker", "title": "Private Clicker", "tags": ["Arcade"]},
    )
    assert response.status_code == 201
    wait_for_task(client, owner_token, response.json()["id"])
    client.post(
        "/api/auth/register",
        json={"email": "other@example.com", "password": "secret123", "display_name": "Other"},
    )
    other_login = client.post("/api/auth/login", json={"email": "other@example.com", "password": "secret123"})
    other_token = other_login.json()["access_token"]

    deleted = client.delete(
        f"/api/generation-tasks/{response.json()['id']}",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert deleted.status_code == 404
    owner_history = client.get("/api/generation-tasks", headers={"Authorization": f"Bearer {owner_token}"})
    assert len(owner_history.json()["items"]) == 1


def test_generation_writes_rich_manifest_and_agent_metadata(client):
    token = auth_token(client)
    upload = client.post(
        "/api/assets/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("concept.txt", b"sprite-data", "text/plain")},
    )
    assert upload.status_code == 200

    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "prompt": "make a quiz with uploaded notes",
            "title": "Manifest Quiz",
            "tags": ["Quiz"],
            "asset_ids": [upload.json()["id"]],
        },
    )

    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    assert task["artifact_manifest"]["schema_version"] == "gameweb.bundle.v1"
    assert task["artifact_manifest"]["storage"]["provider"] == "local"
    assert task["artifact_manifest"]["storage"]["bucket"] == "gameweb-test"
    assert task["artifact_manifest"]["agent"]["mode"] == "template-agent"
    assert task["artifact_manifest"]["agent"]["template"] == "quiz"
    assert task["artifact_manifest"]["safety"]["status"] == "passed"
    assert task["artifact_manifest"]["cost"]["estimated_tokens"] > 0
    assert task["artifact_manifest"]["version"]["number"] == 1
    assert task["artifact_manifest"]["assets"][0]["file_name"] == "concept.txt"
    logs = json.loads(task["logs"])
    messages = [entry["message"] for entry in logs]
    assert "Assets prepared" in messages
    assert "Game bundle generated" in messages
    assert "Assets attached: concept.txt" in messages
    assert messages[-1] == "Draft saved"


def test_generation_uses_configured_openai_compatible_agent(client, monkeypatch):
    from app.agents.template_agent import BundleResult
    from app.config import settings
    from app.agents import game_generator

    def fake_generate(self, game_id, title, prompt, tags, assets=None):
        return BundleResult(
            template="llm-generated",
            manifest={
                "schema_version": "gameweb.bundle.v1",
                "id": game_id,
                "title": title,
                "template": "llm-generated",
                "tags": tags,
                "entrypoint": "index.html",
                "files": ["index.html", "metadata.json", "cover.svg"],
                "storage": {},
                "agent": {"mode": "openai-compatible", "template": "llm-generated", "steps": ["llm-generation"]},
                "safety": {"status": "passed", "checks": []},
                "cost": {"currency": "USD", "estimated_tokens": 99, "estimated_usd": 0.0},
                "version": {"number": 1, "remix_of": None},
                "assets": assets or [],
            },
            files={
                "index.html": b"<!doctype html><html><body>LLM game</body></html>",
                "cover.svg": b"<svg></svg>",
            },
        )

    monkeypatch.setattr(settings, "llm_provider", "openai-compatible")
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(game_generator.OpenAICompatibleAgent, "generate_game_bundle", fake_generate)
    token = auth_token(client)

    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make an llm generated platformer", "title": "LLM Platformer", "tags": ["Arcade"]},
    )

    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    assert task["status"] == "succeeded"
    assert task["artifact_manifest"]["agent"]["mode"] == "openai-compatible"
    assert task["artifact_manifest"]["cost"]["estimated_tokens"] == 99
