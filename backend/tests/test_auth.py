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


# ---------------------------------------------------------------- forgot / reset password

def _reset_link_token(text: str) -> str:
    import re

    match = re.search(r"/reset-password\?token=([A-Za-z0-9_\-]+)", text)
    assert match, text
    return match.group(1)


def test_forgot_password_sends_one_time_link_and_logs_in(client, candidate, monkeypatch):
    from app.core import email
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_provider", "memory")
    email.outbox.clear()
    r = client.post("/auth/forgot-password", json={"email": "Candidate@Example.com"})
    assert r.status_code == 200 and r.json()["delivery"] == "email"
    assert len(email.outbox) == 1 and email.outbox[0]["to"] == "candidate@example.com"
    token = _reset_link_token(email.outbox[0]["text"])

    check = client.post("/auth/reset-password/check", json={"token": token})
    assert check.status_code == 200 and check.json()["email"].startswith("c") and "*" in check.json()["email"]

    r = client.post("/auth/reset-password", json={"token": token, "new_password": "NewPass123"})
    assert r.status_code == 200 and r.json()["user"]["email"] == "candidate@example.com"
    new_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/auth/me", headers=new_headers).status_code == 200
    # the session from before the reset no longer works
    assert client.get("/auth/me", headers=candidate).status_code == 401
    # old password fails, new one works
    assert client.post("/auth/login", json={"email": "candidate@example.com", "password": "Passw0rd!"}).status_code == 401
    assert client.post("/auth/login", json={"email": "candidate@example.com", "password": "NewPass123"}).status_code == 200
    # the link works only once
    again = client.post("/auth/reset-password", json={"token": token, "new_password": "Another123"})
    assert again.status_code == 400 and again.json()["error"]["code"] == "invalid_reset_link"


def test_forgot_password_same_answer_for_unknown_email(client, candidate, monkeypatch):
    from app.core import email
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_provider", "memory")
    email.outbox.clear()
    known = client.post("/auth/forgot-password", json={"email": "candidate@example.com"}).json()
    unknown = client.post("/auth/forgot-password", json={"email": "nobody@example.com"}).json()
    assert known == unknown
    assert [m["to"] for m in email.outbox] == ["candidate@example.com"]


def test_new_reset_link_retires_the_old_one(client, candidate, monkeypatch):
    from app.core import email
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_provider", "memory")
    email.outbox.clear()
    client.post("/auth/forgot-password", json={"email": "candidate@example.com"})
    client.post("/auth/forgot-password", json={"email": "candidate@example.com"})
    first, second = (_reset_link_token(m["text"]) for m in email.outbox)
    assert client.post("/auth/reset-password/check", json={"token": first}).status_code == 400
    assert client.post("/auth/reset-password/check", json={"token": second}).status_code == 200


def test_expired_or_bogus_reset_token_rejected(client, candidate, db, monkeypatch):
    from app.core import email
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_provider", "memory")
    email.outbox.clear()
    client.post("/auth/forgot-password", json={"email": "candidate@example.com"})
    token = _reset_link_token(email.outbox[0]["text"])
    db.execute("UPDATE password_reset_tokens SET expires_at = now() - interval '1 minute'")
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "NewPass123"}).status_code == 400
    assert client.post("/auth/reset-password/check", json={"token": "x" * 43}).status_code == 400


def test_reset_password_enforces_strength(client, candidate, monkeypatch):
    from app.core import email
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_provider", "memory")
    email.outbox.clear()
    client.post("/auth/forgot-password", json={"email": "candidate@example.com"})
    token = _reset_link_token(email.outbox[0]["text"])
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "letters"}).status_code == 422


def test_forgot_password_without_email_points_to_admin(client, candidate, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_provider", "none")
    r = client.post("/auth/forgot-password", json={"email": "candidate@example.com"})
    assert r.status_code == 200 and r.json()["delivery"] == "unavailable"


def test_admin_creates_reset_link(client, admin, candidate, candidate_user):
    r = client.post(f"/admin/users/{candidate_user}/reset-link", headers=admin)
    assert r.status_code == 200
    token = _reset_link_token(r.json()["link"])
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "NewPass123"}).status_code == 200
    # candidates can't create links
    assert client.post(f"/admin/users/{candidate_user}/reset-link", headers=candidate).status_code in (401, 403)


def test_change_password_signs_out_other_sessions(client, candidate):
    other = client.post("/auth/login", json={"email": "candidate@example.com", "password": "Passw0rd!"}).json()
    other_headers = {"Authorization": f"Bearer {other['access_token']}"}
    client.cookies.clear()
    r = client.post("/auth/me/password", json={"current_password": "Passw0rd!", "new_password": "NewPass123"}, headers=candidate)
    assert r.status_code == 200 and "pf_access" in r.cookies  # this device gets a fresh session
    assert client.get("/auth/me", headers=other_headers).status_code == 401
