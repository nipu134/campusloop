def test_search_finds_equipment_by_partial_name(facade, seeded):
    names = [e["name"] for e in facade.equipment.search("osc")]
    assert names == ["Oscilloscope"]


def test_search_is_case_insensitive(facade, seeded):
    assert len(facade.equipment.search("ARDUINO")) == 1


def test_search_with_no_match_returns_empty_list(facade, seeded):
    assert facade.equipment.search("laser") == []
    
def test_api_search_with_q_parameter(client):
    client.post("/api/equipment", json={"name": "Oscilloscope", "category": "electronics", "quantity": 1})
    client.post("/api/equipment", json={"name": "Arduino Uno", "category": "embedded", "quantity": 1})
    r = client.get("/api/equipment?q=osc")
    assert r.status_code == 200
    assert [e["name"] for e in r.get_json()] == ["Oscilloscope"]