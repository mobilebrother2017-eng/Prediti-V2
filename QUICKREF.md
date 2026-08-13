# SDRM v2 - Quick Reference

## Run Modes

```bash
# Interactive menu (Date / League / Team / Featured / Direct ID)
./sdrm.sh

# Direct prediction by game ID
./sdrm.sh 4733214

# JSON output
python3 sdrm_predictor.py 4733214 --json
```

## Interactive Menu Options

| Option | Description |
|--------|-------------|
| 1. 📅 Date | Today / Tomorrow / Custom / Range |
| 2. 🏆 League | Popular leagues or keyword search |
| 3. ⚽ Team | Search by team name |
| 4. 🔥 Featured | Upcoming featured matches |
| 5. 🎯 Direct | Enter game ID directly |

## Popular League IDs

| ID | League |
|----|--------|
| 572 | UEFA Champions League |
| 332 | UCL Qualifiers |
| 596 | UEFA Europa League Qualifiers |
| 472 | UEFA Super Cup |
| 7 | Premier League |
| 35 | Ligue 1 |
| 23 | Serie A |
| 8 | La Liga |
| 30 | Bundesliga |
| 10 | Community Shield |
| 104 | MLS |

## Upcoming Games (as of 2026-08-13)

| ID | Match | Competition | Date |
|----|-------|-------------|------|
| 4733214 | Arsenal vs Man City | Community Shield | Aug 16 |
| 4809607 | Fenerbahçe vs Lyon | UCL Qualifiers | Aug 18 |
| 4730705 | Lens vs PSG | Super Cup | Aug 17 |

## Output Includes

- 📊 1X2 Match Outcome (with probability bars)
- ⚽ Over/Under 2.5 Goals
- 🥅 Both Teams To Score
- 🎯 Exact Score Prediction
- Confidence Rating (★☆☆☆☆ to ★★★★★)
- Recent Form (Last 10 games)
- Head-to-Head history
- Betting Trends
