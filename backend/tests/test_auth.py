# ===== Yeh file kya karti hai =====
# Login/register/password/rate-limit/account delete ke tests.

from app.core.rate_limit import limiter


def test_register_logs_in_directly_then_login_and_me(client):
    r = client.post("/auth/register", json={"email": "New@Example.com", "password": "abc12345", "full_name": " Asha "})
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "candidate"
    assert r.json()["user"]["email"] == "new@example.com"
    assert "access_token" in r.json() and "pf_access" in r.cookies  # logged in straight away, no email code

    r = client.post("/auth/login", json={"email": "new@example.com", "password": "abc12345"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["full_name"] == "Asha"
    assert "password_hash" not in me


def test_email_code_endpoints_are_gone(client):
    assert client.post("/auth/verify-email", json={"email": "a@example.com", "code": "123456"}).status_code == 404
    assert client.post("/auth/resend-code", json={"email": "a@example.com"}).status_code == 404


def test_duplicate_email_rejected(client, candidate):
    r = client.post("/auth/register", json={"email": "candidate@example.com", "password": "abc12345", "full_name": "X"})
    assert r.status_code == 409


def test_weak_password_rejected(client):
    r = client.post("/auth/register", json={"email": "w@example.com", "password": "short", "full_name": "W"})
    assert r.status_code == 422
    r = client.post("/auth/register", json={"email": "w@example.com", "password": "onlyletters", "full_name": "W"})
    assert r.status_code == 422


def test_wrong_password_and_unknown_email_same_error(client, candidate):
    a = client.post("/auth/login", json={"email": "candidate@example.com", "password": "wrong999"})
    b = client.post("/auth/login", json={"email": "nobody@example.com", "password": "wrong999"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_invalid_token_rejected(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401


def test_cannot_self_register_as_admin(client):
    r = client.post(
        "/auth/register", json={"email": "sneaky@example.com", "password": "abc12345", "full_name": "S", "role": "admin"}
    )
    assert r.status_code == 201 and r.json()["user"]["role"] == "candidate"


def test_account_left_unverified_by_old_code_flow_can_finish_registering(client, db):
    # Accounts created while email codes were required may never have been verified.
    db.execute(
        "INSERT INTO users (email, full_name, password_hash, role, email_verified) "
        "VALUES ('old@example.com', 'Old', 'x', 'candidate', false)"
    )
    r = client.post("/auth/register", json={"email": "old@example.com", "password": "realpass1", "full_name": "Real"})
    assert r.status_code == 201 and r.json()["user"]["full_name"] == "Real"
    assert client.post("/auth/login", json={"email": "old@example.com", "password": "realpass1"}).status_code == 200


def test_change_password(client, candidate):
    r = client.post("/auth/me/password", json={"current_password": "wrong", "new_password": "newpass123"}, headers=candidate)
    assert r.status_code == 400
    r = client.post("/auth/me/password", json={"current_password": "Passw0rd!", "new_password": "newpass123"}, headers=candidate)
    assert r.status_code == 200
    assert client.post("/auth/login", json={"email": "candidate@example.com", "password": "newpass123"}).status_code == 200


def test_login_rate_limited(client):
    limiter.enabled = True
    codes = [
        client.post("/auth/login", json={"email": "x@example.com", "password": "nope1234"}).status_code for _ in range(12)
    ]
    assert 429 in codes


def test_account_deletion_removes_data(client, candidate):
    tid = client.get("/assessments/templates", headers=candidate).json()[0]["id"]
    assert client.post("/assessments/attempts", json={"template_id": tid}, headers=candidate).status_code == 201
    r = client.delete("/auth/me", headers=candidate)
    assert r.status_code == 200
    assert client.get("/auth/me", headers=candidate).status_code == 401
