# ===== Yeh file kya karti hai =====
# Login/register/password/rate-limit/account delete ke tests.

from app.core.email import outbox
from app.core.rate_limit import limiter
from tests.conftest import last_code


def test_register_verify_login_me(client):
    r = client.post("/auth/register", json={"email": "New@Example.com", "password": "abc12345", "full_name": " Asha "})
    assert r.status_code == 201
    assert r.json()["verification_required"] is True
    assert "access_token" not in r.json() and "pf_access" not in r.cookies  # no login before verifying
    assert outbox[-1]["to"] == "new@example.com"

    # Login before verifying: right password -> 403 email_not_verified, no token.
    r = client.post("/auth/login", json={"email": "new@example.com", "password": "abc12345"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_not_verified"

    r = client.post("/auth/verify-email", json={"email": "new@example.com", "code": last_code("new@example.com")})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "candidate"
    assert r.json()["user"]["email"] == "new@example.com"
    assert "pf_access" in r.cookies  # httpOnly session cookie set

    r = client.post("/auth/login", json={"email": "new@example.com", "password": "abc12345"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["full_name"] == "Asha"
    assert "password_hash" not in me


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
    assert r.status_code == 201
    r = client.post("/auth/verify-email", json={"email": "sneaky@example.com", "code": last_code("sneaky@example.com")})
    assert r.status_code == 200 and r.json()["user"]["role"] == "candidate"


def _start(client, email="otp@example.com"):
    assert client.post("/auth/register", json={"email": email, "password": "abc12345", "full_name": "O"}).status_code == 201
    return last_code(email)


def test_wrong_code_rejected_and_attempts_capped(client):
    code = _start(client)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        r = client.post("/auth/verify-email", json={"email": "otp@example.com", "code": wrong})
        assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_code"
    # After 5 misses even the right code is refused until a new one is requested.
    r = client.post("/auth/verify-email", json={"email": "otp@example.com", "code": code})
    assert r.status_code == 400 and r.json()["error"]["code"] == "too_many_attempts"


def test_expired_code_rejected(client, db):
    code = _start(client)
    db.execute("UPDATE email_verification_codes SET expires_at = now() - interval '1 minute'")
    r = client.post("/auth/verify-email", json={"email": "otp@example.com", "code": code})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_code"


def test_code_is_single_use_and_not_stored_in_plain_text(client, db):
    code = _start(client)
    stored = db.fetch_value("SELECT code_hash FROM email_verification_codes")
    assert stored != code and len(stored) == 64
    assert client.post("/auth/verify-email", json={"email": "otp@example.com", "code": code}).status_code == 200
    r = client.post("/auth/verify-email", json={"email": "otp@example.com", "code": code})
    assert r.status_code == 400  # already verified


def test_resend_code_cooldown_and_replaces_old_code(client, db):
    first = _start(client)
    r = client.post("/auth/resend-code", json={"email": "otp@example.com"})
    assert r.status_code == 200 and len(outbox) == 1  # inside 60s cooldown: nothing new sent
    db.execute("UPDATE email_verification_codes SET sent_at = now() - interval '2 minutes'")
    client.post("/auth/resend-code", json={"email": "otp@example.com"})
    assert len(outbox) == 2
    second = last_code("otp@example.com")
    if first != second:
        r = client.post("/auth/verify-email", json={"email": "otp@example.com", "code": first})
        assert r.status_code == 400  # old code no longer works
    assert client.post("/auth/verify-email", json={"email": "otp@example.com", "code": second}).status_code == 200


def test_resend_code_same_answer_for_unknown_email(client):
    a = client.post("/auth/resend-code", json={"email": "nobody@example.com"})
    _start(client)
    b = client.post("/auth/resend-code", json={"email": "otp@example.com"})
    assert a.status_code == b.status_code == 200 and a.json() == b.json()


def test_unverified_email_can_be_reclaimed_by_reregistering(client):
    # Someone registers an address they don't own; the real owner registers again and verifies.
    _start(client, "owner@example.com")
    r = client.post("/auth/register", json={"email": "owner@example.com", "password": "realpass1", "full_name": "Real"})
    assert r.status_code == 201
    r = client.post("/auth/verify-email", json={"email": "owner@example.com", "code": last_code("owner@example.com")})
    assert r.status_code == 200 and r.json()["user"]["full_name"] == "Real"
    assert client.post("/auth/login", json={"email": "owner@example.com", "password": "realpass1"}).status_code == 200


def test_unverified_login_wrong_password_still_401(client):
    _start(client)
    r = client.post("/auth/login", json={"email": "otp@example.com", "password": "wrong999"})
    assert r.status_code == 401  # never reveals that the account exists but is unverified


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
