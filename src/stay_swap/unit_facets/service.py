from .recall import enumerate_spaces


def run(case, prior):
    ticket=prior["swap_ticket"]
    valid=prior["lease_events"]
    yes,no=enumerate_spaces(ticket["main"],ticket["partners"],case["units"],valid["contracts"],ticket["tokens"])
    return {"eligible":yes,"rejected":no,"summary":{"资格合适的房源":len(yes),"资格不符":len(no),"互换候选":sum(bool(r["partner"]) for r in yes)}}
