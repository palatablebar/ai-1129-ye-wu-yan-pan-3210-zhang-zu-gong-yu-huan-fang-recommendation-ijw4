from decimal import Decimal
from unicodedata import normalize
from .contracts import Space


def fit(space, tenant, lease):
    problems=[]
    if lease["reserved"]:
        problems.append("UNIT_RESERVED")
    if space.persons<tenant["people"] or space.rooms<tenant["rooms"]:
        problems.append("SIZE_LIMIT")
    if tenant["wheelchair"] and not space.access:
        problems.append("ACCESSIBILITY_REQUIRED")
    if missing_features(space, tenant):
        problems.append("REQUIRED_FEATURE_MISSING")
    if Decimal(lease["rent"])>Decimal(tenant["budget"]):
        problems.append("RENT_LIMIT")
    return problems


def missing_features(space, tenant):
    requested = set(tenant.get("required_features", []))
    return sorted(requested - space.features)


def describe_match(term, space):
    sections = {"title": [space.title], "zone": [space.zone], "features": sorted(space.features)}
    return [label for label, values in sections.items()
            if any(term in normalize("NFKC", value).casefold() for value in values)]


def match(space, tenant, terms):
    evidence = {term: sources for term in terms if (sources := describe_match(term,space))}
    result = len(evidence)/len(terms) if terms else 0.0
    preferred = normalize("NFKC",space.zone) in tenant["areas"]
    return {"matched_terms":list(evidence),"match_fields":evidence,"affinity":result+0.22*preferred,
            "preferred_zone":preferred}


def enumerate_spaces(request, partners, stock, leases, terms):
    volunteer={tenant["id"]:tenant for tenant in partners}
    by_key={}
    options,rejected=[],[]
    for position, offer in enumerate(stock):
        try:
            item = Space.parse(offer)
        except (KeyError, TypeError, ValueError) as error:
            rejected.append({"row":position,"reasons":["INVALID_UNIT_FACETS"],"detail":str(error)})
            continue
        if item.key in by_key:
            raise ValueError("房源台账出现重复房号")
        by_key[item.key] = item
    for index,space in sorted(by_key.items()):
        if index==request["unit"]:
            continue
        lease=leases.get(index)
        fail=fit(space,request,lease) if lease else ["NO_CURRENT_STATE"]
        partner=volunteer.get(lease["tenant"]) if lease else None
        if lease and lease["tenant"] and (partner is None or partner["unit"]!=index):
            fail.append("OCCUPANT_NOT_OPTED_IN")
        if partner:
            if request["unit"] not in by_key or request["unit"] not in leases:
                fail.append("PARTNER_ORIGIN_UNVERIFIED")
            else:
                fail.extend(f"PARTNER_{r}" for r in fit(by_key[request["unit"]],partner,leases[request["unit"]]))
        if fail:
            rejected.append({"id":index,"title":space.title,"reasons":fail,
                             "missing_required_features":missing_features(space,request)})
        else:
            options.append({"id":index,"title":space.title,"zone":space.zone,"partner":partner,
                            "bedrooms":space.rooms,"accessible":space.access,**match(space,request,terms)})
    return options,rejected
