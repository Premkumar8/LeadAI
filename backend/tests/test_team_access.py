from app.models.crm import User


def _register_and_login(client, email):
    client.post("/api/v1/auth/register", json={"name": email, "email": email, "password": "password123"})
    r = client.post("/api/v1/auth/login", data={"username": email, "password": "password123"})
    return r.json()["access_token"], r.json()["user"]["id"]


def test_member_cannot_list_or_change_roles(client):
    token, _ = _register_and_login(client, "member1@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/users", headers=headers).status_code == 403
    other_token, other_id = _register_and_login(client, "member2@example.com")
    r = client.patch(f"/api/v1/auth/users/{other_id}/role", json={"role": "admin"}, headers=headers)
    assert r.status_code == 403


def test_admin_can_list_and_change_roles_but_not_demote_self(client, db):
    token, admin_id = _register_and_login(client, "boss@example.com")
    db.query(User).filter(User.email == "boss@example.com").update({"role": "admin"})
    db.commit()
    headers = {"Authorization": f"Bearer {token}"}

    listing = client.get("/api/v1/auth/users", headers=headers)
    assert listing.status_code == 200
    assert any(u["email"] == "boss@example.com" for u in listing.json())

    _, staff_id = _register_and_login(client, "staff@example.com")
    r = client.patch(f"/api/v1/auth/users/{staff_id}/role", json={"role": "manager"}, headers=headers)
    assert r.status_code == 200 and r.json()["role"] == "manager"

    self_demote = client.patch(f"/api/v1/auth/users/{admin_id}/role", json={"role": "member"}, headers=headers)
    assert self_demote.status_code == 400


def test_google_login_does_not_create_accounts(client):
    # A verified Google token for an address nobody invited must not create an account.
    # Without GOOGLE_CLIENT_ID configured the endpoint refuses outright, which is the case tested here.
    r = client.post("/api/v1/auth/google-login", json={"credential": "fake"})
    assert r.status_code in (400, 401, 403)
