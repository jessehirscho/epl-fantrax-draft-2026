#!/usr/bin/env python3
"""Build an auditable draft-day ensemble from Fantrax, Opta-backed history and the reference board."""

import csv
import json
import math
import re
import statistics
import unicodedata
import zipfile
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path("/Users/jesse/fantrax-draft-2026")
BOOK = Path("/Users/jesse/Downloads/Fantrax_EPL_2026_27_Draft_War_Room_8Team_with_Analytics.xlsx")
FANTRAX = ROOT / "data/fantrax/players_normalized.csv"
OPTA = ROOT / "data/opta/epl_2025_26_players_combined.raw.json"
OUTPUT = ROOT / "outputs/emergency_rankings.csv"
JOIN_QC = ROOT / "outputs/player_join_qc.csv"
PICK_PLAN = ROOT / "outputs/pick_plan.csv"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_name(value):
    value = value or ""
    if "," in value:
        left, right = value.split(",", 1)
        value = f"{right} {left}"
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    value = re.sub(r"\b(jr|junior|filho|neto)\b", "", value)
    return " ".join(re.findall(r"[a-z]+", value))


def workbook_board():
    with zipfile.ZipFile(BOOK) as zf:
        root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in root.findall("m:sheetData/m:row", NS):
        rid = int(row.attrib["r"])
        if rid < 2:
            continue
        record = {}
        for cell in row.findall("m:c", NS):
            col = re.match(r"[A-Z]+", cell.attrib["r"]).group(0)
            inline = cell.find("m:is/m:t", NS)
            raw = cell.find("m:v", NS)
            value = inline.text if inline is not None else (raw.text if raw is not None else None)
            if cell.attrib.get("t") == "n":
                value = num(value)
            record[col] = value
        if record.get("C"):
            rows.append({
                "rank": int(record["A"]), "history_book": num(record.get("B")),
                "name": record["C"], "team": record.get("D"), "position": record.get("E"),
                "projected_points": num(record.get("F")), "floor": num(record.get("G")),
                "pp90": num(record.get("H")), "implied_minutes": num(record.get("J")),
                "set_pieces": record.get("K") or "", "tier_book": record.get("O") or "",
            })
    return rows


def match_score(left, right):
    a, b = normalize_name(left), normalize_name(right)
    score = SequenceMatcher(None, a, b).ratio()
    at, bt = set(a.split()), set(b.split())
    if at and bt and (at <= bt or bt <= at):
        score = max(score, 0.91)
    if a.split()[-1:] == b.split()[-1:] and at & bt:
        score = max(score, 0.90)
    return score


def allocate_matches(players, candidates, candidate_name, cutoff=0.88):
    """Greedy one-to-one identity assignment, exact names before conservative fuzzy pairs."""
    result, used = {}, set()
    by_key = defaultdict(list)
    for idx, candidate in enumerate(candidates):
        by_key[normalize_name(candidate_name(candidate))].append((idx, candidate))
    for p in players:
        key = normalize_name(p["display_name"])
        available = [(idx, c) for idx, c in by_key.get(key, []) if idx not in used]
        if len(available) == 1:
            idx, candidate = available[0]
            result[p["fantrax_id"]] = (candidate, 1.0, "exact")
            used.add(idx)
    pairs = []
    for p in players:
        if p["fantrax_id"] in result:
            continue
        for idx, candidate in enumerate(candidates):
            if idx in used:
                continue
            score = match_score(p["display_name"], candidate_name(candidate))
            if score >= cutoff:
                pairs.append((score, p["fantrax_id"], idx, candidate))
    assigned_players = set(result)
    for score, pid, idx, candidate in sorted(pairs, reverse=True, key=lambda x: x[0]):
        if pid in assigned_players or idx in used:
            continue
        result[pid] = (candidate, score, "fuzzy")
        assigned_players.add(pid)
        used.add(idx)
    return result


def stat(stats, key):
    return num(stats.get(key)) or 0.0


def historical_points(stats, position):
    if position == "G":
        return (
            2 * stat(stats, "savesMade") + 2 * stat(stats, "keyPassesAttemptAssists")
            + 0.5 * stat(stats, "punches") + stat(stats, "successfulDribbles")
            + 25 * stat(stats, "goals") + 0.5 * stat(stats, "totalClearances")
            - stat(stats, "yellowCards") + stat(stats, "aerialDuelsWon")
            + stat(stats, "interceptions") + stat(stats, "tacklesWon") + stat(stats, "interceptions")
            + 6 * stat(stats, "cleanSheets") - 7 * stat(stats, "totalRedCards")
            + 10 * stat(stats, "goalAssists") - 3 * stat(stats, "ownGoalScored")
            + 0.5 * stat(stats, "catches") + 5 * stat(stats, "penaltiesSaved")
            + 5 * stat(stats, "shotsOnTargetIncGoals") - 2 * stat(stats, "goalsConceded")
            + 0.5 * stat(stats, "goalkeeperSmother")
        )
    points = (
        2 * stat(stats, "keyPassesAttemptAssists") + stat(stats, "aerialDuelsWon")
        + stat(stats, "blocks") + stat(stats, "blockedShots")
        + 0.5 * stat(stats, "totalClearances") + stat(stats, "successfulDribbles")
        + stat(stats, "successfulCrossesOpenPlay") - 0.25 * stat(stats, "timesTackled")
        + 0.25 * stat(stats, "totalFoulsWon") + 8 * stat(stats, "goals")
        - 3 * stat(stats, "ownGoalScored") + stat(stats, "interceptions")
        + 3 * stat(stats, "foulWonPenalty") - 7 * stat(stats, "totalRedCards")
        + stat(stats, "hitWoodwork") + 2 * stat(stats, "shotsOnTargetIncGoals")
        + stat(stats, "tacklesWon") - stat(stats, "yellowCards")
        + 6 * stat(stats, "goalAssists")
    )
    if position == "D":
        points += 6 * stat(stats, "cleanSheets") - 1.5 * stat(stats, "goalsConceded")
    if position == "M":
        points += 2 * stat(stats, "cleanSheets")
    return points


def percentile_rank(values, higher_is_better=True):
    ordered = sorted(values, reverse=higher_is_better)
    n = max(1, len(ordered) - 1)
    return {value: idx / n for idx, value in enumerate(ordered)}


def main():
    with FANTRAX.open(newline="", encoding="utf-8") as handle:
        players = list(csv.DictReader(handle))
    board = workbook_board()
    opta_rows = json.loads(OPTA.read_text(encoding="utf-8"))
    board_matches = allocate_matches(players, board, lambda r: r["name"], cutoff=0.88)
    opta_matches = allocate_matches(players, opta_rows, lambda r: r.get("playerMetadata", {}).get("name", ""), cutoff=0.90)

    joined, qc = [], []
    for p in players:
        board_row, board_score, board_method = board_matches.get(p["fantrax_id"], (None, 0, "unmatched"))
        opta_row, opta_score, opta_method = opta_matches.get(p["fantrax_id"], (None, 0, "unmatched"))
        stats = (opta_row or {}).get("stats", {})
        meta = (opta_row or {}).get("playerMetadata", {})
        minutes = stat(stats, "timePlayed") if opta_row else None
        hist_points = historical_points(stats, p["eligible_positions"]) if opta_row else None
        hist_pp90 = hist_points * 90 / minutes if minutes and minutes > 0 else None
        implied = board_row.get("implied_minutes") if board_row else None
        if minutes and implied:
            minutes_base = min(3420, 0.55 * minutes + 0.45 * implied)
        elif implied:
            minutes_base = implied
        elif minutes:
            minutes_base = min(3420, 0.85 * minutes)
        else:
            minutes_base = None
        joined.append({
            **p, "adp": num(p.get("adp")), "board": board_row, "board_match": board_score,
            "opta": opta_row, "opta_match": opta_score, "opta_id": meta.get("id"),
            "opta_minutes": minutes, "hist_custom_points_partial": hist_points,
            "hist_custom_pp90_partial": hist_pp90, "minutes_base": minutes_base,
        })
        qc.append([p["fantrax_id"], p["display_name"], board_row.get("name") if board_row else "", round(board_score, 3), board_method,
                   meta.get("name", ""), round(opta_score, 3), opta_method])

    # Positional shrinkage for historical PP90; keeps tiny samples from dominating.
    pos_rates = defaultdict(list)
    for row in joined:
        if row["hist_custom_pp90_partial"] is not None and (row["opta_minutes"] or 0) >= 900:
            pos_rates[row["eligible_positions"]].append(row["hist_custom_pp90_partial"])
    pos_mean = {pos: statistics.median(vals) for pos, vals in pos_rates.items()}
    for row in joined:
        rate, minutes = row["hist_custom_pp90_partial"], row["opta_minutes"]
        if rate is not None and minutes:
            prior = pos_mean.get(row["eligible_positions"], statistics.median(v for vals in pos_rates.values() for v in vals))
            row["shrunk_pp90"] = (rate * minutes + prior * 900) / (minutes + 900)
            row["custom_projection_partial"] = row["shrunk_pp90"] * row["minutes_base"] / 90 if row["minutes_base"] else None
        else:
            row["shrunk_pp90"] = row["custom_projection_partial"] = None

    adp_values = [r["adp"] for r in joined if r["adp"] is not None]

    # Build one forward-looking base projection without double counting correlated inputs.
    # The supplied projection is preferred. Partial Opta history is calibrated by position
    # only when that projection is absent; ADP is a last-resort imputation, never rank weight.
    calibration = {}
    for pos in ("F", "M", "D", "G"):
        ratios = [
            r["board"]["projected_points"] / r["custom_projection_partial"]
            for r in joined
            if r["eligible_positions"] == pos and r["board"]
            and r["board"]["projected_points"] and r["custom_projection_partial"]
            and r["custom_projection_partial"] > 0
        ]
        calibration[pos] = statistics.median(ratios) if ratios else 1.0

    projected_peers = defaultdict(list)
    for row in joined:
        supplied = row["board"]["projected_points"] if row["board"] else None
        if supplied is not None:
            row["base_projection"] = supplied
            row["projection_source"] = "supplied"
            if row["adp"] is not None:
                projected_peers[row["eligible_positions"]].append((row["adp"], supplied))
        elif row["custom_projection_partial"] is not None:
            row["base_projection"] = row["custom_projection_partial"] * calibration[row["eligible_positions"]]
            row["projection_source"] = "Opta-imputed"
        else:
            row["base_projection"] = None
            row["projection_source"] = "market-imputed"

    for row in joined:
        if row["base_projection"] is not None or row["adp"] is None:
            continue
        peers = sorted(
            projected_peers[row["eligible_positions"]],
            key=lambda pair: abs(math.log(max(pair[0], 1)) - math.log(max(row["adp"], 1))),
        )[:7]
        if peers:
            row["base_projection"] = statistics.median(value for _, value in peers)

    # Conservative positional scarcity: value must survive all three plausible ways
    # an 8-team league can fill its 88 active slots under the live position caps.
    scenarios = {
        "A": {"G": 8, "D": 24, "M": 32, "F": 24},
        "B": {"G": 8, "D": 32, "M": 32, "F": 16},
        "C": {"G": 8, "D": 24, "M": 40, "F": 16},
    }
    replacement = {}
    for label, counts in scenarios.items():
        replacement[label] = {}
        for pos, count in counts.items():
            values = sorted(
                (r["base_projection"] for r in joined if r["eligible_positions"] == pos and r["base_projection"] is not None),
                reverse=True,
            )
            replacement[label][pos] = values[min(count, len(values)) - 1] if values else 0

    confidence_penalty = {"High": 0, "Medium": 8, "Low": 25}
    for row in joined:
        if row["board"] and row["opta"] and (row["opta_minutes"] or 0) >= 1800:
            row["confidence"] = "High"
        elif row["board"] or row["projection_source"] == "Opta-imputed":
            row["confidence"] = "Medium"
        else:
            row["confidence"] = "Low"
        base = row["base_projection"]
        if base is None:
            row["robust_vorp"] = None
            row["draft_value"] = None
            continue
        vorps = [base - replacement[label][row["eligible_positions"]] for label in scenarios]
        row["robust_vorp"] = min(vorps)
        row["draft_value"] = base + 0.35 * row["robust_vorp"] - confidence_penalty[row["confidence"]]

    ranked = sorted(joined, key=lambda r: (
        -(r["draft_value"] if r["draft_value"] is not None else -9999),
        r["adp"] if r["adp"] is not None else 9999,
    ))

    headers = [
        "draft_rank", "tier", "fantrax_id", "player", "team", "eligible_position", "adp", "adp_rank",
        "reference_rank", "reference_2025_26_league_points", "reference_projection", "reference_pp90", "provider_implied_minutes",
        "opta_player_id", "opta_2025_26_minutes", "custom_points_partial_2025_26", "custom_pp90_partial",
        "minutes_blend", "custom_projection_partial", "base_projection", "projection_source", "robust_vorp", "draft_value", "confidence", "pick_4_guidance",
        "pick_13_availability", "set_pieces", "data_warning"
    ]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        for idx, row in enumerate(ranked[:220], 1):
            board_row = row["board"] or {}
            tier = "S" if idx <= 5 else "A" if idx <= 20 else "B" if idx <= 40 else "C" if idx <= 64 else "D" if idx <= 96 else "E" if idx <= 128 else "F"
            confidence = row["confidence"]
            adp = row["adp"]
            pick4 = "AUTO IF AVAILABLE" if adp is not None and adp <= 3.7 else "REALISTIC PICK 4" if adp is not None and adp <= 8.5 else "DO NOT REACH AT 4"
            pick13 = "unlikely" if adp is not None and adp <= 10 else "live" if adp is not None and adp <= 16 else "likely" if adp is not None and adp <= 23 else "very likely"
            warnings = ["partial Opta-to-Fantrax stat mapping; not reconciled to official league totals"]
            if not row["board"]: warnings.append("no reference projection")
            if not row["opta"]: warnings.append("no 2025/26 Opta match")
            writer.writerow({
                "draft_rank": idx, "tier": tier, "fantrax_id": row["fantrax_id"], "player": row["display_name"],
                "team": row["team"], "eligible_position": row["eligible_positions"], "adp": adp,
                "adp_rank": sorted(adp_values).index(adp) + 1 if adp is not None else "", "reference_rank": board_row.get("rank", ""),
                "reference_2025_26_league_points": board_row.get("history_book", ""),
                "reference_projection": board_row.get("projected_points", ""), "reference_pp90": board_row.get("pp90", ""),
                "provider_implied_minutes": board_row.get("implied_minutes", ""), "opta_player_id": row["opta_id"] or "",
                "opta_2025_26_minutes": row["opta_minutes"] or "", "custom_points_partial_2025_26": round(row["hist_custom_points_partial"], 2) if row["hist_custom_points_partial"] is not None else "",
                "custom_pp90_partial": round(row["hist_custom_pp90_partial"], 2) if row["hist_custom_pp90_partial"] is not None else "",
                "minutes_blend": round(row["minutes_base"]) if row["minutes_base"] else "", "custom_projection_partial": round(row["custom_projection_partial"], 2) if row["custom_projection_partial"] is not None else "",
                "base_projection": round(row["base_projection"], 2) if row["base_projection"] is not None else "", "projection_source": row["projection_source"],
                "robust_vorp": round(row["robust_vorp"], 2) if row["robust_vorp"] is not None else "", "draft_value": round(row["draft_value"], 2) if row["draft_value"] is not None else "",
                "confidence": confidence, "pick_4_guidance": pick4,
                "pick_13_availability": pick13, "set_pieces": board_row.get("set_pieces", ""), "data_warning": "; ".join(warnings),
            })
    with JOIN_QC.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["fantrax_id", "fantrax_name", "board_match", "board_similarity", "board_method", "opta_match", "opta_similarity", "opta_method"])
        writer.writerows(qc)
    own_picks = [4, 13, 20, 29, 36, 45, 52, 61, 68, 77, 84, 93, 100, 109, 116, 125]
    with PICK_PLAN.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["round", "overall_pick", "falling_value_auto_checks", "realistic_value_targets", "later_value_do_not_reach"])
        for round_no, pick in enumerate(own_picks, 1):
            falls = [r for r in ranked if r["adp"] is not None and pick - 10 <= r["adp"] < pick - 3]
            live = [r for r in ranked if r["adp"] is not None and pick - 3 <= r["adp"] <= pick + 7]
            later = [r for r in ranked if r["adp"] is not None and pick + 7 < r["adp"] <= pick + 18]
            label = lambda r: f'{r["display_name"]} ({r["eligible_positions"]}, ADP {r["adp"]:.1f}, value rank {ranked.index(r)+1})'
            writer.writerow([round_no, pick, "; ".join(label(r) for r in falls[:4]),
                             "; ".join(label(r) for r in live[:8]), "; ".join(label(r) for r in later[:5])])
    print(json.dumps({"ranked_rows": min(220, len(ranked)), "board_matches": sum(bool(r["board"]) for r in joined),
                      "opta_matches": sum(bool(r["opta"]) for r in joined), "output": str(OUTPUT),
                      "pick_plan": str(PICK_PLAN)}, indent=2))


if __name__ == "__main__":
    main()
