from .priorities import sorted_moves


def run(case,prior):
    ticket=prior["swap_ticket"]
    options=prior["deposit_reconcile"]["proposals"]
    quotes={row["unit"]:row for row in ticket.get("quotes",[])}
    expired={row["id"] for row in ticket.get("rejected",[]) if row.get("reason")=="EXPIRED_SWAP_CONSENT"}
    withdrawn={"reasons":prior["unit_facets"]["rejected"]+prior["move_chain"]["rejected"],"partners":expired,
               "expired":ticket.get("rejected",[])}
    quote_log=[]
    ordered,unaffordable=sorted_moves(options,ticket["main"],case.get("top_up_limit"),case.get("limit",6),
                                      quotes,withdrawn,ledger=quote_log)
    money=prior["deposit_reconcile"]
    rejected=(ticket["rejected"]+prior["lease_events"]["conflicts"]+prior["unit_facets"]["rejected"]+
              prior["move_chain"]["rejected"]+money["rejected"]+unaffordable)
    finance_count=sum(row.get("reason") in {"TOP_UP_TOO_HIGH","PARTNER_TOP_UP_TOO_HIGH","PARTNER_DEPOSIT_NOT_VERIFIED",
                                            "ORIGINAL_DAY_OVER_CASH_LIMIT","NO_AFFORDABLE_DAY"}
                      for row in unaffordable)
    requoted=sum(row["status"]=="RESCHEDULED_FOR_LOWER_TOP_UP" for row in quote_log)
    withdrawn_count=sum(bool(row.get("withdrawn")) for row in quote_log)
    return {"results":ordered,"rejected":rejected,"quotes":quote_log,
            "status":"MOVE_OPTIONS_READY" if ordered else "NO_PERMITTED_MOVE",
            "summary":{"可互换或可迁入方案":len(ordered),"资格或日期排除":len(rejected),"超过补差上限":finance_count,
                       "原报价":len(quote_log),"改约":requoted,"撤回":withdrawn_count}}
