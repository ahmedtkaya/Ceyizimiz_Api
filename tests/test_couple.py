from tests.conftest import auth_headers, register, register_couple


async def test_register_with_invite_joins_couple(client):
    h1, h2 = await register_couple(client)
    couple1 = (await client.get("/api/v1/couple", headers=h1)).json()
    couple2 = (await client.get("/api/v1/couple", headers=h2)).json()
    assert couple1["id"] == couple2["id"]
    assert sorted(u["name"] for u in couple1["users"]) == ["Elif", "Mert"]


async def test_register_with_invalid_invite_code(client):
    r = await register(client, "x@example.com", "X", invite_code="YOKBOYLE")
    assert r.status_code == 409
    assert r.json()["detail"] == "Geçersiz davet kodu"


async def test_full_couple_rejects_third_member(client):
    h1, _ = await register_couple(client)
    invite_code = (await client.get("/api/v1/couple", headers=h1)).json()["invite_code"]
    r = await register(client, "ucuncu@example.com", "Üçüncü", invite_code=invite_code)
    assert r.status_code == 409


async def test_new_invite_invalidates_old_code(client):
    r1 = await register(client, "elif@example.com", "Elif")
    h1 = auth_headers(r1)
    old_code = (await client.get("/api/v1/couple", headers=h1)).json()["invite_code"]

    inv = await client.post("/api/v1/couple/invite", headers=h1)
    assert inv.status_code == 200
    body = inv.json()
    assert body["invite_code"] != old_code
    assert body["invite_code"] in body["invite_url"]

    r = await register(client, "mert@example.com", "Mert", invite_code=old_code)
    assert r.status_code == 409

    r = await register(client, "mert@example.com", "Mert", invite_code=body["invite_code"])
    assert r.status_code == 201


async def test_patch_couple_budget_and_wedding_date(client):
    r1 = await register(client, "elif@example.com", "Elif")
    h1 = auth_headers(r1)

    r = await client.patch(
        "/api/v1/couple",
        json={"budget": 300000, "wedding_date": "2026-06-14"},
        headers=h1,
    )
    assert r.status_code == 200
    assert r.json()["budget"] == 300000
    assert r.json()["wedding_date"] == "2026-06-14"

    r = await client.patch("/api/v1/couple", json={"budget": 0}, headers=h1)
    assert r.status_code == 422


async def test_join_deletes_old_solo_couple(client, db_factory):
    from sqlalchemy import func, select

    from app.models import Couple

    r1 = await register(client, "elif@example.com", "Elif")
    h1 = auth_headers(r1)
    invite_code = (await client.get("/api/v1/couple", headers=h1)).json()["invite_code"]

    # Mert kendi başına kayıt olur (kendi couple'ı oluşur), sonra Elif'inkine katılır
    r2 = await register(client, "mert@example.com", "Mert")
    h2 = auth_headers(r2)
    old_couple_id = r2.json()["user"]["couple_id"]

    r = await client.post("/api/v1/couple/join", json={"invite_code": invite_code}, headers=h2)
    assert r.status_code == 200
    assert r.json()["id"] != old_couple_id
    assert sorted(u["name"] for u in r.json()["users"]) == ["Elif", "Mert"]

    async with db_factory() as session:
        count = await session.scalar(select(func.count(Couple.id)))
    assert count == 1


async def test_join_full_couple_rejected(client):
    h1, _ = await register_couple(client)
    invite_code = (await client.get("/api/v1/couple", headers=h1)).json()["invite_code"]

    r3 = await register(client, "ucuncu@example.com", "Üçüncü")
    h3 = auth_headers(r3)
    r = await client.post("/api/v1/couple/join", json={"invite_code": invite_code}, headers=h3)
    assert r.status_code == 409


async def test_update_me(client):
    r1 = await register(client, "elif@example.com", "Elif")
    h1 = auth_headers(r1)

    r = await client.patch(
        "/api/v1/users/me",
        json={"name": "Elif Yılmaz", "notifications_enabled": False},
        headers=h1,
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Elif Yılmaz"
    assert r.json()["notifications_enabled"] is False
