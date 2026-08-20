# epl-fantrax-draft-2026

Draft-day tooling for an 8-team Premier League Fantrax draft league (2026/27 season).

It builds an auditable player ranking by joining three sources — Fantrax's own player list and ADP, the public Opta-backed Premier League leaderboard for 2025/26, and a spreadsheet projection board — then renders an offline draft board and a live "who should I take next" helper.

## What's here

| File | Purpose |
|---|---|
| `fetch_opta.py` | Pulls the public Premier League (Opta-backed) 2025/26 player leaderboard into `data/sol/opta/`. |
| `normalize_opta.py` | Normalizes that raw leaderboard into Fantrax-style stat categories (`data/opta/`). |
| `build_emergency_rankings.py` | The model. Joins Fantrax players + Opta history + the projection workbook into `outputs/emergency_rankings.csv`, plus a join QC report and a pick plan. |
| `build_draft_board_html.py` | Renders `outputs/draft_board.html` — a single-file, offline, editable draft board. |
| `next.py` | Draft-day one-shot CLI: given picks already taken and your own roster, prints the best available player respecting positional caps. |
| `live_server.py` | Tiny localhost sink (port 8777) that receives live draft state. |
| `console_poller.js` | Paste-once DevTools snippet that polls the Fantrax draft room and pushes state to `live_server.py`. |
| `outputs/DRAFT_ROOM_CARD.md` | The human-readable draft plan the model produced. |
| `reports/draft_model_red_team.md` | A red-team critique of the model's assumptions and failure modes. |

## Usage

```sh
python3 fetch_opta.py            # pull public PL leaderboard
python3 normalize_opta.py        # -> data/opta/
python3 build_emergency_rankings.py
python3 build_draft_board_html.py
open outputs/draft_board.html
```

During the draft:

```sh
python3 next.py --pick 13 --taken id1,id2,... --mine id9,id10
```

Optional live mode: run `python3 live_server.py`, then paste `console_poller.js` into DevTools on your Fantrax draft tab (set `YOUR_LEAGUE_ID` first). State lands in `outputs/live_state.json`.

## Caveats — read before reusing

- **Most of `data/` is committed, but not all of it.** The scraped Opta/Premier League pulls and Fantrax's global player, ADP and scoring-rule data are included, so both data inputs `build_emergency_rankings.py` reads are present. It still needs the projection workbook noted below, which is not in the repo. Six files identifying the other managers in the private league — team names, draft slots, rosters, standings — are gitignored and stay local. Nothing in the modelling pipeline reads them.
- **Hardcoded paths.** `build_emergency_rankings.py` and `build_draft_board_html.py` contain absolute `/Users/jesse/...` paths, and the rankings build expects a projection workbook in `~/Downloads`. Edit the constants at the top of each file before running.
- **League IDs are placeholders.** Anywhere you see `YOUR_LEAGUE_ID`, substitute your own.
- **The Opta endpoint is undocumented.** It's Opta-backed but unofficial and can change or disappear. Its historical reconstruction is a cross-check, not an exact Fantrax total: across 103 reconciled players it correlated 0.988 with captured league totals, mean absolute difference ~25 points.
- **Scoring is league-specific.** The value model encodes one league's scoring rules and roster caps (max 3 F / 5 M / 5 D / 1 G among 11 active). Yours will differ.

This was built for personal use under draft-day time pressure. It is published as-is, not as a maintained library.
