from decimal import Decimal
import pytest
from stay_swap.deposit_reconcile.settle import preview,prorate


def test_currency_proration_rounds_half_up_in_cents():
    assert prorate("100.01",2,30)==Decimal("6.67")


def test_credit_refund_and_supplement_are_mutually_exclusive():
    row=preview({"overlap_days":0},{"deposit":"500","rent":"2800"},{"deposit":"275"},"50",30)
    assert row.balanced() and Decimal(row.numbers()["refund"])==Decimal("175.00") and Decimal(row.numbers()["due"])==0


def test_contingency_hold_cannot_exceed_deposit():
    with pytest.raises(ValueError,match="保留押金"):
        preview({"overlap_days":0},{"deposit":"500"},{"deposit":"275"},"510",30)


def test_calc_collects_overlap_even_with_equal_initial_deposits():
    current={"deposit":"1000","rent":"3490"}
    check=preview({"overlap_days":3},current,current,"0",30)
    assert check.overlap_rent==Decimal("349.00") and check.transferable==1000 and check.balanced()


def test_december_january_overlap_uses_correct_denominators():
    from stay_swap.deposit_reconcile.settle import monthly_proration

    total,terms=monthly_proration("3100","2026-12-31",3)
    assert total==Decimal("300.00")
    assert terms==[
        {"period":"2026-12","days":1,"denominator":31,"yuan":"100.00"},
        {"period":"2027-01","days":2,"denominator":31,"yuan":"200.00"},
    ]


def test_leap_february_uses_separate_billed_line_with_cents():
    from stay_swap.deposit_reconcile.settle import monthly_proration

    total,terms=monthly_proration("2900","2028-02-29",2)
    assert total==Decimal("193.55")
    assert [item["denominator"] for item in terms]==[29,31]
    assert sum(Decimal(item["yuan"]) for item in terms)==total


def test_invalid_partner_deposit_keeps_independent_vacancy_quote():
    from stay_swap.pipeline import cases, execute

    case=cases()["normal"]
    case["held_deposits"]["C2-908"]="4500.01"
    evidence=execute(case,through="deposit_reconcile")["stages"]["deposit_reconcile"]
    assert any(row["id"]=="C3-502" for row in evidence["proposals"])
    assert next(row["reason"] for row in evidence["rejected"] if row["id"]=="C2-908")=="DEPOSIT_LEDGER_INVALID"
