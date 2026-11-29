from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Calendar:
    handover: date
    staging_end: date
    strategy: str
    leaves: str
    arrives: str

    @property
    def days(self):
        return (self.staging_end-self.handover).days

    def paperwork(self):
        return {"move_day":self.handover.isoformat(), "old_keys_due":self.staging_end.isoformat(), "overlap_days":self.days,
                "strategy":self.strategy,"from_unit":self.leaves,"to_unit":self.arrives}


def blocked(day, duration, exclusions):
    until=day+timedelta(days=max(1,duration))
    return any(day<date.fromisoformat(last) and date.fromisoformat(first)<until for first,last in exclusions)


@dataclass(frozen=True)
class HandoverDesk:
    weekdays: frozenset[int]
    staffed: frozenset[date]
    closed: frozenset[date]

    @classmethod
    def load(cls, rule):
        workdays = rule.get("weekdays", list(range(7)))
        if not isinstance(workdays,list) or any(type(day) is not int or day not in range(7) for day in workdays):
            raise ValueError("交接办公室星期编号应为 0–6")
        staffed = frozenset(date.fromisoformat(day) for day in rule.get("force_open",[]))
        closed = frozenset(date.fromisoformat(day) for day in rule.get("force_closed",[]))
        if staffed & closed:
            raise ValueError("交接办公室同一天不能同时开放和关闭")
        return cls(frozenset(workdays),staffed,closed)

    def open_on(self, day):
        return day not in self.closed and (day in self.staffed or day.weekday() in self.weekdays)


def validate_closures(intervals):
    for begin, end in intervals:
        if date.fromisoformat(begin) >= date.fromisoformat(end):
            raise ValueError("设施关闭期间终点必须晚于起点")
