# ===== Yeh file kya karti hai =====
# Admin dashboard routes ke tests: sirf admin, overview ke numbers, users list/search, role badalna,
# account disable karna, aur admin khud ko lock-out nahi kar sakta.


def test_admin_routes_need_admin(client, candidate):
    for path in ("/admin/overview", "/admin/users"):
        assert client.get(path, headers=candidate).status_code == 403
        assert client.get(path).status_code == 401
    assert client.patch("/admin/users/1", json={"role": "admin"}, headers=candidate).status_code == 403


def test_overview_numbers(client, admin, candidate):
    r = client.get("/admin/overview", headers=admin)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["users"]["total"] >= 2 and data["users"]["admins"] >= 1
    q = data["questions"]
    assert q["total"] >= q["active"] > 0
    assert sum(q["by_source"].values()) == q["total"] and "authentic" in q["by_source"]
    assert {"attempts", "interviews", "coding_submissions", "companies"} <= set(data["activity"])
    assert data["active_batch"]["size"] > 0 and 0 <= data["active_batch"]["utilization"] <= 1
    assert "password_hash" not in r.text


def test_users_list_search_and_activity(client, admin, candidate, other_candidate):
    r = client.get("/admin/users", params={"q": "other@"}, headers=admin)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1 and body["items"][0]["email"] == "other@example.com"
    assert body["items"][0]["attempts"] == 0 and "password_hash" not in body["items"][0]
    admins = client.get("/admin/users", params={"role": "admin"}, headers=admin).json()
    assert [u["email"] for u in admins["items"]] == ["admin@example.com"]


def test_promote_and_disable_user(client, admin, candidate):
    uid = client.get("/auth/me", headers=candidate).json()["id"]
    r = client.patch(f"/admin/users/{uid}", json={"role": "admin"}, headers=admin)
    assert r.status_code == 200 and r.json()["role"] == "admin"
    assert client.get("/admin/overview", headers=candidate).status_code == 200  # now an admin
    r = client.patch(f"/admin/users/{uid}", json={"role": "candidate", "is_active": False}, headers=admin)
    assert r.json()["is_active"] is False
    assert client.get("/auth/me", headers=candidate).status_code == 401  # disabled: session stops working
    login = client.post("/auth/login", json={"email": "candidate@example.com", "password": "Passw0rd!"})
    assert login.status_code == 401
    client.patch(f"/admin/users/{uid}", json={"is_active": True}, headers=admin)
    assert client.post("/auth/login", json={"email": "candidate@example.com", "password": "Passw0rd!"}).status_code == 200


def test_admin_cannot_change_self_or_unknown_user(client, admin):
    me = client.get("/auth/me", headers=admin).json()["id"]
    r = client.patch(f"/admin/users/{me}", json={"role": "candidate"}, headers=admin)
    assert r.status_code == 400 and r.json()["error"]["code"] == "cannot_change_self"
    assert client.patch("/admin/users/99999999", json={"is_active": False}, headers=admin).status_code == 404
