# EPL Fantrax draft room card — pick 4 of 8

Generated 19 August 2026 from league `YOUR_LEAGUE_ID`, current Fantrax ADP, the supplied projection board, and 2025/26 Opta-backed Premier League statistics.

## First decision

At pick 4:

1. Bruno Fernandes if available.
2. Erling Haaland if available.
3. Bukayo Saka if available.
4. Otherwise take Antoine Semenyo.

Do not pass on one of the first three because the emergency ensemble puts Semenyo slightly higher on last-season custom-scoring form. Saka's lower 2025/26 minutes are the reason for that model result; the market and supplied forward projection still make Saka the preferred draft asset if available.

## Picks 13, 20, 29 and 36

| Pick | Falling value | Realistic target group | Players likely available later |
|---:|---|---|---|
| 13 | Wirtz, Isak or Cunha | Rice, Gibbs-White, Cherki, Mbeumo, Rogers, Doku, Igor Thiago | Rayan, Gabriel, Bruno Guimaraes |
| 20 | Rice through Igor Thiago | Rayan, Gabriel, Bruno Guimaraes, Watkins, Odegaard, Gakpo | Stach, Van Dijk, Enzo, Munoz, Porro |
| 29 | Watkins, Odegaard or Gakpo | Stach, Van Dijk, Enzo, Munoz, Porro, Elliot Anderson, Gyokeres | Ndiaye and the ADP 40–44 group |
| 36 | Stach through Gyokeres | Ndiaye, Tarkowski, Guehi, Gross, O'Reilly, Kudus, Foden | Tavernier, Calvert-Lewin, Le Fee, Dango, Harry Wilson |

## Live rules

- Compare the best three available players in `emergency_rankings.csv`; use the value rank to find bargains and ADP to decide whether a player can wait.
- A player with ADP more than about 10 picks after your current pick is normally a wait, even if his value rank is high. James Garner is the clearest example: strong custom-scoring value, ADP around 58, so target him near picks 45–52 rather than pick 20.
- Secure one goalkeeper, but wait unless a clear run starts. Goalkeeper replacement is not zero, and this league heavily rewards saves.
- Do not force a fixed 2F/4M/3D build. The live league exposes caps, not those minima: maximum 3 F, 5 M, 5 D and 1 G among 11 active players.
- Prefer secure minutes early. Treat set pieces as a tiebreaker, not extra points added on top of a projection that may already include them.
- Before every turn, scan the `falling_value_auto_checks` column in `pick_plan.csv`, then choose from the realistic group.

## Data caveat

The public Premier League endpoint is Opta-backed but undocumented. Its historical reconstruction is a cross-check, not an exact Fantrax total. Across 103 reconciled players it has 0.988 correlation with captured league totals, with a mean absolute difference of about 25 points.
