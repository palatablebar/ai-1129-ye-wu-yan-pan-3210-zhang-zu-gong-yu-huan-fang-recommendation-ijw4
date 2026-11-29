from stay_swap.swap_ticket.contracts import Tenant,currency
from stay_swap.swap_ticket.intake import parties,search_tokens
from decimal import Decimal
import pytest


CARD={"id":"U26","current_unit":"X","people":2,"min_rooms":1,"earliest":"2026-12-01","latest":"2026-12-28","overlap_days":1,"rent_limit":"5200.50","areas":["晴山"]}


def test_lease_budget_cannot_elide_cents():
    assert Tenant.load(CARD).max_rent==Decimal("5200.50")
    with pytest.raises(ValueError):
        currency("1800.001")


def test_partner_cannot_register_twice():
    other={**CARD,"id":"U20","current_unit":"Y"}
    with pytest.raises(ValueError,match="重复"):
        parties({"tenant":CARD,"swap_volunteers":[other,other]})


def test_decision_uses_local_date_while_query_normalizes_room_number():
    assert search_tokens("Ｂ３ · 晴山 Ｂ３") == ("b3","晴山")


def test_reverse_move_period_is_rejected():
    with pytest.raises(ValueError,match="反转"):
        Tenant.load({**CARD,"earliest":"2026-12-31"})


def test_same_unit_alias_cannot_be_used_for_both_parties():
    other={**CARD,"id":"U90","current_unit":" Ｘ "}
    with pytest.raises(ValueError,match="现居房间"):
        parties({"tenant":CARD,"swap_volunteers":[other]})


def test_wheelchair_string_is_not_a_valid_boolean():
    with pytest.raises(ValueError,match="无障碍"):
        Tenant.load({**CARD,"wheelchair":"false"})


def test_consent_at_cutoff_has_expired_and_is_explained():
    from stay_swap.pipeline import cases, execute

    case=cases()["normal"]
    volunteer=case["swap_volunteers"][0]
    volunteer["consent_until"]=case["as_of"]
    evidence=execute(case,through="swap_ticket")["stages"]["swap_ticket"]
    assert evidence["partners"]==[]
    assert evidence["rejected"]==[{"id":volunteer["id"],"unit":volunteer["current_unit"],"reason":"EXPIRED_SWAP_CONSENT"}]


def test_intake_treats_same_named_facility_as_one_requirement():
    room=Tenant.load({**CARD,"required_features":["Ａ型扶手","A型扶手","门厅"]})
    assert set(room.needs)=={"A型扶手","门厅"}
