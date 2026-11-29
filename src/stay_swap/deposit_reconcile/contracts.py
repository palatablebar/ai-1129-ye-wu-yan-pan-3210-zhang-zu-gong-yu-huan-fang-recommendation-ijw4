from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Ledger:
    prior_security: Decimal
    holdback: Decimal
    required: Decimal
    overlap_rent: Decimal

    def __post_init__(self):
        values = (self.prior_security,self.holdback,self.required,self.overlap_rent)
        if any(not value.is_finite() or value < 0 for value in values):
            raise ValueError("押金核对不能使用无效金额")
        if self.holdback > self.prior_security:
            raise ValueError("扣留保证金超过可抵扣本金")

    @property
    def transferable(self):
        return self.prior_security-self.holdback

    @property
    def net(self):
        return self.required - self.transferable + self.overlap_rent

    def balanced(self):
        charge, refund = max(self.net,Decimal(0)), max(-self.net,Decimal(0))
        return self.transferable + charge == self.required + self.overlap_rent + refund

    def numbers(self):
        if not self.balanced():
            raise ValueError("保证金账差")
        return {"old_deposit":str(self.prior_security),"holdback":str(self.holdback),"old_credit":str(self.transferable),
                "new_deposit":str(self.required),"overlap_rent":str(self.overlap_rent),
                "due":str(max(self.net, Decimal(0))),"refund":str(max(-self.net,Decimal(0)))}
