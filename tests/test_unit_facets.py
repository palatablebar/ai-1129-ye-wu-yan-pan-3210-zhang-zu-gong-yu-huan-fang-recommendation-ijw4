from stay_swap.unit_facets.contracts import Space
from stay_swap.unit_facets.recall import fit,match,enumerate_spaces


ROOM={"id":"B1","title":"晴山低楼层","zone":"晴山","bedrooms":2,"capacity":3,"features":["电梯"]}
PERSON={"id":"X26","unit":"A1","people":3,"rooms":2,"wheelchair":True,"budget":"5200","areas":["晴山"]}
LEASE={"tenant":None,"reserved":False,"rent":"5000"}


def test_hard_gates_collect_all_conflicts():
    alternate=Space.parse({**ROOM,"bedrooms":1,"capacity":2})
    invalid=fit(alternate,PERSON,{**LEASE,"reserved":True,"rent":"5221"})
    assert set(invalid)=={"UNIT_RESERVED","SIZE_LIMIT","ACCESSIBILITY_REQUIRED","RENT_LIMIT"}


def test_occupied_unit_cannot_be_recalled_without_opt_in():
    records,reasons=enumerate_spaces({**PERSON,"wheelchair":False},[],[ROOM],{"B1":{**LEASE,"tenant":"Q3"}},[])
    assert not records and "OCCUPANT_NOT_OPTED_IN" in reasons[0]["reasons"]


def test_mutual_availability_checks_origin_for_second_party():
    volunteer={**PERSON,"id":"B26","unit":"B1","wheelchair":False,"people":2,"rooms":2}
    stock=[ROOM,{**ROOM,"id":"A1","bedrooms":1}]
    _,reasons=enumerate_spaces({**PERSON,"wheelchair":False},[volunteer],stock,
                                {"B1":{**LEASE,"tenant":"B26"},"A1":LEASE},[])
    assert "PARTNER_SIZE_LIMIT" in reasons[0]["reasons"]


def test_zone_match_is_soft_and_title_words_are_explained():
    claim=match(Space.parse(ROOM),PERSON,["晴山","电梯","向南"])
    assert claim["matched_terms"]==["晴山","电梯"] and claim["affinity"]>2/3


def test_a_bright_title_does_not_replace_mandatory_rail():
    requirements={**PERSON,"wheelchair":False,"required_features":["卫生间扶手"]}
    records,reasons=enumerate_spaces(requirements,[],[ROOM],{"B1":LEASE},["晴山"])
    assert not records
    assert reasons[0]["reasons"]==["REQUIRED_FEATURE_MISSING"]
    assert reasons[0]["missing_required_features"]==["卫生间扶手"]


def test_swap_fails_closed_when_reverse_inventory_needs_review():
    volunteer={**PERSON,"id":"B26","unit":"B1","wheelchair":False}
    records,reasons=enumerate_spaces({**PERSON,"wheelchair":False},[volunteer],[ROOM],
                                     {"B1":{**LEASE,"tenant":"B26"}},[])
    assert not records
    assert reasons[0]["reasons"]==["PARTNER_ORIGIN_UNVERIFIED"]


def test_match_lists_property_fields_that_supply_evidence():
    signal=match(Space.parse(ROOM),PERSON,["晴山","电梯","车棚"])
    assert signal["match_fields"]=={"晴山":["title","zone"],"电梯":["features"]}
    assert signal["preferred_zone"] is True
