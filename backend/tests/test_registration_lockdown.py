from app.core.config import settings


def test_registration_blocked_when_disabled(client, monkeypatch):
    monkeypatch.setattr(settings, "ALLOW_PUBLIC_REGISTRATION", False)
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Blocked", "email": "blocked@example.com", "password": "secret1234"},
    )
    assert response.status_code == 403


def test_google_login_requires_credential(client):
    response = client.post("/api/v1/auth/google-login", json={"email": "x@example.com", "name": "X"})
    assert response.status_code in (400, 422)
