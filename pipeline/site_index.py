#!/usr/bin/env python3
"""Prune rolling days older than --keep-days and write the site's data/index.json.

  python pipeline/site_index.py --rolling days --examples data/days --index _site/data/index.json --keep-days 365
"""
import argparse, datetime as dt, json, os, re, shutil

DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')

def days_in(path):
    if not os.path.isdir(path):
        return []
    return sorted(d for d in os.listdir(path) if DAY.match(d) and os.path.exists(os.path.join(path, d, 'plumes.json')))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rolling', required=True)
    ap.add_argument('--examples', required=True)
    ap.add_argument('--index', required=True)
    ap.add_argument('--keep-days', type=int, default=365)
    a = ap.parse_args()
    rolling = days_in(a.rolling)
    if rolling:
        cutoff = (dt.date.fromisoformat(rolling[-1]) - dt.timedelta(days=a.keep_days - 1)).isoformat()
        for d in [d for d in rolling if d < cutoff]:
            shutil.rmtree(os.path.join(a.rolling, d))
        rolling = [d for d in rolling if d >= cutoff]
    examples = days_in(a.examples)
    os.makedirs(os.path.dirname(a.index), exist_ok=True)
    with open(a.index, 'w') as f:
        json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
                   'latest': rolling[-1] if rolling else (examples[-1] if examples else None),
                   'examples': examples, 'days': rolling[::-1]}, f, separators=(',', ':'))
    print(f'{len(rolling)} rolling days, {len(examples)} example days')

if __name__ == '__main__':
    main()
