from scripts.seed_data import SEED_PRODUCTS
from tests.conftest import register_couple

BASE = "/api/v1"


async def _seed_via_api(client):
    """Frontend'deki 16 örnek ürünü API üzerinden oluşturur (p1=Elif, p2=Mert)."""
    h_elif, h_mert = await register_couple(client)
    headers_by = {"p1": h_elif, "p2": h_mert}
    for item in SEED_PRODUCTS:
        h = headers_by[item["by"]]
        r = await client.post(
            f"{BASE}/products",
            json={
                "name": item["name"],
                "category": item["category"],
                "price": item["price"],
                "store": item["store"],
                "note": item["note"],
            },
            headers=h,
        )
        assert r.status_code == 201
        flags = {}
        if item["is_favorite"]:
            flags["is_favorite"] = True
        if item["is_done"]:
            flags["is_done"] = True
        if flags:
            patched = await client.patch(
                f"{BASE}/products/{r.json()['id']}", json=flags, headers=h
            )
            assert patched.status_code == 200
    return h_elif, h_mert


async def test_stats_empty_couple(client):
    h_elif, _ = await register_couple(client)
    s = (await client.get(f"{BASE}/stats/summary", headers=h_elif)).json()
    assert s["total_count"] == 0
    assert s["progress_pct"] == 0
    assert s["budget_used_pct"] == 0
    assert s["spent"] == 0
    assert s["over_budget"] is False
    assert s["by_category"] == []
    assert [p["spent"] for p in s["spent_by_partner"]] == [0, 0]


async def test_stats_summary_matches_frontend_rules(client):
    h_elif, _ = await _seed_via_api(client)
    s = (await client.get(f"{BASE}/stats/summary", headers=h_elif)).json()

    # Sayımlar
    assert s["total_count"] == 16
    assert s["done_count"] == 6
    assert s["remaining_count"] == 10
    assert s["favorite_count"] == 7
    assert s["progress_pct"] == 38  # round(6/16*100) = round(37.5)

    # Bütçe hesapları (app_state.dart kurallarıyla birebir)
    assert s["budget"] == 250000
    assert s["spent"] == 38400  # done ürünlerin toplamı
    assert s["planned"] == 170700  # done olmayanların toplamı
    assert s["projected"] == 209100
    assert s["over_budget"] is False
    assert s["budget_used_pct"] == 15  # 38400/250000 = %15.36

    # Partner bazında harcama (done ürünler, ekleyene göre)
    by_partner = {p["name"]: p["spent"] for p in s["spent_by_partner"]}
    assert by_partner == {"Elif": 29350, "Mert": 9050}

    # Kategori dağılımı — spec'teki Mutfak örneğiyle birebir
    by_cat = {c["category"]: c for c in s["by_category"]}
    assert by_cat["Mutfak"] == {
        "category": "Mutfak",
        "total_count": 4,
        "done_count": 2,
        "spent": 4150,
        "planned": 11000,
    }
    assert list(by_cat) == ["Mutfak", "Beyaz Eşya", "Yatak Odası", "Banyo", "Salon", "Elektronik"]


async def test_stats_over_budget(client):
    h_elif, _ = await _seed_via_api(client)
    r = await client.patch(f"{BASE}/couple", json={"budget": 100000}, headers=h_elif)
    assert r.status_code == 200

    s = (await client.get(f"{BASE}/stats/summary", headers=h_elif)).json()
    assert s["over_budget"] is True  # projected 209100 > 100000
    assert s["budget_used_pct"] == 38  # 38400/100000 = %38.4

    # spent bütçeyi aşarsa yüzde 100'de kalır (clamp)
    r = await client.patch(f"{BASE}/couple", json={"budget": 10000}, headers=h_elif)
    s = (await client.get(f"{BASE}/stats/summary", headers=h_elif)).json()
    assert s["budget_used_pct"] == 100
