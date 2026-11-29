from dataclasses import dataclass

from ..swap_ticket.contracts import identifier, required_tokens


@dataclass(frozen=True)
class Space:
    key: str
    title: str
    zone: str
    features: frozenset[str]
    rooms: int
    persons: int
    access: bool

    @classmethod
    def parse(cls,row):
        if type(row["bedrooms"]) is not int or type(row["capacity"]) is not int or not 1<=row["bedrooms"]<=row["capacity"]<=8:
            raise ValueError("公寓基础间数或入住人数异常")
        label, zone = row["title"], row["zone"]
        access = row.get("accessible",False)
        if not isinstance(label, str) or not label.strip() or not isinstance(zone, str) or not zone.strip():
            raise ValueError("房屋标题与地区缺失")
        if type(access) is not bool:
            raise ValueError("无障碍档案须明确为真假值")
        return cls(identifier(row["id"], "单元"),label,zone,
                   frozenset(required_tokens(row.get("features",[]), "设施")),
                   row["bedrooms"],row["capacity"],access)
