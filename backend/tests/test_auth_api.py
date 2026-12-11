def register(client, email="user@example.com", password="Passw0rd!123"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "password_confirm": password},
    )


def login(client, email="user@example.com", password="Passw0rd!123"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_register_returns_tokens(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == "user@example.com"


def test_duplicate_email_is_rejected(client, user):
    assert register(client).status_code == 409


def test_weak_password_is_rejected(client):
    assert register(client, password="abcdefgh").status_code == 422
    assert register(client, password="short").status_code == 422


def test_login_and_me(client, user):
    response = login(client)
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == user["email"]


def test_wrong_password_is_rejected(client, user):
    assert login(client, password="Wrong0rd!123").status_code == 401


def test_lockout_after_five_attempts(client, user):
    for _ in range(4):
        assert login(client, password="Wrong0rd!123").status_code == 401
    assert login(client, password="Wrong0rd!123").status_code == 423
    assert login(client).status_code == 423


def test_refresh_returns_new_tokens(client, user):
    response = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": user["refresh"]}
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_logout_revokes_access_and_refresh(client, user):
    assert client.post("/api/v1/auth/logout", headers=user["headers"]).status_code == 204
    assert client.get("/api/v1/users/me", headers=user["headers"]).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": user["refresh"]}
        ).status_code
        == 401
    )


def test_protected_route_requires_token(client):
    assert client.get("/api/v1/users/me").status_code == 401
