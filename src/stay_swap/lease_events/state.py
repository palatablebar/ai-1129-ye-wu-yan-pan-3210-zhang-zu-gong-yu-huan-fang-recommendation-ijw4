from collections import defaultdict,Counter
from decimal import InvalidOperation
from dataclasses import asdict, replace
from .contracts import Lease


def as_known(rows, freeze):
    waiting=defaultdict(lambda:defaultdict(set))
    suppressed=Counter()
    for candidate in rows:
        try:
            state=Lease.load(candidate)
        except (KeyError,TypeError,ValueError,InvalidOperation):
            suppressed["MALFORMED_LEASE"]+=1
            continue
        if state.logged>freeze:
            suppressed["FUTURE_LEDGER"]+=1
        else:
            waiting[state.unit][state.rev].add(state)
    snapshot={}
    for unit, timeline in sorted(waiting.items()):
        relevant=timeline[max(timeline)]
        if len(relevant)!=1:
            suppressed["SAME_REVISION_CONFLICT"]+=1
        else:
            winner=next(iter(relevant))
            snapshot[unit]=replace(winner,reserved=winner.is_reserved(freeze))
    return snapshot,dict(suppressed)


def identity_collisions(leases):
    leased_by_tenant=defaultdict(list)
    for unit, lease in leases.items():
        if lease.tenant is not None:
            leased_by_tenant[lease.tenant].append(unit)
    return [{"tenant":tenant,"units":sorted(units),"reason":"OCCUPANCY_CONFLICT"}
            for tenant,units in sorted(leased_by_tenant.items()) if len(units)>1]


def unpack(leases):
    exported={}
    for key,contract in leases.items():
        row=asdict(contract)
        for field in ("logged","move_ready","contract_end","reservation_until"):
            row[field]=row[field].isoformat() if row[field] else None
        for field in ("rent","deposit"):
            row[field]=str(row[field])
        exported[key]=row
    return exported
