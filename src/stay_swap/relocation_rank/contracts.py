from dataclasses import dataclass
from decimal import Decimal,InvalidOperation
from math import isfinite


@dataclass(frozen=True)
class Ranking:
    key: str
    degree: float
    budget: Decimal
    transfer: Decimal
    score: float
    components: dict[str, float]

    def __post_init__(self):
        if any(not value.is_finite() or value < 0 for value in (self.transfer,self.budget)):
            raise ValueError("换房排序金额无效")
        if not all(isfinite(value) for value in (self.score,self.degree,*self.components.values())):
            raise ValueError("换房评分含非有限数字")


def financing(cash):
    if cash is None:
        return None
    try:
        ceiling=Decimal(str(cash))
    except InvalidOperation:
        raise ValueError("补差上限无法解析") from None
    if not ceiling.is_finite() or ceiling<0:
        raise ValueError("补差上限需是非负金额")
    return ceiling
