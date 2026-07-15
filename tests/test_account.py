from sqlalchemy import func, select

from app.models import Couple, Product, User
from tests.conftest import auth_headers, register, register_couple

ME = "/api/v1/users/me"
PRODUCTS = "/api/v1/products"


async def _create_product(client, headers, name):
    r = await client.post(
        PRODUCTS, json={"name": name, "category": "Mutfak", "price": 1000}, headers=headers
    )
    assert r.status_code == 201
    return r.json()


async def test_delete_requires_confirmation_text(client):
    h = auth_headers(await register(client, "elif@example.com", "Elif"))

    for confirmation in ["", "sil", "delet", "DELETE ME"]:
        r = await client.request("DELETE", ME, json={"confirmation": confirmation}, headers=h)
        assert r.status_code == 400
        assert "delete" in r.json()["detail"]

    # Hesap hala duruyor
    assert (await client.get("/api/v1/auth/me", headers=h)).status_code == 200


async def test_delete_accepts_confirmation_case_insensitively(client):
    h = auth_headers(await register(client, "elif@example.com", "Elif"))
    r = await client.request("DELETE", ME, json={"confirmation": "  DELETE  "}, headers=h)
    assert r.status_code == 204


async def test_delete_requires_auth(client):
    r = await client.request("DELETE", ME, json={"confirmation": "delete"})
    assert r.status_code == 401


async def test_delete_solo_user_removes_couple_and_products(client, db_factory):
    r1 = await register(client, "elif@example.com", "Elif")
    h = auth_headers(r1)
    await _create_product(client, h, "Çay Makinesi")

    r = await client.request("DELETE", ME, json={"confirmation": "delete"}, headers=h)
    assert r.status_code == 204

    async with db_factory() as s:
        assert await s.scalar(select(func.count(User.id))) == 0
        assert await s.scalar(select(func.count(Couple.id))) == 0
        assert await s.scalar(select(func.count(Product.id))) == 0


async def test_deleted_user_tokens_are_rejected(client):
    r1 = await register(client, "elif@example.com", "Elif")
    h = auth_headers(r1)
    refresh_token = r1.json()["refresh_token"]

    assert (
        await client.request("DELETE", ME, json={"confirmation": "delete"}, headers=h)
    ).status_code == 204

    # Flutter tarafi otomatik cikis yapar: her iki token da artik 401
    assert (await client.get("/api/v1/auth/me", headers=h)).status_code == 401
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert r.status_code == 401


async def test_delete_with_partner_keeps_couple_and_transfers_products(client, db_factory):
    h_elif, h_mert = await register_couple(client)
    await _create_product(client, h_elif, "Elif'in ürünü")
    await _create_product(client, h_mert, "Mert'in ürünü")

    r = await client.request("DELETE", ME, json={"confirmation": "delete"}, headers=h_elif)
    assert r.status_code == 204

    # Mert'in ortak listesi bozulmaz, Elif'in urunu Mert'e devredilir
    products = (await client.get(PRODUCTS, headers=h_mert)).json()
    assert sorted(p["name"] for p in products) == ["Elif'in ürünü", "Mert'in ürünü"]
    assert {p["added_by_name"] for p in products} == {"Mert"}

    async with db_factory() as s:
        assert await s.scalar(select(func.count(User.id))) == 1
        assert await s.scalar(select(func.count(Couple.id))) == 1


async def test_delete_after_leaving_old_couple_with_partner(client, db_factory):
    """Kullanici eski ciftinde urun birakip baska cifte gecmisse silme FK ihlali vermez."""
    h_elif, h_mert = await register_couple(client)
    await _create_product(client, h_mert, "Eski çiftteki ürün")

    # Mert, ucuncu bir kullanicinin ciftine gecer; eski cift Elif'le birlikte ayakta kalir
    r3 = await register(client, "deniz@example.com", "Deniz")
    h_deniz = auth_headers(r3)
    invite_code = (await client.get("/api/v1/couple", headers=h_deniz)).json()["invite_code"]
    assert (
        await client.post("/api/v1/couple/join", json={"invite_code": invite_code}, headers=h_mert)
    ).status_code == 200

    r = await client.request("DELETE", ME, json={"confirmation": "delete"}, headers=h_mert)
    assert r.status_code == 204

    # Eski ciftteki urun Elif'e devredildi
    products = (await client.get(PRODUCTS, headers=h_elif)).json()
    assert [p["added_by_name"] for p in products] == ["Elif"]

    async with db_factory() as s:
        assert await s.scalar(select(func.count(User.id))) == 2
        assert await s.scalar(select(func.count(Couple.id))) == 2
