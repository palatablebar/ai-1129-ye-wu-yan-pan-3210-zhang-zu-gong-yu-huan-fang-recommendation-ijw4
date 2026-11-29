from datetime import datetime

from .contracts import clock
from .intake import approved_parties, export, parties, search_tokens


def run(case, prior):
    first, swaps = parties(case)
    cutoff = clock(case["as_of"])
    eligible, expired = approved_parties(first, swaps, cutoff)
    decision_day = datetime.fromisoformat(case["as_of"]).date().isoformat()
    applicant = export(first)
    applicant["earliest_feasible"] = max(decision_day, applicant["earliest"])
    return {"as_of":cutoff.isoformat(), "local_date":decision_day, "main":applicant, "partners":eligible, "rejected":expired,
            "tokens":list(search_tokens(case["query"])),
            "summary":{"同意互换住户":len(eligible),"失效同意":len(expired),
                       "申请最少居室":first.min_rooms,"搬家重叠天数":first.parallel}}
