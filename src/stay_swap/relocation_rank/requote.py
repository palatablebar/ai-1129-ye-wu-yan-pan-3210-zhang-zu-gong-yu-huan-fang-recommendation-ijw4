"""原报价的兑现、改期与撤回判定。

原报价只给出房源、交接日与当时的补差；门岗规则、租约和现金上限都可能变化。
本模块把每一份原报价与重算后的可搬日期逐日对齐，得到可兑现的交接日，并把
“已订搬家车只报了改期费上限”转成一条保守判断：只有省下的补差严格大于
改期费上限时才值得改约。
"""
from decimal import Decimal, InvalidOperation

from ..ids import quote_id as make_quote_id
from .contracts import financing


def quote_key(quote):
    """原报价的稳定编号：单据自带的编号优先，否则按房源与交接日生成。"""
    tag = quote.get('quote_id')
    if tag:
        return tag
    return make_quote_id('quote', quote.get('unit'), quote.get('move_day'))


def as_decimal(value):
    if value is None:
        return None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return amount if amount.is_finite() else None


def ceiling(cash, principal):
    values = [value for value in (financing(cash), financing(principal.get('cash_limit'))) if value is not None]
    return min(values) if values else None


def partner_ceiling(row):
    partner = row.get('partner') or {}
    return financing(partner['cash_limit']) if partner.get('cash_limit') is not None else None


def day_list(row):
    options = row.get('day_options')
    if options:
        return [dict(day) for day in options]
    return [{'handover': row.get('handover'), 'financials': row.get('financials'),
             'partner_financials': row.get('partner_financials'),
             'overlap_billing': row.get('overlap_billing')}]


def check(day, cash_ceiling, partner_limit):
    """单个交接日对现金上限的核对；返回 (可通过, 失败原因)。"""
    ledger = day.get('financials')
    if not ledger:
        return False, day.get('invalid') or 'DEPOSIT_LEDGER_INVALID'
    due = as_decimal(ledger.get('due'))
    if due is None:
        return False, 'DEPOSIT_LEDGER_INVALID'
    if cash_ceiling is not None and due > cash_ceiling:
        return False, 'TOP_UP_TOO_HIGH'
    if partner_limit is not None:
        other = day.get('partner_financials')
        if not other or as_decimal(other.get('due')) is None:
            return False, 'PARTNER_DEPOSIT_NOT_VERIFIED'
        if as_decimal(other['due']) > partner_limit:
            return False, 'PARTNER_TOP_UP_TOO_HIGH'
    return True, None


def annotate(row, cash, principal):
    """为每个可选日标注是否落在现金上限内。"""
    cash_ceiling = ceiling(cash, principal)
    partner_limit = partner_ceiling(row)
    days = []
    for day in day_list(row):
        allowed, reason = check(day, cash_ceiling, partner_limit)
        days.append({**day, 'affordable': allowed, 'limit_reason': reason})
    return days, cash_ceiling


def day_of(day):
    return (day.get('handover') or {}).get('move_day')


def due_of(day):
    return as_decimal((day.get('financials') or {}).get('due'))


def pick_earliest(days):
    return min(days, key=lambda day: (day_of(day) or '', ))


def pick_cheapest(days):
    return min(days, key=lambda day: (due_of(day) if due_of(day) is not None else Decimal('Infinity'), day_of(day) or ''))


def select_for_quote(quote, days):
    """在原报价与重算日期之间做决定。

    返回 (选中的日或 None, 状态, {补充字段})。
    """
    original_day = quote.get('move_day')
    affordable = [day for day in days if day['affordable']]
    original_seen = any(day_of(day) == original_day for day in days)
    original = next((day for day in affordable if day_of(day) == original_day), None)
    if original is not None:
        others = [day for day in affordable if day_of(day) != original_day]
        fee = as_decimal(quote.get('fee_limit'))
        if others and fee is not None:
            best = pick_cheapest(others)
            saving = (due_of(original) or Decimal(0)) - (due_of(best) or Decimal(0))
            if saving > fee:
                return best, 'RESCHEDULED_FOR_LOWER_TOP_UP', {
                    'saving': str(saving), 'fee_limit': str(fee), 'net_saving': str(saving - fee)}
        return original, 'ORIGINAL_DATE_HELD', {}
    if not affordable:
        over_cap = any(due_of(day) is not None for day in days)
        if original_seen:
            reason = 'ORIGINAL_DAY_OVER_CASH_LIMIT' if over_cap else 'ORIGINAL_DATE_INVALID'
        else:
            reason = 'NO_AFFORDABLE_DAY' if over_cap else 'ORIGINAL_DATE_INVALID'
        return None, reason, {'detail_reason': detail_reason(days)}
    chosen = pick_earliest(affordable)
    status = 'ORIGINAL_DAY_OVER_CASH_LIMIT' if original_seen else 'ORIGINAL_DATE_INVALID'
    return chosen, status, {}


def detail_reason(days):
    """原日期不可兑现时，用最便宜的一天说明真正的卡点。"""
    with_ledger = [day for day in days if day.get('financials') and due_of(day) is not None]
    if not with_ledger:
        return 'DEPOSIT_LEDGER_INVALID'
    cheapest = pick_cheapest(with_ledger)
    if cheapest.get('affordable'):
        return 'ORIGINAL_DATE_INVALID'
    return cheapest.get('limit_reason') or 'TOP_UP_TOO_HIGH'


def select_default(row, days, cash_ceiling=None):
    """没有原报价的候选：取上限内最早的可搬日；都不行则报出最便宜一天的缺口。"""
    affordable = [day for day in days if day['affordable']]
    if affordable:
        return pick_earliest(affordable), None, {}
    with_ledger = [day for day in days if day.get('financials') and due_of(day) is not None]
    if not with_ledger:
        return None, 'DEPOSIT_LEDGER_INVALID', {}
    cheapest = pick_cheapest(with_ledger)
    return None, cheapest.get('limit_reason') or 'TOP_UP_TOO_HIGH', rejection_detail(row, cheapest, cash_ceiling)


def rejection_detail(row, day, cash_ceiling):
    reason = day.get('limit_reason')
    detail = {}
    other = day.get('partner_financials') or {}
    if reason == 'PARTNER_TOP_UP_TOO_HIGH':
        detail = {'partner': (row.get('partner') or {}).get('id'), 'amount': str(other.get('due')),
                  'limit': str(partner_ceiling(row))}
    elif reason == 'TOP_UP_TOO_HIGH':
        detail = {'amount': str(due_of(day))}
    return detail


def candidate_days(days):
    rows = []
    for day in days:
        handover = day.get('handover') or {}
        ledger = day.get('financials') or {}
        other = day.get('partner_financials') or {}
        rows.append({'move_day': handover.get('move_day'), 'old_keys_due': handover.get('old_keys_due'),
                     'top_up': ledger.get('due'), 'partner_top_up': other.get('due'),
                     'affordable': day['affordable'], 'limit_reason': day['limit_reason']})
    return rows


def quote_record(quote, status, selected=None, detail=None, reason=None, withdrawn=False):
    record = {
        'quote_id': quote_key(quote),
        'unit': quote.get('unit'),
        'original_move_day': quote.get('move_day'),
        'original_top_up': quote.get('top_up'),
        'partner': quote.get('partner'),
        'reschedule_fee_limit': quote.get('fee_limit'),
        'truck_booked': quote.get('truck_booked'),
        'status': status,
        'withdrawn': withdrawn,
    }
    if selected is not None:
        record['recommended_move_day'] = day_of(selected)
        record['recommended_top_up'] = (selected.get('financials') or {}).get('due')
    if reason is not None:
        record['reason'] = reason
    if detail:
        record.update({key: value for key, value in detail.items() if key != 'detail_reason'})
    return record


def rejection_map(withdrawn):
    mapping = {}
    for row in withdrawn.get('reasons', []):
        reasons = row.get('reasons') if isinstance(row.get('reasons'), list) else [row.get('reason')]
        mapping[row['id']] = next((reason for reason in reasons if reason), None)
    return mapping


def unmatched_record(quote, proposal_units, rejected_by_id, expired_ids, expired_units=()):
    """原报价的房源没能进入候选时，说明它被撤回或不可兑现的原因。"""
    unit = quote.get('unit')
    partner = quote.get('partner')
    if (partner and partner in expired_ids) or unit in expired_units:
        return quote_record(quote, 'SWAP_CONSENT_WITHDRAWN', reason='EXPIRED_SWAP_CONSENT', withdrawn=True)
    if unit in proposal_units:
        return None
    reason = rejected_by_id.get(unit)
    if isinstance(reason, list):
        reason = reason[0] if reason else None
    if reason == 'SWAP_NEEDS_OVERLAP' and partner:
        return quote_record(quote, 'SWAP_QUOTE_WITHDRAWN', reason=reason, withdrawn=True)
    if reason:
        return quote_record(quote, 'QUOTE_UNIT_UNAVAILABLE', reason=reason)
    return quote_record(quote, 'QUOTE_UNIT_NOT_RECALLED', reason='NOT_ELIGIBLE')
