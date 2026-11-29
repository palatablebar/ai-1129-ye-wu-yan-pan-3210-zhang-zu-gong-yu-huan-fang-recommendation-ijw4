from stay_swap.lease_events.contracts import tracked_at
from stay_swap.lease_events.state import as_known,unpack


BASE={"unit":"X","revision":1,"reported_at":"2026-11-14T13:00+08:00","tenant":"U26","ready_on":"2026-12-03","lease_through":"2026-12-29","rent":"3500.20","deposit":"4000"}
CUTOFF=tracked_at("2026-11-29T12:00+08:00")


# TRAP-42

def test_future_vacancy_release_does_not_appear_in_historical_lease():
    future={**BASE,"revision":2,"tenant":None,"reported_at":"2026-11-29T12:01+08:00"}
    stages,notes=as_known([future,BASE],CUTOFF)
    assert stages["X"].tenant=="U26" and notes=={"FUTURE_LEDGER":1}


# TRAP-25

def test_duplicate_version_conflicts_quarantine_both():
    stages,notes=as_known([BASE,{**BASE,"rent":"3500.21"}],CUTOFF)
    assert stages=={} and notes=={"SAME_REVISION_CONFLICT":1}


def test_nonfinite_lease_amount_is_excluded():
    assert as_known([{**BASE,"deposit":"NaN"}],CUTOFF)==({}, {"MALFORMED_LEASE":1})


def test_transport_keeps_money_as_exact_decimal_string():
    snapshot,_=as_known([BASE],CUTOFF)
    assert unpack(snapshot)["X"]["rent"]=="3500.20"


def test_room_hold_expires_at_half_open_timestamp():
    checkout={**BASE,"reserved":True,"reservation_until":"2026-11-29T12:00+08:00"}
    endpoint,_=as_known([checkout],CUTOFF)
    before,_=as_known([checkout],tracked_at("2026-11-29T11:59+08:00"))
    assert not endpoint["X"].reserved
    assert before["X"].reserved
    assert unpack(endpoint)["X"]["reservation_until"]=="2026-11-29T04:00:00+00:00"


def test_multiple_current_units_for_applicant_are_quarantined():
    from stay_swap.pipeline import cases, execute

    case=cases()["normal"]
    case["leases"][2]["tenant"]=case["tenant"]["id"]
    case["leases"][2]["lease_through"]="2026-12-31"
    evidence=execute(case,through="lease_events")["stages"]["lease_events"]
    assert not evidence["verified_current_lease"]
    assert evidence["conflicts"]==[{"tenant":"L468","units":["C1-407","C3-502"],"reason":"OCCUPANCY_CONFLICT"}]
    assert not {"C1-407","C3-502"}.intersection(evidence["contracts"])


def test_out_of_range_exact_decimal_amount_is_quarantined():
    record=BASE | {"deposit":"1e40"}
    assert as_known([record],CUTOFF)==({}, {"MALFORMED_LEASE":1})
