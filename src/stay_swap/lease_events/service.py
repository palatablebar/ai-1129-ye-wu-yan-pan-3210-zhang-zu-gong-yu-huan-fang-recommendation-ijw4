from .contracts import tracked_at
from .state import as_known,identity_collisions,unpack


def run(case, prior):
    ticket=prior["swap_ticket"]
    table, reasons=as_known(case["leases"],tracked_at(ticket["as_of"]))
    collisions=identity_collisions(table)
    blocked={unit for issue in collisions for unit in issue["units"]}
    table={unit:row for unit,row in table.items() if unit not in blocked}
    origin=table.get(ticket["main"]["unit"])
    eligible=origin is not None and origin.tenant==ticket["main"]["id"] and not origin.reserved
    return {"contracts":unpack(table),"excluded":reasons,"conflicts":collisions,"verified_current_lease":eligible,
            "summary":{"已知租约":len(table),"空房记录":sum(v.tenant is None and not v.reserved for v in table.values()),
                       "从当前租约发起":int(eligible)}}
