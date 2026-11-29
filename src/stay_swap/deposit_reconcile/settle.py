from calendar import monthrange
from collections import Counter
from datetime import date,timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from .contracts import Ledger


def prorate(monthly, days, denominator):
    if type(denominator) is not int or not 28 <= denominator <= 31:
        raise ValueError("计费月份天数为 28–31")
    if type(days) is not int or days < 0:
        raise ValueError("计费天数须为非负整数")
    raw=Decimal(monthly)*days/denominator
    return raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def monthly_proration(monthly, start, days):
    if type(days) is not int or not 0 <= days <= 14:
        raise ValueError("计费搬迁天数须在 0–14 天之间")
    if not days:
        return Decimal(0), []
    first = date.fromisoformat(start)
    calendar_days = Counter()
    for offset in range(days):
        day = first + timedelta(days=offset)
        calendar_days[(day.year,day.month)] += 1
    taxable = []
    for (year,month), count in sorted(calendar_days.items()):
        denominator = monthrange(year,month)[1]
        subtotal = prorate(monthly,count,denominator)
        taxable.append({"period":f"{year:04d}-{month:02d}","days":count,"denominator":denominator,"yuan":str(subtotal)})
    return sum((Decimal(row["yuan"]) for row in taxable), start=Decimal(0)), taxable


def preview(request, origin, target, holdback, billing_days):
    held=Decimal(holdback)
    balance=Decimal(origin["deposit"])
    if not held.is_finite() or held<0 or held>balance or held!=held.quantize(Decimal("0.01")):
        raise ValueError("保留押金不得超出原押金，精确到分")
    days = request["overlap_days"]
    extra=monthly_proration(origin["rent"],request.get("move_day"),days)[0] if billing_days == "calendar" else prorate(origin["rent"],days,billing_days)
    return Ledger(balance,held,Decimal(target["deposit"]),extra)


def bill_detail(handover, origin, billing_days):
    days = handover["overlap_days"]
    if billing_days == "calendar":
        return monthly_proration(origin["rent"],handover.get("move_day"),days)[1]
    return ([{"period":"约定计租月","days":days,"denominator":billing_days,
              "yuan":str(prorate(origin["rent"],days,billing_days))}] if days else [])


def day_ledgers(item, origin, target, holds, billing_days):
    days=[]
    for handover in item.get("viable_days") or [item["handover"]]:
        try:
            fees=preview(handover,origin,target,holds.get(origin["unit"],"0"),billing_days)
            other=(preview({"overlap_days":0},target,origin,holds.get(target["unit"],"0"),billing_days).numbers()
                   if item["partner"] else None)
            days.append({"handover":handover,"financials":fees.numbers(),"partner_financials":other,
                         "overlap_billing":bill_detail(handover,origin,billing_days)})
        except (InvalidOperation, ValueError, TypeError) as error:
            days.append({"handover":handover,"invalid":"DEPOSIT_LEDGER_INVALID","detail":str(error)})
    return days


def obligations(plans, current, contracts, holds, billing_days, rejected=None):
    output=[]
    origin=contracts.get(current["unit"])
    for item in plans:
        target=contracts[item["id"]]
        swap=item["partner"]
        try:
            fees=preview(item["handover"],origin,target,holds.get(origin["unit"],"0"),billing_days)
            other=(preview({"overlap_days":0},target,origin,holds.get(target["unit"],"0"),billing_days).numbers()
                   if swap else None)
            schedule=bill_detail(item["handover"],origin,billing_days)
            days=day_ledgers(item,origin,target,holds,billing_days)
        except (InvalidOperation, ValueError, TypeError) as error:
            if rejected is None:
                raise
            rejected.append({"id":item["id"],"title":item["title"],"reason":"DEPOSIT_LEDGER_INVALID","detail":str(error)})
            continue
        output.append({**item,"financials":fees.numbers(),"partner_financials":other,
                       "monthly_rent":target["rent"],"overlap_billing":schedule,"day_options":days})
    return output
