from .logistics import timetable


def run(case, prior):
    remit=prior["swap_ticket"]["main"]
    documented=prior["lease_events"]
    options=prior["unit_facets"]["eligible"]
    if documented["verified_current_lease"]:
        events,problems=timetable(remit,documented["contracts"],options,case.get("closure_dates",{}),case.get("handover_desk"))
    else:
        events,problems=[],[{"id":remit["unit"],"reason":"CURRENT_LEASE_UNVERIFIED"}]
    return {"plans":events,"rejected":problems,"summary":{"搬家布局":len(events),"被时段阻拦":len(problems),"可选搬家日合计":sum(p["possible_days"] for p in events)}}
