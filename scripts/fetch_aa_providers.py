#!/usr/bin/env python3
"""Scrape every provider/model row from AA's providers leaderboard (status=all).

Source: https://artificialanalysis.ai/leaderboards/providers?status=all
The page is a server-rendered HTML table: one row per (API provider, model
variant). status=all includes older/retired models that the default page hides.

Writes: data/sources/aa_providers.json
"""
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sources" / "aa_providers.json"
URL = "https://artificialanalysis.ai/leaderboards/providers?status=all"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

COLS = ["provider", "model", "intelligence_index", "cost_per_task_usd",
        "minutes_per_task", "first_answer_token_s", "error_rate_pct",
        "context_window", "license"]


def num(s):
    s = s.replace("$", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return None  # "--" or non-numeric


def cells(row_html):
    out = []
    for c in re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", " ", c))
        out.append(" ".join(text.split()))
    return out


def scrape():
    req = urllib.request.Request(URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as resp:
        page = resp.read().decode("utf-8", errors="replace")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        c = cells(tr)
        # Data rows: provider, model, index, cost, minutes, first-answer, error, ctx, license, analysis
        if len(c) < 9 or not c[0] or c[0] == "API Provider":
            continue
        rows.append({
            "provider": c[0],
            "model": c[1],
            "intelligence_index": num(c[2]),
            "cost_per_task_usd": num(c[3]),
            "minutes_per_task": num(c[4]),
            "first_answer_token_s": num(c[5]),
            "error_rate_pct": num(c[6]),
            "context_window": c[7],
            "license": c[8],
        })
    if len(rows) < 50:
        raise RuntimeError(f"only {len(rows)} rows parsed; page layout may have changed")
    return rows


def main():
    rows = scrape()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": URL,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "columns": COLS,
        "rows": rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
    models = len({r["model"] for r in rows})
    providers = len({r["provider"] for r in rows})
    print(f"AA providers: {len(rows)} rows, {models} models, {providers} providers -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
