from datetime import date,timedelta
from .contracts import Calendar, HandoverDesk, blocked, validate_closures


def calendar(ticket,origin,target,row,interruptions,desk=None):
    latest=date.fromisoformat(ticket["latest"])
    locked_until=date.fromisoformat(origin["contract_end"])
    earliest=max(date.fromisoformat(ticket.get("earliest_feasible",ticket["earliest"])),date.fromisoformat(target["move_ready"]))
    overlap=ticket["overlap"]
    partner=row["partner"]
    if partner:
        if overlap or partner["overlap"]:
            return [],"SWAP_NEEDS_OVERLAP"
        latest=min(latest,date.fromisoformat(partner["latest"]),date.fromisoformat(target["contract_end"]))
        earliest=max(earliest,date.fromisoformat(partner["earliest"]),date.fromisoformat(origin["move_ready"]))
    days_out=timedelta(days=overlap)
    limit=min(latest,locked_until-days_out)
    candidates=[]
    shared=list(interruptions.get(row["id"],[]))+list(interruptions.get(origin["unit"],[]))
    validate_closures(shared)
    desk=desk if desk is not None else HandoverDesk.load({})
    office_conflicts=0
    while earliest<=limit:
        surrender=earliest+days_out
        if not blocked(earliest,overlap,shared):
            if desk.open_on(earliest) and desk.open_on(surrender):
                candidates.append(Calendar(earliest,surrender,"mutual" if partner else "vacancy",origin["unit"],row["id"]))
            else:
                office_conflicts+=1
        earliest+=timedelta(days=1)
    return candidates,None if candidates else ("KEY_DESK_UNAVAILABLE" if office_conflicts else "NO_MOVE_WINDOW")


def timetable(main, inventory, candidates, closures, handover_policy=None):
    origin=inventory[main["unit"]]
    qualified,others=[],[]
    desk=HandoverDesk.load(handover_policy or {})
    for option in candidates:
        try:
            viable,fault=calendar(main,origin,inventory[option["id"]],option,closures,desk)
        except (TypeError, ValueError):
            others.append({"id":option["id"],"title":option["title"],"reason":"INVALID_MAINTENANCE_CALENDAR"})
            continue
        if viable:
            qualified.append({**option,"handover":viable[0].paperwork(),"alternates":[day.paperwork() for day in viable[1:4]],
                              "viable_days":[day.paperwork() for day in viable],"possible_days":len(viable)})
        else:
            others.append({"id":option["id"],"title":option["title"],"reason":fault})
    return qualified,others
