"""Purchase history report: every purchase per customer, paged, filtered and exported as CSV."""
from fastapi import status


def _auth(client):
    client.post(
        "/api/v1/auth/register",
        json={"name": "History Tester", "email": "history@example.com", "password": "testpassword123"},
    )
    token = client.post(
        "/api/v1/auth/login",
        data={"username": "history@example.com", "password": "testpassword123"},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _customer(client, h, name, phone):
    return client.post("/api/v1/contacts/", json={"full_name": name, "phone": phone}, headers=h).json()


def _sale(client, h, contact_id, item, grams, sale_date, amount=None):
    body = {"contact_id": contact_id, "jewellery_item": item, "gold_grams": grams, "sale_date": sale_date}
    if amount is not None:
        body["amount"] = amount
    r = client.post("/api/v1/sales/", json=body, headers=h)
    assert r.status_code == status.HTTP_200_OK, r.text


def test_history_lists_every_purchase_per_customer_newest_first(client):
    h = _auth(client)
    asha = _customer(client, h, "Asha History", "9700000001")
    ravi = _customer(client, h, "Ravi History", "9700000002")
    _sale(client, h, asha["id"], "Bangles", 10.0, "2026-03-01T10:00:00+00:00", 90000)
    _sale(client, h, asha["id"], "Necklace", 25.0, "2026-06-15T10:00:00+00:00")
    _sale(client, h, ravi["id"], "Ring", 3.5, "2026-04-01T10:00:00+00:00")

    res = client.get("/api/v1/sales/history", params={"q": "History", "page_size": 100}, headers=h).json()
    rows = [r for r in res["items"] if r["customer_name"] in ("Asha History", "Ravi History")]
    assert [r["jewellery_item"] for r in rows if r["customer_name"] == "Asha History"] == ["Necklace", "Bangles"]
    assert res["total"] == 3
    assert rows[0]["phone"] and rows[0]["gold_grams"] is not None


def test_history_filters_by_item_and_date_range(client):
    h = _auth(client)
    c = _customer(client, h, "Filter History", "9700000003")
    _sale(client, h, c["id"], "Temple Haram", 40.0, "2025-01-10T10:00:00+00:00")
    _sale(client, h, c["id"], "Daily Chain", 5.0, "2026-02-10T10:00:00+00:00")

    by_item = client.get("/api/v1/sales/history", params={"item": "haram", "q": "Filter History"}, headers=h).json()
    assert by_item["total"] == 1 and by_item["items"][0]["jewellery_item"] == "Temple Haram"

    in_2026 = client.get("/api/v1/sales/history", params={"q": "Filter History", "date_from": "2026-01-01T00:00:00+00:00"}, headers=h).json()
    assert in_2026["total"] == 1 and in_2026["items"][0]["jewellery_item"] == "Daily Chain"


def test_history_paging(client):
    h = _auth(client)
    c = _customer(client, h, "Paging History", "9700000004")
    for i in range(5):
        _sale(client, h, c["id"], f"Item {i}", 1.0 + i, f"2026-05-0{i + 1}T10:00:00+00:00")
    p1 = client.get("/api/v1/sales/history", params={"q": "Paging History", "page_size": 2, "page": 1}, headers=h).json()
    p3 = client.get("/api/v1/sales/history", params={"q": "Paging History", "page_size": 2, "page": 3}, headers=h).json()
    assert p1["total"] == 5 and len(p1["items"]) == 2
    assert len(p3["items"]) == 1


def test_csv_export_matches_filters(client):
    h = _auth(client)
    c = _customer(client, h, "Export History", "9700000005")
    _sale(client, h, c["id"], "Kasu Malai, 32g", 32.0, "2026-07-01T10:00:00+00:00", 250000)
    res = client.get("/api/v1/sales/history/export", params={"q": "Export History"}, headers=h)
    assert res.status_code == status.HTTP_200_OK
    assert res.headers["content-type"].startswith("text/csv")
    lines = res.text.strip().splitlines()
    assert lines[0].startswith("Customer,Phone,Email,Area,Campaign,Jewellery item,Gold (g),Amount,Sale date")
    assert len(lines) == 2
    assert '"Kasu Malai, 32g"' in lines[1]  # commas inside values are quoted
    assert "32.00" in lines[1] and "250000.00" in lines[1]


def test_history_requires_login(client):
    assert client.get("/api/v1/sales/history").status_code in (401, 403)
    assert client.get("/api/v1/sales/history/export").status_code in (401, 403)
