from tests.conftest import auth_headers, register

BASE = "/api/v1/products"


async def _setup(client):
    r = await register(client, "elif@example.com", "Elif")
    return auth_headers(r)


async def _create(client, headers, **overrides):
    payload = {"name": "Çay Makinesi", "category": "Mutfak", "price": 1850, **overrides}
    return await client.post(BASE, json=payload, headers=headers)


async def test_create_product(client):
    h = await _setup(client)
    r = await _create(client, h, store="Arzum", note="Kampanya bekleniyor")
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Çay Makinesi"
    assert body["category"] == "Mutfak"
    assert body["price"] == 1850
    assert body["store"] == "Arzum"
    assert body["is_favorite"] is False
    assert body["is_done"] is False
    assert body["added_by_name"] == "Elif"


async def test_create_product_validation(client):
    h = await _setup(client)
    assert (await _create(client, h, name="")).status_code == 422
    assert (await _create(client, h, price=-5)).status_code == 422
    assert (await _create(client, h, category="Bahçe")).status_code == 422


async def test_list_ordered_newest_first(client):
    h = await _setup(client)
    for name in ["Birinci", "İkinci", "Üçüncü"]:
        await _create(client, h, name=name)
    r = await client.get(BASE, headers=h)
    assert r.status_code == 200
    assert [p["name"] for p in r.json()] == ["Üçüncü", "İkinci", "Birinci"]


async def test_list_filters(client):
    h = await _setup(client)
    await _create(client, h, name="Tencere", category="Mutfak")
    r = await _create(client, h, name="Buzdolabı", category="Beyaz Eşya")
    product_id = r.json()["id"]
    await client.patch(
        f"{BASE}/{product_id}", json={"is_favorite": True, "is_done": True}, headers=h
    )

    by_cat = (await client.get(BASE, params={"category": "Mutfak"}, headers=h)).json()
    assert [p["name"] for p in by_cat] == ["Tencere"]

    favs = (await client.get(BASE, params={"is_favorite": True}, headers=h)).json()
    assert [p["name"] for p in favs] == ["Buzdolabı"]

    todo = (await client.get(BASE, params={"is_done": False}, headers=h)).json()
    assert [p["name"] for p in todo] == ["Tencere"]

    paged = (await client.get(BASE, params={"limit": 1, "offset": 1}, headers=h)).json()
    assert [p["name"] for p in paged] == ["Tencere"]


async def test_get_detail(client):
    h = await _setup(client)
    product_id = (await _create(client, h)).json()["id"]
    r = await client.get(f"{BASE}/{product_id}", headers=h)
    assert r.status_code == 200
    assert r.json()["added_by_name"] == "Elif"


async def test_patch_toggles_and_fields(client):
    h = await _setup(client)
    product_id = (await _create(client, h)).json()["id"]

    r = await client.patch(f"{BASE}/{product_id}", json={"is_favorite": True}, headers=h)
    assert r.status_code == 200
    assert r.json()["is_favorite"] is True

    r = await client.patch(f"{BASE}/{product_id}", json={"is_done": True}, headers=h)
    assert r.json()["is_done"] is True

    r = await client.patch(
        f"{BASE}/{product_id}",
        json={"name": "Kahve Makinesi", "price": 2400, "category": "Elektronik"},
        headers=h,
    )
    body = r.json()
    assert body["name"] == "Kahve Makinesi"
    assert body["price"] == 2400
    assert body["category"] == "Elektronik"
    assert body["is_favorite"] is True  # önceki toggle korunur


async def test_delete_product(client):
    h = await _setup(client)
    product_id = (await _create(client, h)).json()["id"]

    r = await client.delete(f"{BASE}/{product_id}", headers=h)
    assert r.status_code == 204

    r = await client.get(f"{BASE}/{product_id}", headers=h)
    assert r.status_code == 404


async def test_unknown_product_404(client):
    h = await _setup(client)
    r = await client.get(f"{BASE}/00000000-0000-0000-0000-000000000000", headers=h)
    assert r.status_code == 404
    assert r.json()["detail"] == "Ürün bulunamadı"


async def test_categories_endpoint(client):
    r = await client.get("/api/v1/categories")
    assert r.status_code == 200
    assert r.json() == ["Mutfak", "Beyaz Eşya", "Yatak Odası", "Banyo", "Salon", "Elektronik"]
