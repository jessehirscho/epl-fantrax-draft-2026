# Draft model red-team — 19 Aug 2026

Scope: read-only audit of `Fantrax_EPL_2026_27_Draft_War_Room_8Team_with_Analytics.xlsx`, the captured Fantrax league/API snapshots for league `YOUR_LEAGUE_ID`, and the captured Fantrax EPL ADP snapshot.  This is a draft-day framework, not a claim that a public Opta feed can by itself reproduce Fantrax scoring.

## Bottom line

Do **not** draft from the workbook's Agreed Rank or Priority Index alone.  Use its sourced projection/rate inputs as one input, but use the live Fantrax position eligibility, a separately assessed minutes range, and ADP only to decide when to take a player.  The current workbook is useful as a player list; it is not a reliable optimizer.

The live league snapshot confirms: 8 teams, snake draft, 16 total roster slots, 11 active and 5 reserve.  It exposes active-position caps of **1 G, 5 D, 5 M, 3 F**.  It does not expose mandatory starter minima.  This is materially different from the workbook's 2 F / 4 M / 3 D / 1 G assumption (only 10 starters).

## Critical red flags in the workbook

1. **Minutes are circular.** `Draft Board!I:J` calculates 90s as `Proj Pts / PP90` and minutes as that result times 90.  It is an implied minutes value, not an independent minutes forecast.  Any model that rewards both projected points and these minutes double-counts the same projection.
2. **Priority Index is static and non-auditable.** The board's `Projection Index` values are hard-coded; edits to points, floor or set pieces do not update them.
3. **The analytics score double-counts projection.** `Draft Analytics!O13:O87` gives 40% weight to projected points and 15% to VORP; VORP itself is projected points minus replacement.  Its rate/minutes features also originate from the same projection source.
4. **Replacement assumptions are not league-valid.** The model has 2 F, 4 M, 3 D, 1 G (10) rather than 11 active slots, assumes minima that the API does not show, and sets goalkeeper replacement to zero.  A zero-GK baseline makes every goalkeeper's VORP structurally overstated.
5. **Only ranks 1–75 receive analytics.** Every min/max, COUNTIF rank and score range is `$E$13:$E$87`.  That makes values depend on a truncated population while the board contains 157 players.
6. **Table integrity risk.** The Excel table is `A1:Q151`, omits the source column R, stops seven player rows before the board ends, and its stored table headers do not align with the visible headers (for example, table column 1 is “Rank” while A1 is “Agreed Rank” and B1 is historical points).  Do not sort/filter this table until rebuilt.
7. **Set-piece credit is not football value.** The analytics score uses `LEN(set piece text)/10`, while the board's score is described as eight points per category.  Neither distinguishes first taker from a possible taker; the projection source may already include the effect, creating a second double count.
8. **Data completeness is uneven.** Of 157 listed players, 7 have no projection and 31 have no 25/26 league-points value.  Blanks are currently converted to neutral/empty values without a confidence penalty.
9. **Historical totals are not reproducible enough.** Many are recorded as user screenshots or “provided in chat”; no Fantrax player ID, season/stat period, export timestamp, or formula-level reconciliation is retained.
10. **Do not confuse global ADP position labels with league eligibility.** The captured general-ADP endpoint can label a player differently from `leagueInfo.playerInfo[fantraxId].eligiblePos`.  The latter is the draft-room truth.  Example: the board and league snapshot list Saka as M, while the general ADP response displays F.

## Defensible one-hour fallback model

### 1. Lock the data keys

For every candidate, join with **Fantrax player ID**, not name: current league eligible position, club, rostered/free-agent status, global ADP and the player’s raw-stat record.  Preserve source URL/query and timestamp.  Flag unmatched players; never infer an ID from a partial name at draft time.

### 2. Separate rate from minutes

Use three fields, never derived from one another:

* `rate_base`: supplied Fantrax-scoring PP90, cross-checked against 25/26 Fantrax points divided by Opta minutes where both exist.
* `minutes_base`: a manual role forecast anchored to last-season Opta minutes and the provider's implied minutes.  For established returners, use `0.55 × 25/26 Opta minutes + 0.45 × implied provider minutes`; manually override transfer, injury, rotation or new-to-league cases.
* `projection_base = rate_base × minutes_base / 90`.

Also display a low/base/high range.  A pragmatic draft-day range is: low minutes = 70% of base; high minutes = min(3,420, 110% of base).  Do not treat this as a statistical confidence interval.  Give **High uncertainty** to a player with missing inputs, a changing club/role, recent injury, or fewer than ~1,500 historical minutes.

For an Opta-derived historical check, map only statistics whose definitions demonstrably match the league scoring.  Reconcile at least 10 players’ recomputed 25/26 points to their Fantrax totals before using the result.  “Accurate Cross (No Corners)”, “Effective Clearance” and any goalkeeper rules are especially likely to have vendor-definition differences; do not silently substitute a near match.

### 3. Use an eligibility-aware replacement calculation

The production calculation should solve the 88 active starters (8 × 11) under the live caps (max 8 G / 40 D / 40 M / 24 F), with each player assigned only to their **live Fantrax eligibility**.  The position value of player *i* is the loss in optimal 88-player starter value when *i* is removed.  That naturally handles a flex-heavy configuration and does not assume a false positional minimum.

With one hour remaining, use replacement only as a **sensitivity table**, not a precise rank:

* Scenario A: 1 G / 3 D / 4 M / 3 F per team.
* Scenario B: 1 G / 4 D / 4 M / 2 F per team.
* Scenario C: 1 G / 3 D / 5 M / 2 F per team.

For each scenario, calculate a positional replacement level from the final drafted starter at that position.  A player is a positional reach only if their advantage survives all three scenarios.  This is safer than today's hard-coded 202.91 F, 190.91 M, 176.70 D, 0 G levels.

### 4. Rank on value plus uncertainty—not ADP

Suggested dashboard fields:

`Base points | Low points | High points | live position | scenario VORP A/B/C | confidence | ADP | draft-now signal`

Sort primarily by base projection and robust VORP.  Use ADP only as an availability forecast.  Break close ties with secure minutes, then a **confirmed primary** set-piece role (a small tiebreaker, not added points).  Do not add last-year points to projected points: they are correlated evidence, not separate value.

### 5. ADP survival rule

The captured Fantrax ADP file has a mean but no pick-level variance, so it cannot justify an exact survival probability.  Use these conservative labels at pick `P`:

* ADP `≤ P−3`: **do not plan on availability**.
* ADP `P−3` to `P+3`: **live / coin-flip**.
* ADP `P+3` to `P+10`: **likely available**.
* ADP `> P+10`: **very likely available**; do not turn this into a reach.

Update the label after every pick.  If the room systematically reaches F or M, shift the window by the observed average reach rather than trusting global ADP.

## Slot 4 draft plan using captured Fantrax ADP

These are availability tiers, not a substitute for the revised points model.  Parentheses are captured global ADP; use live league eligibility when choosing position value.

| Your pick | Do not plan on / auto if somehow there | Realistic decision tier | Defer tier |
|---|---|---|---|
| 4 | Haaland (1.45), Bruno Fernandes (1.84), Saka (3.66) | Semenyo (5.75); Szoboszlai (7.13), Palmer (8.08), João Pedro (8.13) only if they unexpectedly fall | Anyone ADP 13+ |
| 13 | Wirtz (9.30), Isak (10.37), Cunha (10.94) | Rice (13.25), Gibbs-White (13.50), Cherki (14.65), Mbeumo (15.14), Rogers (16.07), Doku (16.61), Igor Thiago (17.76) | Rayan (22.22), Gabriel (22.31), Bruno Guimarães (22.69) |
| 20 | Rice through Igor Thiago | Rayan, Gabriel, Bruno Guimarães; Watkins (25.12), Ødegaard (25.66), Gakpo (27.65), Stach (28.83) | Van Dijk (29.13), Enzo Fernández (29.37), Muñoz (29.38), Porro (31.22) |
| 29 | Watkins / Ødegaard / Gakpo only as surprises | Stach, Van Dijk, Enzo Fernández, Muñoz, Porro, Elliot Anderson (31.94), Gyökeres (32.55) | Ndiaye (35.93), Kudus (40.38), O'Reilly (40.87), Tarkowski (41.01), Foden (41.57), Guehi (41.59), Groß (41.75) |
| 36 | Stach through Gyökeres | Ndiaye; then the 40–44 ADP group above | Tavernier (43.85), Sarr (45.23), Calvert-Lewin (45.74), Tielemans (47.74), Le Fée (48.91) |

Practical consequences for the existing Pick 4 Plan:

* Its “auto” names at pick 13 (Saka, Haaland, Bruno) are not credible plans given ADP 3.66/1.45/1.84.
* At pick 20, do **not** reach for James Garner (58.10 ADP) or the workbook's rank-17 defender group merely because the plan says to exploit scarcity; the ADP market says they are later decisions.
* At pick 29/36, only draft a premium defender if the revised points model shows a robust advantage across all replacement scenarios.  A defender's historical point total alone is not sufficient.
* Goalkeeper should be selected only once the revised threshold shows a durable edge.  The workbook's “wait” intuition may be correct, but its zero replacement value cannot prove it.

## Draft-room QC checklist (complete before using any rank)

- [ ] League snapshot says 8 teams, snake, 16 roster / 11 active / 5 reserve; use current caps 1 G, 5 D, 5 M, 3 F.
- [ ] Every priority player has Fantrax ID, live eligible position and current club verified in league data.
- [ ] The 7 no-projection and 31 no-history cases are visibly flagged High uncertainty, never ranked as if data were zero.
- [ ] Rate, minutes and final points are separate fields; no points/PP90-derived minutes receives independent weight.
- [ ] At least 10 historical players reconcile between an Opta-stat mapping and actual Fantrax 25/26 totals; mismatch causes that component to be omitted.
- [ ] Set pieces are a role/uncertainty tag only unless a demonstrably non-overlapping projection adjustment is documented.
- [ ] Replacement value is run under all three active-lineup scenarios; GK replacement is non-zero.
- [ ] Ranks use the full candidate pool, not just board ranks 1–75.
- [ ] ADP is timestamped and each current target has a survival label relative to the *next* pick.
- [ ] Before pressing Draft: compare your top three available players' base/low/high, live eligibility, scenario VORP and ADP.  Take the best robust value; only reach when the next same-position tier is expected to disappear.

## Minimum audit trail to retain

Keep raw Fantrax league/ADP responses, raw Opta responses, the player-ID join table, manual minutes overrides with a one-line reason, and the model version/timestamp.  That is the difference between a usable live board and a plausible-looking but unreproducible spreadsheet.
