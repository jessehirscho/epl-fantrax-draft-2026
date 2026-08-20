#!/usr/bin/env python3
"""Draft-day one-shot: given taken + my Fantrax IDs, print best available.

Usage:
  python3 next.py --pick 13 --taken id1,id2,... --mine id9,id10
"""
import argparse
import csv
import json
import os
import time

RANKS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "outputs", "emergency_rankings.csv")
ACTIVE_CAPS = {"F": 3, "M": 5, "D": 5, "G": 1}
TOTAL = 16


def load():
    with open(RANKS, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def num(row, key):
    try:
        return float(row[key])
    except (ValueError, KeyError, TypeError):
        return None


def survival(adp, pick):
    """Red-team ADP survival labels, relative to the given pick."""
    if adp is None:
        return "unknown"
    if adp <= pick - 3:
        return "GONE"
    if adp <= pick + 3:
        return "live"
    if adp <= pick + 10:
        return "likely"
    return "very likely"


def live_state(args, taken, mine):
    """Merge poller state into taken/mine; also set --pick from the live feed."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "outputs", "live_state.json")
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"!! live state unavailable ({exc}) -- using CLI args only\n")
        return taken, mine

    age = time.time() - st.get("ts", 0) / 1000
    if age > 45:
        print(f"!! live state is {age:.0f}s stale -- poller may be dead\n")

    my_team = st.get("myTeamId")
    for p in st.get("made", []):
        sid = p.get("scorerId")
        if not sid:
            continue
        (mine if my_team and p.get("teamId") == my_team else taken).add(sid)

    if st.get("upcoming"):
        args.pick = st["upcoming"]
    print(f"[live {age:.0f}s ago] on the clock: {st.get('onClock')} "
          f"| pick {st.get('upcoming')} | {st.get('timeLeft')}s left")
    return taken, mine


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pick", type=int, required=True, help="my overall pick number")
    ap.add_argument("--taken", default="", help="comma-separated fantrax ids already drafted")
    ap.add_argument("--mine", default="", help="comma-separated fantrax ids on my roster")
    ap.add_argument("--n", type=int, default=12, help="rows to show")
    ap.add_argument("--live", action="store_true",
                    help="read outputs/live_state.json from the poller")
    args = ap.parse_args()

    ids = lambda s: {x.strip() for x in s.split(",") if x.strip()}
    taken, mine = ids(args.taken), ids(args.mine)

    if args.live:
        taken, mine = live_state(args, taken, mine)
    rows = load()
    by_id = {r["fantrax_id"]: r for r in rows}

    counts = {p: 0 for p in ACTIVE_CAPS}
    for pid in mine:
        r = by_id.get(pid)
        if r:
            counts[r["eligible_position"]] = counts.get(r["eligible_position"], 0) + 1

    print(f"=== PICK {args.pick} | roster {len(mine)}/{TOTAL} ===")
    print("  " + "  ".join(
        f"{p} {counts.get(p, 0)}/{c}{' ACTIVE-CAP FULL' if counts.get(p, 0) >= c else ''}"
        for p, c in ACTIVE_CAPS.items()))
    if mine:
        print("  mine: " + ", ".join(
            f"{by_id[p]['player']} ({by_id[p]['eligible_position']})"
            for p in mine if p in by_id))
    print()

    avail = [r for r in rows if r["fantrax_id"] not in taken and r["fantrax_id"] not in mine]
    hdr = f"{'vRk':>4} {'T':<2} {'Player':<26} {'Pos':<3} {'ADP':>6} {'reach':>6}  {'survives':<12} {'flags'}"
    print(hdr)
    print("-" * len(hdr))
    for r in avail[:args.n]:
        adp = num(r, "adp")
        reach = (adp - args.pick) if adp is not None else None
        pos = r["eligible_position"]
        flags = []
        if reach is not None and reach >= 10:
            flags.append(f"REACH +{reach:.0f}")
        if counts.get(pos, 0) >= ACTIVE_CAPS.get(pos, 99):
            flags.append(f"{pos} active cap full -> reserve only")
        if r.get("confidence") and r["confidence"] != "High":
            flags.append(f"conf={r['confidence']}")
        if r.get("set_pieces"):
            flags.append("SP:" + r["set_pieces"])
        print(f"{r['draft_rank']:>4} {r['tier']:<2} {r['player'][:26]:<26} {pos:<3} "
              f"{adp if adp is not None else '-':>6} "
              f"{('%+.0f' % reach) if reach is not None else '-':>6}  "
              f"{survival(adp, args.pick):<12} {'; '.join(flags)}")


if __name__ == "__main__":
    main()
