from .priorities import sorted_moves


def run(case,prior):
    ticket=prior["swap_ticket"]
    options=prior["deposit_reconcile"]["proposals"]
    ordered,unaffordable=sorted_moves(options,ticket["main"],case.get("top_up_limit"),case.get("limit",6))
    money=prior["deposit_reconcile"]
    rejected=(ticket["rejected"]+prior["lease_events"]["conflicts"]+prior["unit_facets"]["rejected"]+
              prior["move_chain"]["rejected"]+money["rejected"]+unaffordable)
    finance_count=sum(row["reason"] in {"TOP_UP_TOO_HIGH","PARTNER_TOP_UP_TOO_HIGH","PARTNER_DEPOSIT_NOT_VERIFIED"}
                      for row in unaffordable)
    return {"results":ordered,"rejected":rejected,"status":"MOVE_OPTIONS_READY" if ordered else "NO_PERMITTED_MOVE",
            "summary":{"可互换或可迁入方案":len(ordered),"资格或日期排除":len(rejected),"超过补差上限":finance_count}}
