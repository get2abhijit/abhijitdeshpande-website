#!/usr/bin/env python3
"""Prints a visit report from GoatCounter. Python standard library only; nothing is changed.

    GOATCOUNTER_TOKEN=... python tools/stats.py [--days 7] [--json]

Setup, once:
  1. Switch counting on (see "Visit counts" in README.md): the site code goes in assets/analytics.js.
  2. In GoatCounter: your username (top menu) -> API -> create a key with the read-statistics
     permission only.
  3. Export it as GOATCOUNTER_TOKEN. Keep it out of the repository, out of pages and out of chat.

The numbers are GoatCounter's own counts for the period. The report compares the total with the
period just before it and lists top pages, referrers, countries, browsers and systems, plus
broken addresses (the 404 page reports each missing address as /404/<address>).

Options: --days N (default 7), --code CODE (default: read from assets/analytics.js), --json.
GOATCOUNTER_URL overrides the server address (used for testing; plain http only for localhost).
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent


def site_code():
    text = (ROOT / "assets/analytics.js").read_text(encoding="utf-8")
    m = re.search(r"var CODE = '([^']*)';", text)
    return m.group(1) if m else ""


def base_url(code):
    url = os.environ.get("GOATCOUNTER_URL") or f"https://{code}.goatcounter.com"
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" and parts.hostname not in ("localhost", "127.0.0.1"):
        sys.exit("Refusing to send the API key over plain http.")
    return url.rstrip("/")


class Api:
    def __init__(self, base, token):
        self.base, self.token, self.last = base, token, 0.0

    def get(self, path, **params):
        wait = 0.3 - (time.monotonic() - self.last)      # the API allows 4 requests a second
        if wait > 0:
            time.sleep(wait)
        url = f"{self.base}/api/v0{path}?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        for attempt in (1, 2):
            self.last = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt == 1:
                    time.sleep(1.5)
                    continue
                hint = {401: "the API key is missing or wrong",
                        403: "the key lacks the read-statistics permission",
                        404: "no GoatCounter site with this code"}.get(e.code, "")
                sys.exit(f"GoatCounter answered {e.code} for {path}" + (f": {hint}." if hint else "."))
            except urllib.error.URLError as e:
                sys.exit(f"Could not reach GoatCounter: {e.reason}")


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def pct(now, before):
    if not before:
        return "no earlier data" if not now else "new"
    return f"{(now - before) / before * 100:+.0f}%"


def table(title, rows, empty="nothing yet"):
    print(f"\n{title}")
    if not rows:
        print(f"  {empty}")
        return
    width = max(len(str(c)) for c, _ in rows)
    for count, label in rows:
        print(f"  {str(count).rjust(width)}  {label}")


def main():
    ap = argparse.ArgumentParser(description="Visit report from GoatCounter.")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--code", default="")
    ap.add_argument("--json", action="store_true", help="print the raw numbers as JSON")
    args = ap.parse_args()
    if args.days < 1:
        sys.exit("--days must be at least 1.")

    token = os.environ.get("GOATCOUNTER_TOKEN", "")
    if not token:
        sys.exit("Set GOATCOUNTER_TOKEN first (setup steps are at the top of this file).")
    code = args.code or site_code()
    if not code and not os.environ.get("GOATCOUNTER_URL"):
        sys.exit("No site code: set CODE in assets/analytics.js or pass --code.")
    api = Api(base_url(code), token)

    end = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    start = end - dt.timedelta(days=args.days)
    prev_start = start - dt.timedelta(days=args.days)
    win = {"start": stamp(start), "end": stamp(end)}

    total = api.get("/stats/total", **win)
    before = api.get("/stats/total", start=stamp(prev_start), end=stamp(start))
    hits = api.get("/stats/hits", limit=100, **win)
    refs = api.get("/stats/toprefs", limit=10, **win)
    where = api.get("/stats/locations", limit=8, **win)
    browsers = api.get("/stats/browsers", limit=6, **win)
    systems = api.get("/stats/systems", limit=6, **win)

    pages = [h for h in hits.get("hits", []) if not h.get("event") and not h["path"].startswith("/404/")]
    broken = [h for h in hits.get("hits", []) if h["path"].startswith("/404/")]

    if args.json:
        print(json.dumps({"period": win, "total": total.get("total"), "previous_total": before.get("total"),
                          "pages": pages, "broken": broken, "referrers": refs.get("stats"),
                          "locations": where.get("stats"), "browsers": browsers.get("stats"),
                          "systems": systems.get("stats")}, indent=2))
        return

    now_total, was_total = total.get("total", 0), before.get("total", 0)
    print(f"Visits, last {args.days} day(s) ({start:%d %b} to {end:%d %b %Y}, UTC)")
    print(f"  total {now_total}   previous {args.days} day(s): {was_total}   change: {pct(now_total, was_total)}")
    table("Top pages", [(h["count"], f'{h["path"]}  {h.get("title", "")}'.rstrip()) for h in pages[:10]])
    table("Where visitors came from", [(s["count"], s["name"] or "(direct or unknown)") for s in refs.get("stats", [])])
    table("Countries", [(s["count"], s["name"] or "(unknown)") for s in where.get("stats", [])])
    table("Browsers", [(s["count"], s["name"] or "(unknown)") for s in browsers.get("stats", [])])
    table("Systems", [(s["count"], s["name"] or "(unknown)") for s in systems.get("stats", [])])
    table("Broken addresses people landed on",
          [(h["count"], h["path"][len("/404"):]) for h in broken[:10]], empty="none")
    if len(hits.get("hits", [])) and hits.get("more"):
        print("\n(more pages exist than the 100 fetched; the list above is the top of them)")


if __name__ == "__main__":
    main()
