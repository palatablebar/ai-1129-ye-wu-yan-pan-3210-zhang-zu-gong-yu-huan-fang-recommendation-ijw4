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
