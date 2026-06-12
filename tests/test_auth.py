from tests.conftest import auth_headers, register


async def test_register_creates_user_and_couple(client):
    r = await register(client, "elif@example.com", "Elif")
    assert r.status_code == 201
    body = r.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == "elif@example.com"
    assert body["user"]["name"] == "Elif"
    assert body["user"]["couple_id"] is not None
    assert body["user"]["notifications_enabled"] is True


async def test_register_duplicate_email_conflict(client):
    await register(client, "elif@example.com", "Elif")
    r = await register(client, "elif@example.com", "Başkası")
    assert r.status_code == 409
    assert r.json()["detail"] == "Bu e-posta zaten kayıtlı"


async def test_login_success_and_wrong_password(client):
    await register(client, "elif@example.com", "Elif")

    ok = await client.post(
        "/api/v1/auth/login",
        json={"email": "elif@example.com", "password": "sifre123"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["name"] == "Elif"

    bad = await client.post(
        "/api/v1/auth/login",
        json={"email": "elif@example.com", "password": "yanlis"},
    )
    assert bad.status_code == 401


async def test_refresh_returns_working_access_token(client):
    r = await register(client, "elif@example.com", "Elif")
    refresh_token = r.json()["refresh_token"]

    rr = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert rr.status_code == 200
    new_access = rr.json()["access_token"]

    me = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"}
    )
    assert me.status_code == 200


async def test_refresh_rejects_access_token(client):
    r = await register(client, "elif@example.com", "Elif")
    access_token = r.json()["access_token"]
    rr = await client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert rr.status_code == 401


async def test_me_requires_token(client):
    r = await client.get("/api/v1/auth/me")
    assert r.status_code == 401

    r = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer bozuk"})
    assert r.status_code == 401


async def test_me_includes_couple_and_partner(client):
    r1 = await register(client, "elif@example.com", "Elif")
    h1 = auth_headers(r1)

    me = (await client.get("/api/v1/auth/me", headers=h1)).json()
    assert me["couple"]["partner"] is None
    assert me["couple"]["budget"] == 250000

    invite_code = me["couple"]["invite_code"]
    await register(client, "mert@example.com", "Mert", invite_code=invite_code)

    me = (await client.get("/api/v1/auth/me", headers=h1)).json()
    assert me["couple"]["partner"]["name"] == "Mert"
