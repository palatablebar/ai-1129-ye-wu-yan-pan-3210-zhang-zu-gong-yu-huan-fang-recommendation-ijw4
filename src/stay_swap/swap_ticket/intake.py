import re
from unicodedata import normalize
from .contracts import Tenant


def search_tokens(query):
    if not isinstance(query,str) or len(query)>500:
        raise ValueError("必须提供可检索的换房描述")
    parts=normalize("NFKC",query).casefold().replace("·"," ")
    return tuple(dict.fromkeys(re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+",parts)))


def parties(case):
    principal=Tenant.load(case["tenant"])
    counterparts={}
    residences={principal.residence}
    for row in case.get("swap_volunteers",[]):
        alternate=Tenant.load(row)
        if alternate.occupant==principal.occupant or alternate.occupant in counterparts:
            raise ValueError("换房当事人重复登记")
        if alternate.residence in residences:
            raise ValueError("同一现居房间不能重复承诺换出")
        residences.add(alternate.residence)
        counterparts[alternate.occupant]=alternate
    return principal,dict(sorted(counterparts.items()))


def approved_parties(principal, counterparts, checkpoint):
    if principal.consent_until is not None and principal.consent_until <= checkpoint:
        raise ValueError("发起人的换房同意已过期")
    eligible = []
    expired = []
    for person in counterparts.values():
        if person.consent_until is not None and person.consent_until <= checkpoint:
            expired.append({"id": person.occupant, "unit": person.residence, "reason": "EXPIRED_SWAP_CONSENT"})
        else:
            eligible.append(export(person))
    return eligible, expired


def export(tenant):
    return {"id":tenant.occupant,"unit":tenant.residence,"people":tenant.persons,"rooms":tenant.min_rooms,
            "areas":list(tenant.preferred),"wheelchair":tenant.wheelchair,"budget":str(tenant.max_rent),
            "earliest":tenant.earliest.isoformat(),"latest":tenant.latest.isoformat(),"overlap":tenant.parallel,
            "required_features":list(tenant.needs), "cash_limit":str(tenant.cash_limit) if tenant.cash_limit is not None else None,
            "consent_until":tenant.consent_until.isoformat() if tenant.consent_until else None}
