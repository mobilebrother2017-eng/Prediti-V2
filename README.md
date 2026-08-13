# SDRM Prediction System (Modular)

Sports Data Rapid Modular - Football Match Prediction System using 365scores API.

## Modules

| Module | File | Purpose |
|--------|------|---------|
| S | `fetcher.sh` | **S**ource - Data fetching from 365scores API |
| D | `analyzer.py` | **D**ata - Statistical analysis & feature extraction |
| R | `predictor.py` | **R**ate - Odds analysis & probability calculation |
| M | `output.py` | **M**odular output - Prediction report generator |

## Usage

```bash
# Full prediction for a specific game
./sdrm.sh <gameId>

# Example
./sdrm.sh 4728413
```

## Data Sources

- Game info & scores
- Head-to-head history
- Betting odds (1X2, O/U, BTTS, etc.)
- Team recent form (last 5-10 games)
- Player propositions
- Trend analysis

## Output

Produces a structured prediction report with:
- Match outcome probabilities
- Over/Under analysis
- BTTS (Both Teams To Score)
- Key player scoring probability
- Confidence rating (1-5 stars)
