"""A-4: coordinates of every location in the OpenAQ archive (no API key).

For each location id: first object key under records/csv.gz/locationid=<id>/ (one listing with
max-keys=1), download that daily file and keep the location name, coordinates and the parameters of
that day. Appends to data/geo_index.csv (resumable). Country by reverse geocoding afterwards.
Usage: python a6_geo_index.py
"""
import concurrent.futures as cf, csv, gzip, io, json, os, re, sys, time, urllib.parse, urllib.request
BASE = "https://openaq-data-archive.s3.amazonaws.com/"
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(DATA, "geo_index.csv")


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:
            time.sleep(2 * (k + 1))
    return None


def one(loc):
    x = get(BASE + "?" + urllib.parse.urlencode({"list-type": "2", "prefix": f"records/csv.gz/locationid={loc}/", "max-keys": "1"}))
    if x is None:
        return [loc, "", "", "", "", "", "listing_failed"]
    k = re.findall(r"<Key>([^<]+)</Key>", x.decode())
    if not k:
        return [loc, "", "", "", "", "", "no_files"]
    b = get(BASE + k[0])
    if b is None:
        return [loc, "", "", "", "", k[0], "get_failed"]
    try:
        rows = list(csv.DictReader(io.StringIO(gzip.decompress(b).decode("utf-8", "replace"))))
        r0 = rows[0]
        params = ";".join(sorted({r.get("parameter", "") for r in rows}))
        return [loc, r0.get("location", ""), r0.get("lat", ""), r0.get("lon", ""), params, k[0], "ok"]
    except Exception as e:
        return [loc, "", "", "", "", k[0], f"parse_failed"]


def main():
    ids = json.load(open(os.path.join(DATA, "location_ids.json")))
    done = set()
    if os.path.exists(OUT):
        done = {int(r.split(",", 1)[0]) for r in open(OUT, encoding="utf-8").read().splitlines()[1:] if r}
    todo = [i for i in ids if i not in done]
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["location_id", "location", "lat", "lon", "params_first_day", "first_key", "status"])
        with cf.ThreadPoolExecutor(48) as ex:
            for i, row in enumerate(ex.map(one, todo)):
                w.writerow(row)
                if i % 2000 == 0:
                    fh.flush(); print(i, len(todo), flush=True)
    print("done")


if __name__ == "__main__":
    main()
