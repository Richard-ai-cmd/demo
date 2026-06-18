def test_register_login_me_logout_flow(client):
    register = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "secret123", "display_name": "User"},
    )
    assert register.status_code == 201
    assert register.json()["email"] == "user@example.com"
    assert "password" not in register.json()

    login = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "secret123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["display_name"] == "User"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert logout.json() == {"message": "logged out"}


def test_login_rejects_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"email": "bad@example.com", "password": "secret123", "display_name": "Bad"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "bad@example.com", "password": "wrong"},
    )
    assert response.status_code == 401


def test_protected_me_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
