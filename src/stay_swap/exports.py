from csv import DictWriter
from io import StringIO
from json import dumps


def csv_cell(value):
    if value is None:
        return ''
    if isinstance(value, (list, dict)):
        value = dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')):
        return "'" + value
    return value


def shortlist_csv(report):
    rows = []
    for source in report['results']:
        row = dict(source)
        quote = row.pop('quote', None)
        if quote is not None:
            row['quote_id'] = quote.get('quote_id')
            row['quote_status'] = quote.get('status')
            row['original_move_day'] = quote.get('original_move_day')
            row['original_top_up'] = quote.get('original_top_up')
            row['reschedule_fee_limit'] = quote.get('reschedule_fee_limit')
            row['net_saving'] = quote.get('net_saving')
        row.pop('day_options', None)
        rows.append(row)
    fixed = ['id', 'title', 'score']
    extra = sorted({key for row in rows for key in row if key not in fixed})
    target = StringIO(newline='')
    writer = DictWriter(target, fieldnames=fixed + extra, lineterminator='\r\n')
    writer.writeheader()
    writer.writerows({key: csv_cell(value) for key, value in row.items()} for row in rows)
    return target.getvalue()


def outcomes_jsonl(report):
    metadata = {key: report[key] for key in ('run_id', 'case', 'query', 'result_count')}
    decision = report.get('decision', {})
    records = ({'type': 'decision', **metadata}, *({'type': 'candidate', **row} for row in report['results']),
               *({'type': 'quote', **row} for row in decision.get('quotes', [])))
    return ''.join(dumps(record, sort_keys=True, ensure_ascii=False) + '\n' for record in records)


def evidence_json(report):
    return dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + '\n'
