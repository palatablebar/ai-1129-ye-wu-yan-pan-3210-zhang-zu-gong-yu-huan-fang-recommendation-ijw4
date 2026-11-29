from datetime import date
from stay_swap.move_chain.contracts import blocked
from stay_swap.move_chain.logistics import calendar


TICKET={"earliest":"2026-12-02","latest":"2026-12-12","overlap":2}
ORIGIN={"unit":"A1","contract_end":"2026-12-07","move_ready":"2026-12-01"}
DEST={"move_ready":"2026-12-04","contract_end":"2026-12-20"}
OBJECT={"id":"B1","partner":None}


# TRAP-23

def test_blackout_last_day_is_exclusive():
    blocked_until=[("2026-12-01","2026-12-04")]
    assert not blocked(date(2026,12,4),2,blocked_until)
    assert blocked(date(2026,12,3),1,blocked_until)


def test_overlap_must_finish_before_old_lease_ends():
    options,_=calendar(TICKET,ORIGIN,DEST,OBJECT,{})
    assert [day.staging_end.day for day in options]==[6,7]


def test_direct_exchange_cannot_supply_parallel_tenancies():
    proposals,reason=calendar(TICKET,ORIGIN,DEST,{**OBJECT,"partner":{"overlap":0}}, {})
    assert proposals==[] and reason=="SWAP_NEEDS_OVERLAP"


def test_overlapping_blackouts_leave_no_move_day():
    days,why=calendar(TICKET,ORIGIN,DEST,OBJECT,{"B1":[("2026-12-04","2026-12-07")]})
    assert days==[] and why=="NO_MOVE_WINDOW"


def test_keys_can_only_be_received_and_returned_when_desk_is_staffed():
    from stay_swap.move_chain.contracts import HandoverDesk

    desk=HandoverDesk.load({"weekdays":[0,1,2,3,4],"force_open":["2026-12-06"]})
    plans,why=calendar(TICKET,ORIGIN,DEST,OBJECT,{},desk)
    assert why is None
    assert [(plan.handover.day,plan.staging_end.day) for plan in plans]==[(4,6)]


def test_closed_desk_blocks_move_even_with_available_elevator():
    from stay_swap.move_chain.contracts import HandoverDesk

    desk=HandoverDesk.load({"weekdays":[]})
    options,why=calendar(TICKET,ORIGIN,DEST,OBJECT,{},desk)
    assert options==[] and why=="KEY_DESK_UNAVAILABLE"


def test_reversed_maintenance_for_one_building_is_isolated():
    from stay_swap.pipeline import cases, execute

    case=cases()["normal"]
    case["closure_dates"]["C2-908"]=[["2026-12-13","2026-12-10"]]
    evidence=execute(case,through="move_chain")["stages"]["move_chain"]
    assert any(row["id"]=="C3-502" for row in evidence["plans"])
    assert next(row["reason"] for row in evidence["rejected"] if row["id"]=="C2-908")=="INVALID_MAINTENANCE_CALENDAR"


def test_local_decision_date_caps_move_even_when_utc_is_previous_day():
    from stay_swap.pipeline import cases, execute

    case=cases()["normal"]
    case["as_of"]="2026-12-19T00:20+08:00"
    report=execute(case,through="move_chain")
    stages=report["stages"]
    assert stages["swap_ticket"]["local_date"]=="2026-12-19"
    assert stages["move_chain"]["plans"]
    assert all(row["handover"]["move_day"]>="2026-12-19" for row in stages["move_chain"]["plans"])
