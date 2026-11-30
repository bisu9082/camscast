"""A-1 pilot: random sample of OpenAQ archive locations, one recent month of daily files each.

Lists all location ids in the public bucket openaq-data-archive (no API key), draws a seeded random
sample, finds for each the latest month with data up to 2026-10, downloads that month's daily
csv.gz files and keeps PM2.5 and PM10 rows, with the list of all parameters the location
reports that month (a gas such as no2/o3/so2/co marks a multi-pollutant station). Writes data/pilot_pm_<n>.csv.gz and
data/pilot_manifest.json.  Usage: python a1_sample_fetch.py N SEED [manifest to exclude ...]
"""
import concurrent.futures as cf
import gzip
import io
import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

BASE = "https://openaq-data-archive.s3.amazonaws.com/"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:                      # OSError, IncompleteRead, timeouts
            time.sleep(2 * (k + 1))
    return None


def listing(prefix, delimiter="/"):
    out, tok = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "delimiter": delimiter, "max-keys": "1000"}
        if tok:
            q["continuation-token"] = tok
        x = get(BASE + "?" + urllib.parse.urlencode(q))
        if x is None:
            return out
        x = x.decode()
        out += re.findall(r"<Prefix>([^<]+)</Prefix>", x)[1:] if delimiter else []
        out += re.findall(r"<Key>([^<]+)</Key>", x)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m:
            return out
        tok = m.group(1)


def all_locations():
    f = os.path.join(DATA, "location_ids.json")
    if os.path.exists(f):
        return json.load(open(f))
    ids = sorted(int(m) for p in listing("records/csv.gz/")
                 for m in re.findall(r"locationid=(\d+)/", p))
    json.dump(ids, open(f, "w"))
    return ids


CACHE = None


def one(loc):
    cf_ = os.path.join(CACHE, f"{loc}.pkl")
    if os.path.exists(cf_):
        return pd.read_pickle(cf_)
    r = _one(loc)
    pd.to_pickle(r, cf_)
    return r


def _one(loc):
    years = sorted(int(y) for p in listing(f"records/csv.gz/locationid={loc}/")
                   for y in re.findall(r"year=(\d{4})/", p))
    years = [y for y in years if y <= 2026]
    for y in reversed(years):
        months = sorted(int(m) for p in listing(f"records/csv.gz/locationid={loc}/year={y}/")
                        for m in re.findall(r"month=(\d{2})/", p))
        months = [m for m in months if (y, m) <= (2026, 10)]
        if months:
            ym = (y, months[-1])
            break
    else:
        return loc, None, None
    keys = listing(f"records/csv.gz/locationid={loc}/year={ym[0]}/month={ym[1]:02d}/", delimiter="")
    parts = []
    for k in keys:
        b = get(BASE + k)
        if b:
            try:
                parts.append(pd.read_csv(io.BytesIO(gzip.decompress(b))))
            except Exception:
                pass
    if not parts:
        return loc, ym, None
    d = pd.concat(parts)
    if "parameter" not in d.columns or "value" not in d.columns:
        return loc, ym, None
    params = sorted(set(d.parameter.astype(str)))
    d = d[d.parameter.isin(["pm25", "pm10"])].copy()
    d["params_at_location"] = ";".join(params)
    return loc, ym, d


def main():
    n, seed = int(sys.argv[1]), int(sys.argv[2])
    ids = all_locations()
    excl = set()
    for f in sys.argv[3:]:                       # manifests of earlier samples to exclude
        excl |= {int(k) for k in json.load(open(f))["locations"]}
    global CACHE
    CACHE = os.path.join(DATA, f"cache_{n}_{seed}")
    os.makedirs(CACHE, exist_ok=True)
    random.seed(seed)
    sample = random.sample([i for i in ids if i not in excl], n)
    rows, man = [], {"n_locations_in_archive": len(ids), "n_sample": n, "seed": seed, "locations": {}}
    with cf.ThreadPoolExecutor(32) as ex:
        for i, (loc, ym, d) in enumerate(ex.map(one, sample)):
            man["locations"][loc] = dict(month=list(ym) if ym else None,
                                         pm_rows=0 if d is None else int(len(d)))
            if d is not None and len(d):
                rows.append(d)
            if i % 100 == 0:
                print(i, flush=True)
    out = pd.concat(rows) if rows else pd.DataFrame()
    out.to_csv(os.path.join(DATA, f"pilot_pm_{n}_{seed}.csv.gz"), index=False)
    json.dump(man, open(os.path.join(DATA, f"pilot_manifest_{n}_{seed}.json"), "w"), indent=1)
    print("rows", len(out), "locations with pm", out.location_id.nunique() if len(out) else 0)


if __name__ == "__main__":
    main()
