from decimal import Decimal
from .settle import obligations


def run(case,prior):
    phases=prior["move_chain"]["plans"]
    current=prior["swap_ticket"]["main"]
    active=prior["lease_events"]["contracts"]
    excluded=[]
    prepared=obligations(phases,current,active,case.get("held_deposits",{}),case.get("proration_days",30),excluded)
    requiring=sum(Decimal(row["financials"]["due"])>0 for row in prepared)
    return {"proposals":prepared,"rejected":excluded,"summary":{"押金已对平":len(prepared),"需补足押金候选":requiring,"直接互换":sum(r["partner"] is not None for r in prepared)}}
