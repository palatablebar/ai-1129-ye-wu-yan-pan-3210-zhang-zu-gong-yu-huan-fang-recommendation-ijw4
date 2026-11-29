from datetime import date
from decimal import Decimal
from .contracts import Ranking,financing


def rate(row, applicant):
    rent=Decimal(row["monthly_rent"])
    due=Decimal(row["financials"]["due"])
    budget=Decimal(applicant["budget"])
    preference=row["affinity"]
    delay=(date.fromisoformat(row["handover"]["move_day"])-date.fromisoformat(applicant["earliest"])).days
    amount_scale=max(Decimal("1"),budget)
    components={
        "affinity":1.6*preference,
        "rent_margin":float((budget-rent)/amount_scale),
        "cash_due":-float(due/amount_scale),
        "wait_days":-0.025*delay,
        "flexibility":min(row["possible_days"],7)*0.03,
    }
    return Ranking(row["id"],preference,budget,due,sum(components.values()),components)


def partner_obligation(row):
    occupant = row.get("partner")
    if not occupant:
        return None
    ceiling = financing(occupant.get("cash_limit"))
    if ceiling is None:
        return None
    ledger = row.get("partner_financials")
    if not ledger:
        return {"id":row["id"],"title":row["title"],"reason":"PARTNER_DEPOSIT_NOT_VERIFIED"}
    amount = Decimal(ledger["due"])
    if amount > ceiling:
        return {"id":row["id"],"title":row["title"],"reason":"PARTNER_TOP_UP_TOO_HIGH",
                "partner":occupant["id"],"amount":str(amount),"limit":str(ceiling)}
    return None


def sorted_moves(proposals, principal, cash, limit):
    if type(limit) is not int or not 1<=limit<=12:
        raise ValueError("建议清单最多 12 套")
    ceilings=[value for value in (financing(cash),financing(principal.get("cash_limit"))) if value is not None]
    maximum=min(ceilings) if ceilings else None
    results, excluded=[],[]
    for row in proposals:
        measured=rate(row,principal)
        if maximum is not None and measured.transfer>maximum:
            excluded.append({"id":measured.key,"title":row["title"],"reason":"TOP_UP_TOO_HIGH","amount":str(measured.transfer)})
            continue
        partner_rejection=partner_obligation(row)
        if partner_rejection:
            excluded.append(partner_rejection)
            continue
        components={field:round(value,8) for field,value in measured.components.items()}
        result={**row,"score":round(measured.score,8),"score_breakdown":components,
                "reasons":[f"可选 {row['possible_days']} 个搬家日",f"入住需补差 {measured.transfer} 元"]}
        results.append(result)
    results.sort(key=lambda item:(-item["score"],item["handover"]["move_day"],item["id"]))
    excluded.extend({"id":record["id"],"title":record["title"],"reason":"RESULT_LIMIT_REACHED"}
                    for record in results[limit:])
    return results[:limit], excluded
