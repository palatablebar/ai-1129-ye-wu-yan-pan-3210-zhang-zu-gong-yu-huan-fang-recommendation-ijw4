from dataclasses import dataclass
from datetime import datetime, date, timezone
from decimal import Decimal, InvalidOperation
from unicodedata import normalize


def clock(raw):
    if not isinstance(raw, str):
        raise ValueError("租约票据的决策时点须为 ISO 日期")
    when = datetime.fromisoformat(raw)
    if when.utcoffset() is None:
        raise ValueError("租约票据的决策时点需注明时区")
    return when.astimezone(timezone.utc)


def currency(raw):
    try:
        money = Decimal(str(raw))
    except InvalidOperation:
        raise ValueError("保证金金额不能解析") from None
    if not money.is_finite() or not 0 <= money < Decimal("100000000") or money != money.quantize(Decimal("0.01")):
        raise ValueError("金额为非负人民币元，最多两位小数")
    return money


def required_tokens(raw, field):
    if not isinstance(raw, list) or any(not isinstance(word, str) or not word.strip() for word in raw):
        raise ValueError(f"{field}须逐项填写")
    return tuple(sorted({normalize("NFKC", word).strip() for word in raw}))


def identifier(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 48:
        raise ValueError(f"{field}编号不合法")
    return normalize("NFKC", value).strip().upper()


@dataclass(frozen=True)
class Booking:
    unit: str
    move_day: date
    top_up: Decimal | None
    partner: str | None
    quote_id: str | None
    fee_limit: Decimal | None
    truck_booked: bool | None

    @classmethod
    def load(cls, row):
        if not isinstance(row, dict):
            raise ValueError("原报价须为对象")
        unit = identifier(first_value(row, ("unit", "unit_id", "flat", "room")), "原报价单元")
        raw_day = first_value(row, ("move_day", "handover_day", "handover_date", "day", "date", "move_in"))
        if isinstance(raw_day, dict):
            raw_day = first_value(raw_day, ("move_day", "handover_day", "day", "date"))
        try:
            move_day = date.fromisoformat(raw_day)
        except (TypeError, ValueError):
            raise ValueError("原报价须包含可识别的交接日") from None
        top_up = optional_money(first_value(row, ("top_up", "topup", "top_up_amount", "cash_due", "due", "supplement")),
                                "原报价补差")
        partner = first_value(row, ("partner", "partner_id", "swap_partner", "partner_tenant"))
        if isinstance(partner, dict):
            partner = first_value(partner, ("id", "tenant", "occupant"))
        if partner is not None:
            partner = identifier(partner, "原报价互换对方")
        truck = row.get("truck") if isinstance(row.get("truck"), dict) else {}
        booked = first_value(truck, ("booked", "reserved"))
        if booked is not None and type(booked) is not bool:
            raise ValueError("搬家车预订状态须为真或假")
        fee_limit = optional_money(
            first_value(row, ("reschedule_fee_limit", "change_fee_limit", "fee_cap", "truck_reschedule_fee_limit"))
            or first_value(truck, ("reschedule_fee_limit", "change_fee_limit", "fee_cap", "fee_limit")),
            "改期费上限")
        if fee_limit is None and booked is False:
            fee_limit = Decimal(0)
        tag = first_value(row, ("quote_id", "quote_ref", "quote"))
        if tag is not None:
            if not isinstance(tag, str) or not tag.strip() or len(tag) > 48:
                raise ValueError("原报价编号不合法")
            tag = tag.strip()
        return cls(unit, move_day, top_up, partner, tag, fee_limit, booked)


def first_value(row, names):
    for name in names:
        if row.get(name) is not None:
            return row[name]
    return None


def optional_money(raw, field):
    try:
        return currency(raw) if raw is not None else None
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field}须为非负人民币元，最多两位小数") from None


@dataclass(frozen=True)
class Tenant:
    occupant: str
    residence: str
    persons: int
    min_rooms: int
    preferred: tuple[str, ...]
    wheelchair: bool
    max_rent: Decimal
    earliest: date
    latest: date
    parallel: int
    needs: tuple[str, ...]
    cash_limit: Decimal | None
    consent_until: datetime | None

    @classmethod
    def load(cls, row):
        earliest, latest = date.fromisoformat(row["earliest"]), date.fromisoformat(row["latest"])
        if earliest > latest or (latest-earliest).days > 120:
            raise ValueError("换房日期不应反转，最多可选 120 天")
        people, rooms, overlap = (row[key] for key in ("people", "min_rooms", "overlap_days"))
        if any(type(n) is not int for n in (people,rooms,overlap)) or not (1 <= rooms <= people <= 8 and 0 <= overlap <= 14):
            raise ValueError("住户人数居室或搬迁重叠天数不合法")
        wheelchair = row.get("wheelchair", False)
        if type(wheelchair) is not bool:
            raise ValueError("无障碍要求须明确为真或假")
        expires = clock(row["consent_until"]) if row.get("consent_until") is not None else None
        cash = currency(row["cash_limit"]) if row.get("cash_limit") is not None else None
        return cls(identifier(row["id"], "租客"), identifier(row["current_unit"], "单元"), people, rooms,
                   required_tokens(row.get("areas", []), "意向地区"), wheelchair, currency(row["rent_limit"]),
                   earliest, latest, overlap, required_tokens(row.get("required_features", []), "必选设施"),
                   cash, expires)
