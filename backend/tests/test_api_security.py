"""Authentication, readiness, and ownership integration tests."""


def register(client, email: str):
    response = client.post("/api/auth/register", json={"full_name": "Test Candidate", "email": email, "password": "Password1", "confirm_password": "Password1"})
    assert response.status_code == 201
    return response.json()


def auth_header(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_health_ready_and_security_headers(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
    response = client.get("/api/resumes")
    assert response.status_code == 401
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Request-ID"]


def test_authentication_and_refresh_rotation(client):
    tokens = register(client, "security@example.com")
    assert client.get("/api/users/me", headers=auth_header(tokens)).status_code == 200
    refreshed = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    assert client.post("/api/auth/logout", json={"refresh_token": refreshed.json()["refresh_token"]}).status_code == 204


def test_users_cannot_access_other_users_resources(client):
    first = register(client, "first@example.com")
    second = register(client, "second@example.com")
    assert client.get("/api/resumes/999", headers=auth_header(first)).status_code == 404
    assert client.get("/api/interviews/999", headers=auth_header(second)).status_code == 404
    assert client.get("/api/reports/999", headers=auth_header(first)).status_code == 404


def test_profile_password_and_account_deletion(client):
    tokens = register(client, "profile@example.com")
    headers = auth_header(tokens)
    updated = client.patch("/api/users/me", headers=headers, json={"full_name": "Updated Candidate"})
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Candidate"
    assert client.post("/api/users/me/password", headers=headers, json={"current_password": "wrong", "new_password": "NewPassword1"}).status_code == 400
    assert client.post("/api/users/me/password", headers=headers, json={"current_password": "Password1", "new_password": "NewPassword1"}).status_code == 204
    assert client.post("/api/auth/login", json={"email": "profile@example.com", "password": "NewPassword1"}).status_code == 200
    assert client.request("DELETE", "/api/users/me", headers=headers, json={"password": "NewPassword1"}).status_code == 204
    assert client.get("/api/users/me", headers=headers).status_code == 401
