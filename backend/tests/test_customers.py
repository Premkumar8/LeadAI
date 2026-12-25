"""Tests for the customer list, search, import merge, function dates and active flag."""
from datetime import date

from fastapi import status


def _auth(client):
    client.post(
        "/api/v1/auth/register",
        json={"name": "Customer Tester", "email": "customers@example.com", "password": "testpassword123"},
    )
    token = client.post(
        "/api/v1/auth/login",
        data={"username": "customers@example.com", "password": "testpassword123"},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _rows(n, start=0):
    return [
        {"full_name": f"Test Customer {i:04d}", "phone": f"98{i:08d}", "area": "Bari", "lead_source": "Direct Call"}
        for i in range(start, start + n)
    ]


def test_bulk_import_creates_and_merges_by_phone(client):
    h = _auth(client)
    first = client.post("/api/v1/contacts/bulk", json={"contacts": _rows(5)}, headers=h)
    assert first.status_code == status.HTTP_200_OK
    assert len(first.json()["created"]) == 5
    assert first.json()["merged"] == 0

    # Same phone, but with an email and an area that the stored row doesn't have yet
    again = client.post("/api/v1/contacts/bulk", json={"contacts": [
        {"full_name": "Someone Else", "phone": "+91 98 00000002", "email": "merged@example.com", "area": "Modugno"},
    ]}, headers=h)
    body = again.json()
    assert body["merged"] == 1
    assert body["created"] == []

    found = client.get("/api/v1/contacts/lookup", params={"q": "00000002"}, headers=h).json()
    assert len(found) == 1
    assert found[0]["email"] == "merged@example.com"
    assert found[0]["area"] == "Bari"  # existing value kept, only blanks are filled


def test_import_reports_duplicates_inside_the_file(client):
    h = _auth(client)
    res = client.post("/api/v1/contacts/bulk", json={"contacts": [
        {"full_name": "Dup A", "phone": "9000000111"},
        {"full_name": "Dup B", "phone": "9000000111"},
        {"full_name": ""},
    ]}, headers=h).json()
    reasons = [s["reason"] for s in res["skipped"]]
    assert any("Duplicate of row" in r for r in reasons)
    assert "Missing name" in reasons


def test_search_pages_and_filters(client):
    h = _auth(client)
    client.post("/api/v1/contacts/bulk", json={"contacts": _rows(25, start=500)}, headers=h)

    page1 = client.get("/api/v1/contacts/search", params={"q": "Test Customer 05", "page_size": 10, "page": 1}, headers=h).json()
    assert page1["total"] >= 10
    assert len(page1["items"]) == 10
    page2 = client.get("/api/v1/contacts/search", params={"q": "Test Customer 05", "page_size": 10, "page": 2}, headers=h).json()
    assert {i["id"] for i in page1["items"]}.isdisjoint({i["id"] for i in page2["items"]})

    # Name-or-phone mode ignores the area and source text
    by_phone = client.get("/api/v1/contacts/search", params={"q": "00000503", "fields": "namephone"}, headers=h).json()
    assert by_phone["total"] == 1

    # Status groups
    not_contacted = client.get("/api/v1/contacts/search", params={"status_group": "NOT_CONTACTED", "page_size": 100}, headers=h).json()
    contacted = client.get("/api/v1/contacts/search", params={"status_group": "CONTACTED", "page_size": 100}, headers=h).json()
    assert not_contacted["total"] >= 25
    assert contacted["total"] == 0


def test_locate_row_position_and_last_contacted(client):
    h = _auth(client)
    client.post("/api/v1/contacts/bulk", json={"contacts": _rows(30, start=800)}, headers=h)
    target = client.get("/api/v1/contacts/search", params={"q": "Test Customer 0815", "page_size": 5}, headers=h).json()["items"][0]

    # Locate uses the same filters as the list, so the position indexes into that filtered, sorted list
    params = {"q": "Test Customer 08", "sort": "NAME_ASC", "page_size": 100}
    located = client.get("/api/v1/contacts/search", params={**params, "find_id": target["id"]}, headers=h).json()
    assert isinstance(located["position"], int)
    ordered = client.get("/api/v1/contacts/search", params=params, headers=h).json()["items"]
    assert ordered[located["position"]]["id"] == target["id"]

    # A status change stamps the last contacted time and moves the row to Contacted
    client.put(f"/api/v1/contacts/{target['id']}", json={"status": "Contacted", "feedback": "Call back Monday"}, headers=h)
    after = client.get(f"/api/v1/contacts/{target['id']}", headers=h).json()
    assert after["last_contacted_at"] is not None
    assert after["feedback"] == "Call back Monday"


def test_function_dates_and_monthly_list(client):
    h = _auth(client)
    contact = client.post("/api/v1/contacts/", json={"full_name": "Event Customer", "phone": "9123456780"}, headers=h).json()
    for d, name in [("2027-02-14", "Wedding"), ("2027-02-28", "Ceremony"), ("2027-05-01", "Other")]:
        r = client.post("/api/v1/events/", json={"contact_id": contact["id"], "event_name": name, "event_date": d}, headers=h)
        assert r.status_code == status.HTTP_200_OK

    feb = client.get("/api/v1/events/by-month", params={"year": 2027, "month": 2}, headers=h).json()
    names = [e["event_name"] for e in feb if e["customer_name"] == "Event Customer"]
    assert names == ["Wedding", "Ceremony"]

    # December rolls over into the next year correctly
    dec = client.get("/api/v1/events/by-month", params={"year": 2027, "month": 12}, headers=h).json()
    assert all(e["event_date"].startswith("2027-12") for e in dec)

    listed = client.get("/api/v1/events/", params={"contact_id": contact["id"]}, headers=h).json()
    assert [e["event_date"] for e in listed] == ["2027-02-14", "2027-02-28", "2027-05-01"]

    first = listed[0]["id"]
    assert client.delete(f"/api/v1/events/{first}", headers=h).status_code == status.HTTP_200_OK
    assert len(client.get("/api/v1/events/", params={"contact_id": contact["id"]}, headers=h).json()) == 2


def test_active_flag_and_summary(client):
    h = _auth(client)
    c = client.post("/api/v1/contacts/", json={"full_name": "Active Check", "phone": "9555000111"}, headers=h).json()
    assert c["is_active"] is True
    off = client.put(f"/api/v1/contacts/{c['id']}", json={"is_active": False}, headers=h).json()
    assert off["is_active"] is False

    inactive = client.get("/api/v1/contacts/search", params={"active": "INACTIVE", "page_size": 100}, headers=h).json()
    assert any(i["id"] == c["id"] for i in inactive["items"])

    summary = client.get("/api/v1/contacts/summary", headers=h).json()
    assert summary["total"] >= 1
    assert "sources" in summary and "areas" in summary


def test_check_endpoint_for_import_preview(client):
    h = _auth(client)
    client.post("/api/v1/contacts/bulk", json={"contacts": [{"full_name": "Check Person", "phone": "9444000222"}]}, headers=h)
    res = client.post("/api/v1/contacts/check", json={"phones": ["9444000222", "9000009999"], "names": ["check person", "nobody"]}, headers=h).json()
    assert "9444000222" in res["phones"]
    assert "9000009999" not in res["phones"]
    assert "check person" in res["names"]


def test_customer_endpoints_require_login(client):
    assert client.get("/api/v1/contacts/search").status_code in (401, 403)
    assert client.get("/api/v1/contacts/summary").status_code in (401, 403)
    assert client.post("/api/v1/contacts/check", json={"phones": [], "names": []}).status_code in (401, 403)
