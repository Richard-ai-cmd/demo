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


def test_create_generation_task_publishes_game(client):
    token = auth_token(client)
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a meteor dodging game", "title": "Meteor Dodge", "tags": ["Action"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "succeeded"
    assert body["progress"] == 100
    assert body["result_game_id"] is not None

    games = client.get("/api/games?q=Meteor")
    assert games.status_code == 200
    assert games.json()["items"][0]["title"] == "Meteor Dodge"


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
    body = response.json()
    assert body["status"] == "succeeded"
    assert "Assets attached" in body["logs"]
