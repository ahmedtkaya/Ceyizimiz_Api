from tests.conftest import auth_headers, register

BASE = "/api/v1/products"


async def test_other_couple_cannot_access_product(client):
    r1 = await register(client, "elif@example.com", "Elif")
    h1 = auth_headers(r1)
    r2 = await register(client, "yabanci@example.com", "Yabancı")
    h2 = auth_headers(r2)

    created = await client.post(
        BASE, json={"name": "Tencere", "category": "Mutfak", "price": 1000}, headers=h1
    )
    product_id = created.json()["id"]

    # Liste izolasyonu
    assert (await client.get(BASE, headers=h2)).json() == []

    # Detay / güncelleme / silme -> 404
    assert (await client.get(f"{BASE}/{product_id}", headers=h2)).status_code == 404
    assert (
        await client.patch(f"{BASE}/{product_id}", json={"is_done": True}, headers=h2)
    ).status_code == 404
    assert (await client.delete(f"{BASE}/{product_id}", headers=h2)).status_code == 404

    # Sahibi hâlâ erişebiliyor ve ürün değişmemiş
    own = await client.get(f"{BASE}/{product_id}", headers=h1)
    assert own.status_code == 200
    assert own.json()["is_done"] is False
