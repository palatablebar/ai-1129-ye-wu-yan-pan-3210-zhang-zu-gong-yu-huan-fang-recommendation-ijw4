from stay_swap.relocation_rank.priorities import rate,sorted_moves


TENANT={"budget":"5000","earliest":"2026-12-10"}
BASE={"id":"X","title":"东院","affinity":0.5,"monthly_rent":"4300","financials":{"due":"600"},"handover":{"move_day":"2026-12-10"},"possible_days":2}


# TRAP-53

def test_single_move_score_invariant_to_other_alternatives():
    more={**BASE,"id":"Y","monthly_rent":"200","financials":{"due":"5000"}}
    alone,_=sorted_moves([BASE],TENANT,None,5)
    group,_=sorted_moves([BASE,more],TENANT,None,5)
    assert next(row["score"] for row in group if row["id"]=="X")==alone[0]["score"]


def test_cash_ceiling_equal_boundary_keeps_offer():
    result,rejected=sorted_moves([BASE],TENANT,"600",5)
    assert len(result)==1 and rejected==[]


def test_expensive_deposit_rejected_with_explicit_amount():
    result,rejected=sorted_moves([BASE],TENANT,"599.99",5)
    assert not result and rejected==[{"id":"X","title":"东院","reason":"TOP_UP_TOO_HIGH","amount":"600"}]


def test_delayed_move_suppressed_relative_to_same_day():
    third={**BASE,"handover":{"move_day":"2026-12-20"}}
    assert rate(third,TENANT).score < rate(BASE,TENANT).score


def test_preapproved_partner_is_still_subject_to_their_own_cash_limit():
    proposed={**BASE,"partner":{"id":"P07","cash_limit":"99.99"},"partner_financials":{"due":"100"}}
    options,rejected=sorted_moves([proposed],TENANT,"900",5)
    assert not options
    assert rejected[0]["partner"]=="P07"
    assert rejected[0]["reason"]=="PARTNER_TOP_UP_TOO_HIGH"


def test_display_cutoff_does_not_lose_reconciled_offer():
    backup={**BASE,"id":"Y","affinity":0.2}
    options,rejected=sorted_moves([BASE,backup],TENANT,"900",1)
    assert [row["id"] for row in options]==["X"]
    assert rejected==[{"id":"Y","title":backup["title"],"reason":"RESULT_LIMIT_REACHED"}]


# TRAP-43

def test_scoring_parts_reconcile_and_cash_budget_uses_finite_floor():
    from math import isfinite
    import pytest

    measured=rate(BASE,{**TENANT,"budget":"0.00"})
    assert isfinite(measured.score)
    assert sum(measured.components.values())==pytest.approx(measured.score)
    assert measured.components["cash_due"]==-600
