from dataclasses import dataclass
from datetime import date,datetime,timezone
from decimal import Decimal

from ..swap_ticket.contracts import currency, identifier


def tracked_at(value):
    point=datetime.fromisoformat(value)
    if point.tzinfo is None:
        raise ValueError("租约登记时点须有时区")
    return point.astimezone(timezone.utc)


@dataclass(frozen=True)
class Lease:
    unit: str
    rev: int
    logged: datetime
    tenant: str | None
    move_ready: date
    contract_end: date | None
    rent: Decimal
    deposit: Decimal
    reserved: bool
    reservation_until: datetime | None

    def is_reserved(self, instant):
        return self.reserved and (self.reservation_until is None or instant < self.reservation_until)

    @classmethod
    def load(cls,row):
        if type(row["revision"]) is not int or row["revision"]<1:
            raise ValueError("租约修订须为正整数")
        available=date.fromisoformat(row["ready_on"])
        last=date.fromisoformat(row["lease_through"]) if row.get("lease_through") else None
        rent,security = currency(row["rent"]),currency(row["deposit"])
        occupant = row["tenant"]
        if occupant is not None:
            occupant = identifier(occupant, "现租户")
        if occupant and (last is None or available > last):
            raise ValueError("现租户必须有可交接的到期日")
        reserved = row.get("reserved", False)
        until = tracked_at(row["reservation_until"]) if row.get("reservation_until") else None
        logged = tracked_at(row["reported_at"])
        if type(reserved) is not bool or (until and not reserved):
            raise ValueError("保留状态与截止时间矛盾")
        return cls(identifier(row["unit"], "单元"),row["revision"],logged,occupant,
                   available,last,rent,security,reserved,until)
