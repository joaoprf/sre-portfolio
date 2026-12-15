"""Publish a small, fixed HTTPS summary. No listener or user-supplied queries."""
import json
import math
import os
import time
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = 'http://prometheus.example-monitoring.svc:9090/api/v1/'
FILTER = '{job="demo-https",instance="https://example.com/"}'
SUCCESS = 'probe_success' + FILTER


def query(expr, **params):
    api = 'query_range' if 'start' in params else 'query'
    url = BASE + api + '?' + urlencode(dict(query=expr, **params))
    with urlopen(url, timeout=4) as response:
        data = json.load(response)
    rows = data['data']['result']
    if len(rows) > 1:
        raise ValueError('ambiguous target')
    return rows[0] if rows else {}


def number(value):
    n = float(value)
    return n if math.isfinite(n) else None


def snapshot(now):
    def get(expr):
        row = query(expr, time=now)
        return number(row['value'][1]) if row else None

    stamp = get('timestamp(' + SUCCESS + ')')
    if not stamp or now - stamp > 120:
        raise ValueError('no recent probe')
    state = get(SUCCESS)
    if state not in (0, 1):
        raise ValueError('missing result')
    start = now - 23 * 3600
    row = query('avg_over_time(' + SUCCESS + '[1h])', start=start, end=now, step=3600)
    samples = dict(row.get('values', []))
    return dict(at=int(stamp), ok=bool(state),
                ms=get('1000 * probe_duration_seconds' + FILTER) if state else None,
                days=get('(probe_ssl_earliest_cert_expiry' + FILTER + ' - time()) / 86400'),
                day=get('avg_over_time(' + SUCCESS + '[24h])'),
                week=get('avg_over_time(' + SUCCESS + '[7d])'),
                hours=[number(samples[t]) if t in samples else None
                       for t in range(start, now + 1, 3600)])


if __name__ == '__main__':
    while True:
        try:
            result = snapshot(int(time.time()))
            with open('/out/.next', 'w') as f:
                json.dump(result, f, allow_nan=False)
            os.replace('/out/.next', '/out/status.json')
        except Exception as error:
            print('Snapshot unavailable:', type(error).__name__, flush=True)
        time.sleep(60)
