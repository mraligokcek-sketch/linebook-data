"""Build a small per-airline flight index for one day from the adsb.lol open archive.

Reads the day's readsb globe-history tar from stdin and writes, for each airline
prefix, data/<PREFIX>/<YYYY-MM-DD>.json:
  {"<callsign>": [[registration, type, first_seen_epoch, last_seen_epoch,
                   first_lat, first_lon, last_lat, last_lon], ...], ...}
A new segment starts when a callsign is not heard for 40 minutes.
Source data: adsb.lol, available under the Open Database License (ODbL) 1.0.
"""
import gzip, json, os, sys, tarfile

PREFIXES = tuple(os.environ.get("AIRLINES", "JBU").split(","))
GAP = 2400

def main(day, outdir="data"):
    index = {p: {} for p in PREFIXES}
    tf = tarfile.open(fileobj=sys.stdin.buffer, mode="r|", bufsize=1 << 20)
    for member in tf:
        if not member.isfile() or "trace_full_" not in member.name:
            continue
        raw = tf.extractfile(member).read()
        try:
            raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
        except Exception:
            continue
        if not any(('"' + p).encode() in raw for p in PREFIXES):
            continue
        try:
            trace = json.loads(raw)
        except Exception:
            continue
        reg, typ, t0 = trace.get("r"), trace.get("t"), trace.get("timestamp", 0)
        if not reg:
            continue
        callsign, segs = None, {}
        for p in trace.get("trace", []):
            if len(p) > 8 and isinstance(p[8], dict) and p[8].get("flight"):
                callsign = p[8]["flight"].strip()
            if not callsign or not callsign.startswith(PREFIXES):
                continue
            t = round(t0 + p[0])
            s = segs.setdefault(callsign, [])
            if s and t - s[-1][3] < GAP:
                s[-1][3], s[-1][6], s[-1][7] = t, round(p[1], 3), round(p[2], 3)
            else:
                s.append([reg, typ or "", t, t, round(p[1], 3), round(p[2], 3), round(p[1], 3), round(p[2], 3)])
        for cs, s in segs.items():
            index[cs[:3]].setdefault(cs, []).extend(s)
    for prefix, flights in index.items():
        os.makedirs(os.path.join(outdir, prefix), exist_ok=True)
        with open(os.path.join(outdir, prefix, f"{day}.json"), "w") as f:
            json.dump(flights, f, separators=(",", ":"), sort_keys=True)
        print(prefix, day, len(flights), "callsigns", sum(len(v) for v in flights.values()), "segments")

if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3]))
