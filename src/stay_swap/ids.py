from hashlib import sha256
from json import dumps


def run_id(case):
    encoded = dumps(case, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return sha256(encoded.encode()).hexdigest()[:16]


def quote_id(*parts):
    seed = '|'.join('' if part is None else str(part) for part in parts)
    return 'Q-' + sha256(seed.encode()).hexdigest()[:12].upper()
