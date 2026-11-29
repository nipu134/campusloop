"""HTTP-level tests using Flask's test client."""


def make_user(client, **kw):
    data = {"name": "Nipu", "email": "nipu@ruet.ac.bd", "role": "student", **kw}
    return client.post("/api/users", json=data)


def make_item(client, qty=2):
    return client.post("/api/equipment",
                       json={"name": "Oscilloscope", "category": "electronics", "quantity": qty})


def test_health_and_pages(client):
    assert client.get("/health").get_json() == {"status": "ok"}
    assert b"CampusLoop" in client.get("/").data
    assert b"swagger" in client.get("/docs").data.lower()
    assert b"openapi" in client.get("/openapi.yaml").data


def test_user_crud(client):
    r = make_user(client)
    assert r.status_code == 201
    uid = r.get_json()["id"]
    assert client.get(f"/api/users/{uid}").get_json()["email"] == "nipu@ruet.ac.bd"
    assert len(client.get("/api/users").get_json()) == 1


def test_error_codes(client):
    assert client.post("/api/users", data="not json").status_code == 400
    assert make_user(client, role="alien").status_code == 400
    assert client.get("/api/users/42").status_code == 404
    make_user(client)
    assert make_user(client).status_code == 409


def test_equipment_endpoints(client):
    assert make_item(client).status_code == 201
    assert client.post("/api/equipment", json={"name": "x", "category": "y", "quantity": 0}).status_code == 400
    assert client.get("/api/equipment?category=electronics").get_json()[0]["available_qty"] == 2
    assert client.get("/api/equipment/1").status_code == 200
    assert client.get("/api/equipment/9").status_code == 404


def test_full_lending_flow_with_fine(client, clock, transports):
    uid = make_user(client).get_json()["id"]
    eid = make_item(client).get_json()["id"]
    r = client.post("/api/loans", json={"user_id": uid, "equipment_id": eid, "days": 2})
    assert r.status_code == 201
    loan_id = r.get_json()["id"]
    assert len(client.get("/api/loans?status=active").get_json()) == 1

    clock.advance(5)  # 3 days late
    assert len(client.get("/api/loans?status=overdue").get_json()) == 1
    done = client.post(f"/api/loans/{loan_id}/return")
    assert done.status_code == 200 and done.get_json()["fine"] == 30
    assert client.post(f"/api/loans/{loan_id}/return").status_code == 409

    notes = client.get(f"/api/users/{uid}/notifications").get_json()
    assert len(notes) == 2 and notes[1]["channel"] == "email"
    transports["email"].assert_called_once()
    assert client.get("/api/loans?status=bogus").status_code == 400


def test_borrow_errors(client):
    uid = make_user(client).get_json()["id"]
    eid = make_item(client).get_json()["id"]
    assert client.post("/api/loans", json={"user_id": uid, "equipment_id": eid, "days": 99}).status_code == 409
    assert client.post("/api/loans", json={"user_id": 9, "equipment_id": eid, "days": 1}).status_code == 404
    assert client.post("/api/loans", json={"user_id": uid}).status_code == 400


def test_summary_endpoint(client):
    make_user(client)
    make_item(client)
    s = client.get("/api/reports/summary").get_json()
    assert s["users"] == 1 and s["equipment_types"] == 1 and s["total_fines"] == 0
