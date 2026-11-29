def test_search_finds_equipment_by_partial_name(facade, seeded):
    names = [e["name"] for e in facade.equipment.search("osc")]
    assert names == ["Oscilloscope"]


def test_search_is_case_insensitive(facade, seeded):
    assert len(facade.equipment.search("ARDUINO")) == 1


def test_search_with_no_match_returns_empty_list(facade, seeded):
    assert facade.equipment.search("laser") == []