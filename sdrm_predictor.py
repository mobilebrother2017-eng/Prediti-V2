#!/usr/bin/env python3
"""
SDRM Prediction System - Modular Football Match Predictor
S = Source (Data Fetching)
D = Data (Analysis)
R = Rate (Probability Calculation)
M = Modular Output
"""

import json
import sys
import urllib.request
import urllib.error
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# ============================================================
# MODULE S: SOURCE - Data Fetching
# ============================================================

BASE_URL = "https://webws.365scores.com/web"
PARAMS = "appTypeId=5&langId=1&timezoneName=Asia%2FRangoon&userCountryId=50"
BOOKMAKER_ID = 16  # 365Scores

def fetch_json(url: str) -> dict:
    """Fetch JSON from URL with error handling."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SDRM/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

def fetch_game_info(game_id: int) -> dict:
    """Fetch game H2H data (includes game info, recent form, odds)."""
    url = f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true"
    return fetch_json(url)

def fetch_betting_lines(game_id: int) -> dict:
    """Fetch all betting lines for a game."""
    url = f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}"
    return fetch_json(url)

def fetch_propositions(game_id: int) -> dict:
    """Fetch player proposition bets."""
    url = f"{BASE_URL}/bets/proposition/?{PARAMS}&gameId={game_id}&topBookmakerId={BOOKMAKER_ID}"
    return fetch_json(url)

def fetch_trends() -> dict:
    """Fetch today's betting trends."""
    today = datetime.now().strftime("%d/%m/%Y")
    url = f"{BASE_URL}/trends/?{PARAMS}&sportType=1&date={today}&isTop=true&topBookmaker={BOOKMAKER_ID}"
    return fetch_json(url)

def fetch_news(game_id: int) -> dict:
    """Fetch match preview news."""
    url = f"{BASE_URL}/news/?{PARAMS}&games={game_id}&isPreview=true"
    return fetch_json(url)

# ============================================================
# MODULE D: DATA - Analysis & Feature Extraction
# ============================================================

class MatchAnalyzer:
    """Analyzes raw data and extracts features for prediction."""

    def __init__(self, game_data: dict, lines_data: dict, props_data: dict, trends_data: dict, news_data: dict):
        self.game_data = game_data
        self.lines_data = lines_data
        self.props_data = props_data
        self.trends_data = trends_data
        self.news_data = news_data
        self.game = game_data.get("game", {})
        self.home = self.game.get("homeCompetitor", {})
        self.away = self.game.get("awayCompetitor", {})

    def get_match_info(self) -> dict:
        """Extract basic match information."""
        return {
            "game_id": self.game.get("id"),
            "competition": self.game.get("competitionDisplayName", "Unknown"),
            "start_time": self.game.get("startTime"),
            "status": self.game.get("statusText", "Unknown"),
            "home_team": self.home.get("name", "Home"),
            "away_team": self.away.get("name", "Away"),
            "home_id": self.home.get("id"),
            "away_id": self.away.get("id"),
        }

    def get_odds_analysis(self) -> dict:
        """Analyze betting odds and convert to implied probabilities."""
        lines = self.lines_data.get("lines", [])
        analysis = {}

        for line in lines:
            line_type = line.get("lineType", {})
            lt_id = line_type.get("id")
            lt_name = line_type.get("name", "")

            if lt_id == 1:  # 1X2
                analysis["1x2"] = self._parse_1x2(line)
            elif lt_id == 3:  # Over/Under
                key = line.get("internalOptionValue", "?")
                if "2.5" in str(key):
                    analysis["ou_25"] = self._parse_ou(line)
                elif "1.5" in str(key):
                    analysis["ou_15"] = self._parse_ou(line)
                elif "3.5" in str(key):
                    analysis["ou_35"] = self._parse_ou(line)
            elif lt_id == 14:  # Double Chance
                analysis["dc"] = self._parse_dc(line)
            elif lt_id == 5:  # BTTS
                analysis["btts"] = self._parse_btts(line)

        return analysis

    def _parse_1x2(self, line: dict) -> dict:
        """Parse 1X2 odds to implied probabilities."""
        options = line.get("options", [])
        result = {}
        for opt in options:
            name = opt.get("name", "")
            rate = opt.get("rate", {}).get("decimal", 1.0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            result[name] = {"odds": rate, "implied_prob": prob}
        return result

    def _parse_ou(self, line: dict) -> dict:
        """Parse Over/Under odds."""
        options = line.get("options", [])
        result = {}
        for opt in options:
            name = opt.get("name", "")
            rate = opt.get("rate", {}).get("decimal", 1.0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            result[name] = {"odds": rate, "implied_prob": prob}
        return result

    def _parse_dc(self, line: dict) -> dict:
        """Parse Double Chance odds."""
        options = line.get("options", [])
        result = {}
        for opt in options:
            name = opt.get("name", "")
            rate = opt.get("rate", {}).get("decimal", 1.0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            result[name] = {"odds": rate, "implied_prob": prob}
        return result

    def _parse_btts(self, line: dict) -> dict:
        """Parse BTTS odds."""
        options = line.get("options", [])
        result = {}
        for opt in options:
            name = opt.get("name", "")
            rate = opt.get("rate", {}).get("decimal", 1.0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            result[name] = {"odds": rate, "implied_prob": prob}
        return result

    def get_recent_form(self) -> dict:
        """Extract recent form for both teams from H2H data."""
        home_games = self.home.get("recentGames", [])
        away_games = self.away.get("recentGames", [])

        return {
            "home": self._summarize_form(home_games, self.home.get("id")),
            "away": self._summarize_form(away_games, self.away.get("id")),
        }

    def _summarize_form(self, games: list, team_id: int) -> dict:
        """Summarize form from recent games."""
        if not games:
            return {"played": 0, "wins": 0, "draws": 0, "losses": 0, "goals_for": 0, "goals_against": 0, "form_string": "N/A"}

        wins = draws = losses = gf = ga = 0
        form_chars = []

        for g in games[:10]:
            home_c = g.get("homeCompetitor", {})
            away_c = g.get("awayCompetitor", {})
            scores = g.get("scores", [0, 0])
            home_score = int(scores[0]) if len(scores) > 0 else 0
            away_score = int(scores[1]) if len(scores) > 1 else 0

            is_home = home_c.get("id") == team_id
            team_goals = home_score if is_home else away_score
            opp_goals = away_score if is_home else home_score

            gf += team_goals
            ga += opp_goals

            if team_goals > opp_goals:
                wins += 1
                form_chars.append("W")
            elif team_goals == opp_goals:
                draws += 1
                form_chars.append("D")
            else:
                losses += 1
                form_chars.append("L")

        played = wins + draws + losses
        return {
            "played": played,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "goals_for": gf,
            "goals_against": ga,
            "avg_goals_for": round(gf / played, 2) if played else 0,
            "avg_goals_against": round(ga / played, 2) if played else 0,
            "form_string": "".join(form_chars[:5]),
            "win_rate": round(wins / played * 100, 1) if played else 0,
        }

    def get_h2h_results(self) -> list:
        """Extract head-to-head results."""
        h2h = self.game_data.get("h2h", {})
        games = h2h.get("games", []) if isinstance(h2h, dict) else []
        results = []
        for g in games[:5]:
            home_c = g.get("homeCompetitor", {})
            away_c = g.get("awayCompetitor", {})
            scores = g.get("scores", [0, 0])
            results.append({
                "home": home_c.get("name", "?"),
                "away": away_c.get("name", "?"),
                "score": f"{int(scores[0])}-{int(scores[1])}" if len(scores) >= 2 else "?-?",
                "competition": g.get("competitionDisplayName", ""),
            })
        return results

    def get_trends(self) -> list:
        """Extract relevant trends."""
        trends = self.trends_data.get("trends", [])
        relevant = []
        home_id = self.home.get("id")
        away_id = self.away.get("id")

        for t in trends:
            comp_ids = t.get("competitorIds", [])
            if home_id in comp_ids or away_id in comp_ids or not comp_ids:
                relevant.append({
                    "text": t.get("text", ""),
                    "percentage": t.get("percentage", 0),
                    "odds": t.get("odds", {}).get("rate", {}).get("decimal", 0),
                })
        return relevant

    def get_news_headlines(self) -> list:
        """Extract news headlines."""
        articles = self.news_data.get("news", [])
        return [{"title": a.get("title", ""), "source": a.get("sourceId", ""), "date": a.get("publishDate", "")} for a in articles[:5]]

# ============================================================
# MODULE R: RATE - Probability Calculation
# ============================================================

class PredictionEngine:
    """Calculates predictions based on analyzed data."""

    def __init__(self, analyzer: MatchAnalyzer):
        self.analyzer = analyzer

    def predict(self) -> dict:
        """Generate full prediction."""
        match_info = self.analyzer.get_match_info()
        odds = self.analyzer.get_odds_analysis()
        form = self.analyzer.get_recent_form()
        h2h = self.analyzer.get_h2h_results()
        trends = self.analyzer.get_trends()

        # 1X2 Prediction
        prediction_1x2 = self._predict_1x2(odds, form)

        # Over/Under Prediction
        prediction_ou = self._predict_ou(odds, form)

        # BTTS Prediction
        prediction_btts = self._predict_btts(odds, form)

        # Score Prediction
        score_pred = self._predict_score(odds, form)

        # Confidence Rating
        confidence = self._calculate_confidence(odds, form, h2h)

        return {
            "match_info": match_info,
            "status": match_info.get("status", "Unknown"),
            "predictions": {
                "1x2": prediction_1x2,
                "over_under": prediction_ou,
                "btts": prediction_btts,
                "score": score_pred,
            },
            "confidence": confidence,
            "form": form,
            "h2h": h2h,
            "trends": trends,
        }

    def _predict_1x2(self, odds: dict, form: dict) -> dict:
        """Predict match outcome using odds + form."""
        x2 = odds.get("1x2", {})
        if not x2:
            return {"prediction": "N/A", "reason": "No odds data"}

        # Get implied probabilities
        home_prob = x2.get("1", {}).get("implied_prob", 33)
        draw_prob = x2.get("X", {}).get("implied_prob", 33)
        away_prob = x2.get("2", {}).get("implied_prob", 33)

        # Form adjustment (±5% max)
        home_form = form.get("home", {})
        away_form = form.get("away", {})

        home_wr = home_form.get("win_rate", 50)
        away_wr = away_form.get("win_rate", 50)

        # Blend odds-implied prob (70%) with form (30%)
        adj_home = home_prob * 0.7 + (home_wr) * 0.3
        adj_away = away_prob * 0.7 + (away_wr) * 0.3
        adj_draw = draw_prob  # Draw stays from odds

        # Normalize
        total = adj_home + adj_draw + adj_away
        if total > 0:
            adj_home = round(adj_home / total * 100, 1)
            adj_draw = round(adj_draw / total * 100, 1)
            adj_away = round(adj_away / total * 100, 1)

        # Determine prediction
        probs = {"Home Win": adj_home, "Draw": adj_draw, "Away Win": adj_away}
        best = max(probs, key=probs.get)

        # Confidence level
        margin = sorted(probs.values(), reverse=True)[0] - sorted(probs.values(), reverse=True)[1]

        return {
            "prediction": best,
            "probabilities": probs,
            "margin": round(margin, 1),
            "level": "HIGH" if margin > 15 else "MEDIUM" if margin > 8 else "LOW",
        }

    def _predict_ou(self, odds: dict, form: dict) -> dict:
        """Predict Over/Under 2.5 goals."""
        ou = odds.get("ou_25", {})
        if not ou:
            return {"prediction": "N/A", "reason": "No odds data"}

        over_prob = ou.get("Over", {}).get("implied_prob", 50)
        under_prob = ou.get("Under", {}).get("implied_prob", 50)

        # Form-based goal tendency
        home_form = form.get("home", {})
        away_form = form.get("away", {})

        avg_total = (home_form.get("avg_goals_for", 1.5) + home_form.get("avg_goals_against", 1.5) +
                     away_form.get("avg_goals_for", 1.5) + away_form.get("avg_goals_against", 1.5)) / 2

        # If avg total goals > 2.5, lean over
        form_bias = 5 if avg_total > 2.5 else -5

        adj_over = over_prob + form_bias
        adj_under = under_prob - form_bias

        # Normalize
        total = adj_over + adj_under
        adj_over = round(adj_over / total * 100, 1)
        adj_under = round(adj_under / total * 100, 1)

        prediction = "Over 2.5" if adj_over > adj_under else "Under 2.5"

        return {
            "prediction": prediction,
            "probabilities": {"Over 2.5": adj_over, "Under 2.5": adj_under},
            "avg_total_goals": round(avg_total, 2),
        }

    def _predict_btts(self, odds: dict, form: dict) -> dict:
        """Predict Both Teams To Score."""
        btts = odds.get("btts", {})
        if not btts:
            return {"prediction": "N/A", "reason": "No odds data"}

        yes_prob = btts.get("Yes", {}).get("implied_prob", 50)
        no_prob = btts.get("No", {}).get("implied_prob", 50)

        # Form-based: check if both teams score regularly
        home_form = form.get("home", {})
        away_form = form.get("away", {})

        home_scores_avg = home_form.get("avg_goals_for", 1.0)
        away_scores_avg = away_form.get("avg_goals_for", 1.0)

        form_bias = 3 if home_scores_avg > 1.0 and away_scores_avg > 1.0 else -3

        adj_yes = yes_prob + form_bias
        adj_no = no_prob - form_bias

        total = adj_yes + adj_no
        adj_yes = round(adj_yes / total * 100, 1)
        adj_no = round(adj_no / total * 100, 1)

        return {
            "prediction": "Yes" if adj_yes > adj_no else "No",
            "probabilities": {"Yes": adj_yes, "No": adj_no},
        }

    def _predict_score(self, odds: dict, form: dict) -> dict:
        """Predict most likely score."""
        home_form = form.get("home", {})
        away_form = form.get("away", {})

        home_avg = home_form.get("avg_goals_for", 1.3)
        away_avg = away_form.get("avg_goals_for", 1.0)

        # Round to nearest integer
        home_goals = max(0, round(home_avg))
        away_goals = max(0, round(away_avg))

        # Ensure not 0-0 unless both are very low
        if home_goals == 0 and away_goals == 0:
            home_goals = 1

        alt_scores = []
        for h in range(max(0, home_goals - 1), home_goals + 2):
            for a in range(max(0, away_goals - 1), away_goals + 2):
                if (h, a) != (home_goals, away_goals):
                    alt_scores.append(f"{h}-{a}")

        return {
            "prediction": f"{home_goals}-{away_goals}",
            "alternatives": alt_scores[:4],
            "based_on": f"Home avg {home_avg:.1f} | Away avg {away_avg:.1f}",
        }

    def _calculate_confidence(self, odds: dict, form: dict, h2h: list) -> dict:
        """Calculate overall prediction confidence (1-5 stars)."""
        score = 0
        factors = []

        # Factor 1: Odds clarity (big favorite = more confident)
        x2 = odds.get("1x2", {})
        if x2:
            max_prob = max(v.get("implied_prob", 0) for v in x2.values())
            if max_prob > 60:
                score += 2
                factors.append("Clear favorite in odds")
            elif max_prob > 45:
                score += 1
                factors.append("Moderate favorite")

        # Factor 2: Form consistency
        home_form = form.get("home", {})
        away_form = form.get("away", {})
        if home_form.get("played", 0) >= 5 and away_form.get("played", 0) >= 5:
            score += 1
            factors.append("Sufficient form data")

        # Factor 3: Form divergence (one team clearly better form)
        home_wr = home_form.get("win_rate", 50)
        away_wr = away_form.get("win_rate", 50)
        if abs(home_wr - away_wr) > 30:
            score += 1
            factors.append("Clear form divergence")

        # Factor 4: H2H data available
        if h2h:
            score += 1
            factors.append("H2H data available")

        stars = min(5, max(1, score))
        return {
            "stars": stars,
            "rating": "★" * stars + "☆" * (5 - stars),
            "factors": factors,
        }

# ============================================================
# MODULE M: MODULAR OUTPUT - Report Generator
# ============================================================

class ReportGenerator:
    """Generates formatted prediction reports."""

    def __init__(self, prediction: dict):
        self.pred = prediction

    def generate_text(self) -> str:
        """Generate text report."""
        lines = []
        mi = self.pred.get("match_info", {})
        preds = self.pred.get("predictions", {})
        conf = self.pred.get("confidence", {})
        form = self.pred.get("form", {})
        h2h = self.pred.get("h2h", [])
        trends = self.pred.get("trends", [])

        # Header
        lines.append("=" * 55)
        lines.append("  SDRM PREDICTION SYSTEM")
        lines.append("=" * 55)
        lines.append("")

        # Match Info
        status = self.pred.get("status", "")
        lines.append(f"  {mi.get('home_team', '?')}  vs  {mi.get('away_team', '?')}")
        lines.append(f"  {mi.get('competition', '?')}")
        lines.append(f"  Kick-off: {mi.get('start_time', '?')}")
        if status and status != "Unknown":
            lines.append(f"  Status: {status}")
        lines.append("")

        # Divider
        lines.append("-" * 55)

        # 1X2 Prediction
        p1x2 = preds.get("1x2", {})
        lines.append("  📊 MATCH OUTCOME (1X2)")
        lines.append(f"  ➤ Prediction: {p1x2.get('prediction', 'N/A')}")
        probs = p1x2.get("probabilities", {})
        for k, v in probs.items():
            bar = "█" * int(v / 5) + "░" * (20 - int(v / 5))
            lines.append(f"     {k:>10}: {bar} {v}%")
        lines.append(f"  Level: {p1x2.get('level', 'N/A')} | Margin: {p1x2.get('margin', 0)}%")
        lines.append("")

        # Over/Under
        pou = preds.get("over_under", {})
        lines.append("  ⚽ OVER/UNDER 2.5 GOALS")
        lines.append(f"  ➤ Prediction: {pou.get('prediction', 'N/A')}")
        ou_probs = pou.get("probabilities", {})
        for k, v in ou_probs.items():
            bar = "█" * int(v / 5) + "░" * (20 - int(v / 5))
            lines.append(f"     {k:>10}: {bar} {v}%")
        lines.append(f"  Avg Total Goals: {pou.get('avg_total_goals', '?')}")
        lines.append("")

        # BTTS
        pbtts = preds.get("btts", {})
        lines.append("  🥅 BOTH TEAMS TO SCORE")
        lines.append(f"  ➤ Prediction: {pbtts.get('prediction', 'N/A')}")
        btts_probs = pbtts.get("probabilities", {})
        for k, v in btts_probs.items():
            bar = "█" * int(v / 5) + "░" * (20 - int(v / 5))
            lines.append(f"     {k:>10}: {bar} {v}%")
        lines.append("")

        # Score
        pscore = preds.get("score", {})
        lines.append("  🎯 EXACT SCORE PREDICTION")
        lines.append(f"  ➤ Prediction: {pscore.get('prediction', 'N/A')}")
        lines.append(f"  Alternatives: {', '.join(pscore.get('alternatives', []))}")
        lines.append(f"  Based on: {pscore.get('based_on', '')}")
        lines.append("")

        # Confidence
        lines.append("-" * 55)
        lines.append(f"  CONFIDENCE: {conf.get('rating', 'N/A')}")
        for f in conf.get("factors", []):
            lines.append(f"    ✓ {f}")
        lines.append("")

        # Recent Form
        lines.append("-" * 55)
        lines.append("  📈 RECENT FORM (Last 10)")
        for side in ["home", "away"]:
            f = form.get(side, {})
            team = mi.get(f"{side}_team", side.title())
            form_str = f.get("form_string", "N/A")
            lines.append(f"  {team}: {form_str} ({f.get('played',0)}P {f.get('wins',0)}W {f.get('draws',0)}D {f.get('losses',0)}L)")
            lines.append(f"    GF:{f.get('goals_for',0)} GA:{f.get('goals_against',0)} | Avg: {f.get('avg_goals_for',0):.1f} - {f.get('avg_goals_against',0):.1f}")
        lines.append("")

        # H2H
        if h2h:
            lines.append("-" * 55)
            lines.append("  🔄 HEAD TO HEAD (Recent)")
            for h in h2h[:5]:
                lines.append(f"    {h['home']} {h['score']} {h['away']} ({h['competition']})")
            lines.append("")

        # Trends
        if trends:
            lines.append("-" * 55)
            lines.append("  📉 TRENDS")
            for t in trends[:5]:
                pct = int(t.get("percentage", 0) * 100)
                lines.append(f"    • {t['text']} ({pct}%)")
            lines.append("")

        lines.append("=" * 55)
        lines.append("  Generated by SDRM Prediction System")
        lines.append("=" * 55)

        return "\n".join(lines)

    def generate_json(self) -> str:
        """Generate JSON report."""
        return json.dumps(self.pred, indent=2, ensure_ascii=False)

# ============================================================
# MAIN - SDRM Pipeline
# ============================================================

def run_sdrm(game_id: int) -> str:
    """Run the full SDRM pipeline."""

    # S: Fetch data
    game_data = fetch_game_info(game_id)
    lines_data = fetch_betting_lines(game_id)
    props_data = fetch_propositions(game_id)
    trends_data = fetch_trends()
    news_data = fetch_news(game_id)

    if "error" in game_data:
        return f"Error fetching game data: {game_data['error']}"

    # D: Analyze
    analyzer = MatchAnalyzer(game_data, lines_data, props_data, trends_data, news_data)

    # R: Predict
    engine = PredictionEngine(analyzer)
    prediction = engine.predict()

    # M: Output
    report = ReportGenerator(prediction)
    return report.generate_text()


def run_sdrm_json(game_id: int) -> str:
    """Run SDRM and return JSON."""

    game_data = fetch_game_info(game_id)
    lines_data = fetch_betting_lines(game_id)
    props_data = fetch_propositions(game_id)
    trends_data = fetch_trends()
    news_data = fetch_news(game_id)

    analyzer = MatchAnalyzer(game_data, lines_data, props_data, trends_data, news_data)
    engine = PredictionEngine(analyzer)
    prediction = engine.predict()

    return ReportGenerator(prediction).generate_json()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 sdrm_predictor.py <gameId> [--json]")
        print("Example: python3 sdrm_predictor.py 4728413")
        sys.exit(1)

    game_id = int(sys.argv[1])
    output_json = "--json" in sys.argv

    if output_json:
        print(run_sdrm_json(game_id))
    else:
        print(run_sdrm(game_id))
