from datetime import date
from decimal import Decimal
from .contracts import Ranking
from .requote import (annotate, candidate_days, pick_cheapest, quote_record, rejection_detail,
                      rejection_map, select_default, select_for_quote, unmatched_record)


def rate(row, applicant, day=None):
    day = day or row["handover"]
    handover = day.get("handover") or day
    rent=Decimal(row["monthly_rent"])
    due=Decimal((day.get("financials") or row["financials"])["due"])
    budget=Decimal(applicant["budget"])
    preference=row["affinity"]
    delay=(date.fromisoformat(handover["move_day"])-date.fromisoformat(applicant["earliest"])).days
    amount_scale=max(Decimal("1"),budget)
    components={
        "affinity":1.6*preference,
        "rent_margin":float((budget-rent)/amount_scale),
        "cash_due":-float(due/amount_scale),
        "wait_days":-0.025*delay,
        "flexibility":min(row["possible_days"],7)*0.03,
    }
    return Ranking(row["id"],preference,budget,due,sum(components.values()),components)


def decide(row, quotes, cash, principal):
    """逐日核对现金上限，再按原报价决定交接日。"""
    days, cash_ceiling = annotate(row, cash, principal)
    quote = quotes.get(row["id"])
    if quote is not None:
        chosen, status, detail = select_for_quote(quote, days)
        record = quote_record(quote, status, chosen, detail=detail, reason=detail.get('detail_reason'))
        if chosen is None:
            reason = detail.get('detail_reason') or status
            return None, reason, rejection_detail(row, _cheapest_with_ledger(days), cash_ceiling), record, days
        return chosen, None, {}, record, days
    chosen, reason, detail = select_default(row, days, cash_ceiling)
    return chosen, reason, detail, None, days


def _cheapest_with_ledger(days):
    candidates = [day for day in days if day.get('financials')]
    if not candidates:
        return {}
    return pick_cheapest(candidates)


def sorted_moves(proposals, principal, cash, limit, quotes=None, withdrawn=None, ledger=None):
    if type(limit) is not int or not 1<=limit<=12:
        raise ValueError("建议清单最多 12 套")
    quotes = quotes or {}
    withdrawn = withdrawn or {}
    results, excluded, quote_log = [], [], []
    for row in proposals:
        chosen, reason, detail, record, days = decide(row, quotes, cash, principal)
        if record is not None:
            quote_log.append(record)
        if chosen is None:
            rejection = {"id":row["id"],"title":row["title"],"reason":reason or 'TOP_UP_TOO_HIGH'}
            rejection.update(detail)
            excluded.append(rejection)
            continue
        measured = rate(row, principal, chosen)
        components = {field: round(value, 8) for field, value in measured.components.items()}
        options = candidate_days(days)
        result = {**row, "handover": chosen["handover"], "financials": chosen["financials"],
                  "partner_financials": chosen.get("partner_financials"),
                  "overlap_billing": chosen.get("overlap_billing", []),
                  "day_options": options, "score": round(measured.score, 8), "score_breakdown": components}
        reasons = [f"可选 {row['possible_days']} 个搬家日", f"入住需补差 {measured.transfer} 元"]
        if record is not None:
            result["quote"] = record
            if record["status"] == "RESCHEDULED_FOR_LOWER_TOP_UP":
                reasons.append(f"原报价 {record['original_move_day']} 改至 {record['recommended_move_day']}，"
                               f"省 {record.get('net_saving')} 元（已扣改期费上限 {record.get('fee_limit')}）")
            elif record["status"] == "ORIGINAL_DATE_HELD":
                reasons.append(f"按原报价 {record['recommended_move_day']} 兑现")
            else:
                reasons.append(f"原日期不能兑现，改到 {record['recommended_move_day']}")
        result["reasons"] = reasons
        results.append(result)
    proposal_units = {row["id"] for row in proposals}
    rejected_by_id = rejection_map(withdrawn)
    expired_units = {row.get("unit") for row in (withdrawn.get("expired") or [])}
    for unit, quote in quotes.items():
        if unit in proposal_units:
            continue
        record = unmatched_record(quote, proposal_units, rejected_by_id, set(withdrawn.get("partners", [])), expired_units)
        if record is not None:
            quote_log.append(record)
    results.sort(key=lambda item:(-item["score"],item["handover"]["move_day"],item["id"]))
    excluded.extend({"id":record["id"],"title":record["title"],"reason":"RESULT_LIMIT_REACHED"}
                    for record in results[limit:])
    if ledger is not None:
        ledger.extend(quote_log)
    return results[:limit], excluded
