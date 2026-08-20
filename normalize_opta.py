#!/usr/bin/env python3
"""Normalize public Premier League Opta-backed 2025/26 player aggregates."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

SRC = Path("/Users/jesse/fantrax-draft-2026/data/sol/opta/players_2025_26.json")
OUT = Path("/Users/jesse/fantrax-draft-2026/data/opta")

# Public PL response key -> Fantrax-style category.  Keep these mappings explicit:
# the endpoint is Opta-backed, but Fantrax remains the scoring authority.
FIELDS = {
    "minutes": "timePlayed",
    "appearances": "appearances",
    "starts": "starts",
    "goals": "goals",
    "assists_total": "goalAssists",
    "clean_sheets": "cleanSheets",
    "key_passes_assists_on_shots": "keyPassesAttemptAssists",
    "accurate_crosses_no_corners": "successfulCrossesOpenPlay",
    "aerials_won": "aerialDuelsWon",
    "tackles_won": "tacklesWon",
    "tackles_total": "totalTackles",
    "interceptions": "interceptions",
    "shots_on_target": "shotsOnTargetIncGoals",
    "shots_total": "totalShots",
    "fouls_suffered": "totalFoulsWon",
    "dispossessed": "totalLossesOfPossession",
    "blocked_shots": "blockedShots",
    "shots_blocked": "blocks",
    "yellow_cards": "yellowCards",
    "red_cards": "totalRedCards",
}


def number(value):
    return 0 if value is None else value


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = json.loads(SRC.read_text(encoding="utf-8"))
    rows = []
    source_keys = set()
    for record in raw:
        player = record.get("playerMetadata", {})
        stats = record.get("stats", {})
        source_keys.update(stats)
        row = {
            "source_player_id": str(player.get("id", "")),
            "player_name": player.get("name", ""),
            "first_name": player.get("firstName", ""),
            "last_name": player.get("lastName", ""),
            "position": player.get("position", ""),
            "team": player.get("currentTeam", {}).get("name", ""),
            "team_id": str(player.get("currentTeam", {}).get("id", "")),
            "country": player.get("country", {}).get("country", ""),
        }
        row.update({name: number(stats.get(key)) for name, key in FIELDS.items()})
        rows.append(row)
    rows.sort(key=lambda x: (-x["minutes"], x["player_name"]))

    (OUT / "epl_2025_26_players_normalized.json").write_text(
        json.dumps(rows, indent=2), encoding="utf-8"
    )
    with (OUT / "epl_2025_26_players_normalized.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": str(SRC),
        "source": "Public, undocumented Premier League website endpoint (Opta-backed), not the licensed Stats Perform API.",
        "competition_id": 8,
        "season_id": 2025,
        "season": "2025/26",
        "rows": len(rows),
        "mapping": FIELDS,
        "fields_not_directly_available": [
            "Fantrax player IDs and eligibility",
            "Fantrax's definitive scoring feed and corrections",
            "separate true dispossession event definition (using totalLossesOfPossession as proxy)",
        ],
        "usage": "Historical baseline for personal draft analysis only; reconcile player IDs and totals against Fantrax before use.",
    }
    (OUT / "source_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "columns": len(rows[0])}, indent=2))


if __name__ == "__main__":
    main()
