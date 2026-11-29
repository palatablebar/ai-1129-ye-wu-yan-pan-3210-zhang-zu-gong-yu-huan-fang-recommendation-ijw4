from datetime import datetime

from .contracts import clock
from .intake import approved_parties, export, parties, quote_rows, quoted_partner_ids, search_tokens, serialize_quote


def run(case, prior):
    first, swaps = parties(case)
    quotes = quote_rows(case)
    cutoff = clock(case["as_of"])
    eligible, expired = approved_parties(first, swaps, cutoff)
    decision_day = datetime.fromisoformat(case["as_of"]).date().isoformat()
    applicant = export(first)
    applicant["earliest_feasible"] = max(decision_day, applicant["earliest"])
    return {"as_of":cutoff.isoformat(), "local_date":decision_day, "main":applicant, "partners":eligible, "rejected":expired,
            "quotes":[serialize_quote(quote) for quote in quotes],
            "quoted_partners":sorted(quoted_partner_ids(quotes)),
            "tokens":list(search_tokens(case["query"])),
            "summary":{"同意互换住户":len(eligible),"失效同意":len(expired),
                       "申请最少居室":first.min_rooms,"搬家重叠天数":first.parallel,"原报价":len(quotes)}}
