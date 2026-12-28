#!/usr/bin/env python3
"""Builds daily callsign -> registration files from the US DOT BTS On-Time
Performance data (public domain), for days the ADS-B archive does not cover.

Usage: build_bts.py [--before YYYY-MM-DD] <month zip> [<month zip> ...]
Writes data/<AIRLINE>/<YYYY-MM-DD>.json in the same format as build_day.py:
  {"JBU1380": [[registration, type, start_epoch, end_epoch, "BTS"], ...]}
Existing day files (from ADS-B) are never overwritten.
"""
import csv, datetime as dt, io, json, os, sys, zipfile
from collections import defaultdict
from zoneinfo import ZoneInfo

import airportsdata

CARRIERS = {"B6": "JBU"}            # BTS carrier code -> ICAO callsign prefix
AIRPORTS = airportsdata.load("IATA")


def local_to_utc(date, hhmm, iata):
    ap = AIRPORTS.get(iata)
    if not ap or not hhmm:
        return None
    hhmm = hhmm.strip().split(".")[0].zfill(4)
    h, m = int(hhmm[:2]), int(hhmm[2:])
    extra = 0
    if h == 24:                      # BTS writes midnight as 2400
        h, extra = 0, 1
    local = dt.datetime.combine(date + dt.timedelta(days=extra), dt.time(h, m), ZoneInfo(ap["tz"]))
    return local.astimezone(dt.timezone.utc)


def minutes(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def main(args):
    before = None
    if args[:1] == ["--before"]:
        before, args = args[1], args[2:]
    paths = args
    days = defaultdict(lambda: defaultdict(list))
    for path in paths:
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            with z.open(name) as f:
                for r in csv.DictReader(io.TextIOWrapper(f, encoding="latin-1")):
                    prefix = CARRIERS.get(r["Reporting_Airline"])
                    tail = r["Tail_Number"].strip()
                    if not prefix or not tail or r["Cancelled"].strip() in ("1", "1.00"):
                        continue
                    date = dt.date.fromisoformat(r["FlightDate"])
                    dep = r["DepTime"] or r["CRSDepTime"]
                    start = local_to_utc(date, dep, r["Origin"])
                    span = minutes(r["ActualElapsedTime"]) or minutes(r["CRSElapsedTime"])
                    if not start or not span:
                        continue
                    sched = local_to_utc(date, r["CRSDepTime"], r["Origin"])
                    if sched and start < sched - dt.timedelta(hours=6):
                        start += dt.timedelta(days=1)    # delayed past local midnight
                    end = start + dt.timedelta(minutes=span)
                    callsign = prefix + str(int(r["Flight_Number_Reporting_Airline"]))
                    days[(prefix, start.date().isoformat())][callsign].append(
                        [tail, "", int(start.timestamp()), int(end.timestamp()), "BTS"])
    written = 0
    for (prefix, day), index in sorted(days.items()):
        if before and day >= before:
            continue
        out = os.path.join("data", prefix, f"{day}.json")
        if os.path.exists(out):
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w") as f:
            json.dump(index, f, separators=(",", ":"), sort_keys=True)
        written += 1
    print(f"wrote {written} day files")


if __name__ == "__main__":
    main(sys.argv[1:])
