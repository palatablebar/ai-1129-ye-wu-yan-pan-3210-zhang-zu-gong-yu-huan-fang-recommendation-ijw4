import copy

from stay_swap.pipeline import cases, execute, replay
from stay_swap.relocation_rank import requote


def quote_case():
    return copy.deepcopy(cases()["quote"])


def reschedule_case(fee="5"):
    case = copy.deepcopy(cases()["reschedule"])
    case["prior_quotes"][0]["truck"]["reschedule_fee_limit"] = fee
    return case


def result_for(report, unit):
    return next(row for row in report["results"] if row["id"] == unit)


def quote_for(report, unit):
    return next(row for row in report["decision"]["quotes"] if row["unit"] == unit)


# 门岗更新使原日期失效：重算同一房源可搬的日期并继续参与排序
def test_closed_desk_moves_quote_to_next_open_day_and_stays_ranked():
    report = execute(quote_case())
    c2 = result_for(report, "C2-908")
    assert c2["handover"]["move_day"] == "2026-12-14"
    assert quote_for(report, "C2-908")["status"] == "ORIGINAL_DATE_INVALID"
    assert "2026-12-13" not in [day["move_day"] for day in c2["day_options"]]


def test_quote_on_unaffected_unit_keeps_its_original_day():
    case = quote_case()
    case["handover_desk"] = {"force_closed": ["2026-12-13"]}
    report = execute(case)
    c3 = result_for(report, "C3-502")
    assert c3["handover"]["move_day"] == "2026-12-09"
    held = quote_for(report, "C3-502")
    assert held["status"] == "ORIGINAL_DATE_HELD" and held["recommended_move_day"] == "2026-12-09"


# 每个可选日都按当天补差核对现金上限
def test_each_option_day_carries_its_own_cash_check():
    case = reschedule_case()
    report = execute(case)
    row = result_for(report, "B1")
    by_day = {day["move_day"]: day for day in row["day_options"]}
    assert by_day["2027-02-28"]["top_up"] == "532.14"
    assert by_day["2027-03-01"]["top_up"] == "519.35"
    assert all(day["affordable"] for day in row["day_options"])


def test_original_day_over_cap_reschedules_into_cap():
    case = reschedule_case(fee="50")
    case["top_up_limit"] = "525"
    report = execute(case)
    chosen = result_for(report, "B1")
    assert chosen["handover"]["move_day"] == "2027-03-01"
    assert chosen["financials"]["due"] == "519.35"
    assert quote_for(report, "B1")["status"] == "ORIGINAL_DAY_OVER_CASH_LIMIT"


def test_no_affordable_day_rejects_and_keeps_quote_reason():
    case = reschedule_case()
    case["top_up_limit"] = "100"
    case["tenant"]["cash_limit"] = "100"
    report = execute(case)
    assert report["results"] == []
    entry = next(row for row in report["decision"]["rejected"] if row["id"] == "B1")
    assert entry["reason"] == "TOP_UP_TOO_HIGH"
    assert entry["amount"] == "519.35"
    record = quote_for(report, "B1")
    assert record["status"] == "ORIGINAL_DAY_OVER_CASH_LIMIT" and record["withdrawn"] is False


# 原日期能兑现，改期只有净省补差为正才值得
def test_reschedule_only_when_saving_beats_truck_change_fee_cap():
    cheaper = execute(reschedule_case("5"))
    assert result_for(cheaper, "B1")["handover"]["move_day"] == "2027-03-01"
    record = quote_for(cheaper, "B1")
    assert record["status"] == "RESCHEDULED_FOR_LOWER_TOP_UP"
    assert record["saving"] == "12.79" and record["net_saving"] == "7.79"

    dearer = execute(reschedule_case("20"))
    assert result_for(dearer, "B1")["handover"]["move_day"] == "2027-02-28"
    assert quote_for(dearer, "B1")["status"] == "ORIGINAL_DATE_HELD"


def test_booking_without_a_reported_fee_cap_keeps_original_date():
    case = reschedule_case()
    case["prior_quotes"][0]["truck"] = {"booked": True}
    report = execute(case)
    assert result_for(report, "B1")["handover"]["move_day"] == "2027-02-28"
    assert quote_for(report, "B1")["status"] == "ORIGINAL_DATE_HELD"


# 互换同意过期就撤回原互换建议
def test_expired_swap_consent_withdraws_the_swap_quote():
    case = copy.deepcopy(cases()["normal"])
    case["swap_volunteers"][0]["consent_until"] = case["as_of"]
    case["prior_quotes"] = [{"unit": "C2-908", "move_day": "2026-12-13", "top_up": "450.00",
                             "partner": "L391", "quote_id": "Q-C2", "reschedule_fee_limit": "60"}]
    report = execute(case)
    assert "C2-908" not in [row["id"] for row in report["results"]]
    record = quote_for(report, "C2-908")
    assert record["status"] == "SWAP_CONSENT_WITHDRAWN"
    assert record["withdrawn"] is True and record["reason"] == "EXPIRED_SWAP_CONSENT"


def test_unavailable_quoted_unit_is_reported_not_silently_dropped():
    case = copy.deepcopy(cases()["normal"])
    case["prior_quotes"] = [{"unit": "C8-201", "move_day": "2026-12-16", "top_up": "0", "quote_id": "Q-C8"}]
    report = execute(case)
    record = quote_for(report, "C8-201")
    assert record["status"] == "QUOTE_UNIT_UNAVAILABLE" and record["reason"] == "OCCUPANT_NOT_OPTED_IN"


# 同一单据重跑保持一致，原报价也能查到
def test_replay_is_stable_and_quotes_remain_retrievable():
    first = replay("quote")
    second = replay("quote")
    assert first["run_id"] == second["run_id"]
    assert first["results"] == second["results"]
    assert first["decision"]["quotes"] == second["decision"]["quotes"]
    assert {row["quote_id"] for row in first["decision"]["quotes"]} == {"Q-C2-1213", "Q-C3-1209"}
    assert first["stages"]["swap_ticket"]["quotes"][0]["quote_id"] == "Q-C2-1213"


def test_generated_quote_id_is_deterministic_for_unnumbered_quote():
    quote = {"unit": "C2-908", "move_day": "2026-12-13"}
    assert requote.quote_key(quote) == requote.quote_key(dict(quote))
    assert requote.quote_key(quote).startswith("Q-")
