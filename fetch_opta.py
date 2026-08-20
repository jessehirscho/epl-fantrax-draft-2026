#!/usr/bin/env python3
"""Fetch the public Premier League Opta-backed 2025/26 player leaderboard."""

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = (
    "https://sdp-prem-prod.premier-league-prod.pulselive.com/"
    "api/v3/competitions/8/seasons/2025/players/stats/leaderboard"
)
OUT = Path("/Users/jesse/fantrax-draft-2026/data/sol/opta")


def request(params):
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "personal-fantasy-draft-analysis/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return url, json.load(response)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    params = {"_sort": "time_played:desc", "_limit": 100}
    all_rows = []
    page = 1
    urls = []
    while True:
        url, payload = request(params)
        urls.append(url)
        (OUT / f"page_{page:02d}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        all_rows.extend(payload.get("data", []))
        cursor = payload.get("pagination", {}).get("_next")
        if not cursor:
            break
        params["_next"] = cursor
        page += 1
        time.sleep(0.35)

    deduped = {}
    for row in all_rows:
        pid = str(row.get("playerMetadata", {}).get("id", ""))
        if pid:
            deduped[pid] = row
    combined = list(deduped.values())
    (OUT / "players_2025_26.json").write_text(json.dumps(combined, indent=2), encoding="utf-8")
    manifest = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "competition": "Premier League",
        "competition_id": 8,
        "season": "2025/26",
        "season_id": 2025,
        "source": BASE,
        "pages": page,
        "rows": len(combined),
        "request_urls": urls,
        "note": "Public, undocumented Premier League website endpoint backed by Opta; personal draft analysis only.",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
