#!/usr/bin/env python3
"""
SDRM Prediction System v2 - Interactive Custom Selection
Supports: Date / League / Team based filtering
"""

import json
import sys
import urllib.request
from datetime import datetime, timedelta
from typing import Dict, List, Optional

# ============================================================
# CONFIG
# ============================================================

BASE_URL = "https://webws.365scores.com/web"
PARAMS = "appTypeId=5&langId=1&timezoneName=Asia%2FRangoon&userCountryId=50"
BOOKMAKER_ID = 16

# Popular competitions (auto-populated from API)
POPULAR_COMPS = {
    572: "UEFA Champions League",
    332: "UEFA Champions League Qualifiers",
    596: "UEFA Europa League Qualifiers",
    472: "UEFA Super Cup",
    7: "Premier League",
    35: "Ligue 1",
    23: "Serie A",
    8: "La Liga",
    30: "Bundesliga",
    10: "Community Shield",
    9: "EFL Cup",
    20: "Coppa Italia",
    104: "MLS",
    173: "Singapore Premier League",
}

# ============================================================
# DATA FETCHING
# ============================================================

def fetch_json(url: str) -> dict:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SDRM/2.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

def fetch_games_by_date(date_str: str) -> dict:
    """Fetch games for a specific date (DD/MM/YYYY)."""
    url = f"{BASE_URL}/games/?{PARAMS}&startDate={date_str}&endDate={date_str}"
    return fetch_json(url)

def fetch_games_by_date_range(start: str, end: str) -> dict:
    """Fetch games for a date range."""
    url = f"{BASE_URL}/games/?{PARAMS}&startDate={start}&endDate={end}"
    return fetch_json(url)

def fetch_featured_games(count: int = 20) -> dict:
    """Fetch featured/upcoming games."""
    url = f"{BASE_URL}/games/featured/?{PARAMS}&sports=1&showOdds=true&numberOfGames={count}&context=1&topBookmaker={BOOKMAKER_ID}"
    return fetch_json(url)

def fetch_game_info(game_id: int) -> dict:
    url = f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true"
    return fetch_json(url)

def fetch_betting_lines(game_id: int) -> dict:
    url = f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}"
    return fetch_json(url)

def fetch_propositions(game_id: int) -> dict:
    url = f"{BASE_URL}/bets/proposition/?{PARAMS}&gameId={game_id}&topBookmakerId={BOOKMAKER_ID}"
    return fetch_json(url)

def fetch_trends() -> dict:
    today = datetime.now().strftime("%d/%m/%Y")
    url = f"{BASE_URL}/trends/?{PARAMS}&sportType=1&date={today}&isTop=true&topBookmaker={BOOKMAKER_ID}"
    return fetch_json(url)

def fetch_news(game_id: int) -> dict:
    url = f"{BASE_URL}/news/?{PARAMS}&games={game_id}&isPreview=true"
    return fetch_json(url)

def fetch_competitions() -> dict:
    url = f"{BASE_URL}/competitions/featured/?{PARAMS}&sports=1&withSeasons=true&type=stats"
    return fetch_json(url)

# ============================================================
# GAME BROWSER
# ============================================================

class GameBrowser:
    """Browse and filter games by date, league, or team."""

    def __init__(self):
        self.all_games = []
        self.competitions = {}
        self.countries = {}

    def load_featured(self):
        """Load featured/upcoming games."""
        data = fetch_featured_games(50)
        self._parse_game_data(data)

    def load_by_date(self, date_str: str):
        """Load games for a specific date."""
        data = fetch_games_by_date(date_str)
        self._parse_game_data(data)

    def load_by_date_range(self, start: str, end: str):
        """Load games for a date range."""
        data = fetch_games_by_date_range(start, end)
        self._parse_game_data(data)

    def _parse_game_data(self, data: dict):
        """Parse API response into game list."""
        # Parse competitions
        for comp in data.get("competitions", []):
            self.competitions[comp["id"]] = comp.get("name", "?")

        # Parse countries
        for c in data.get("countries", []):
            self.countries[c["id"]] = c.get("name", "?")

        # Parse games from competitions
        for comp in data.get("competitions", []):
            comp_id = comp.get("id")
            comp_name = comp.get("name", "?")
            country_id = comp.get("countryId")
            country = self.countries.get(country_id, "?")

            for g in comp.get("games", []):
                game = self._extract_game(g, comp_name, country)
                # Avoid duplicates
                if not any(x["id"] == game["id"] for x in self.all_games):
                    self.all_games.append(game)

        # Also check top-level games (featured endpoint)
        for g in data.get("games", []):
            comp_name = g.get("competitionDisplayName", "?")
            game = self._extract_game(g, comp_name, "")
            if not any(x["id"] == game["id"] for x in self.all_games):
                self.all_games.append(game)

    def _extract_game(self, g: dict, comp_name: str, country: str) -> dict:
        home = g.get("homeCompetitor", {})
        away = g.get("awayCompetitor", {})
        scores = g.get("scores", [])
        return {
            "id": g.get("id"),
            "competition": comp_name,
            "country": country,
            "home": home.get("name", "?"),
            "away": away.get("name", "?"),
            "home_id": home.get("id"),
            "away_id": away.get("id"),
            "start_time": g.get("startTime", "?"),
            "status": g.get("statusText", "?"),
            "score": f"{int(scores[0])}-{int(scores[1])}" if len(scores) >= 2 else "",
        }

    def filter_by_league(self, keyword: str) -> list:
        """Filter games by league name (case-insensitive)."""
        keyword = keyword.lower()
        return [g for g in self.all_games if keyword in g["competition"].lower()]

    def filter_by_team(self, keyword: str) -> list:
        """Filter games by team name (case-insensitive)."""
        keyword = keyword.lower()
        return [g for g in self.all_games
                if keyword in g["home"].lower() or keyword in g["away"].lower()]

    def list_leagues(self) -> list:
        """Get unique leagues from loaded games."""
        leagues = {}
        for g in self.all_games:
            comp = g["competition"]
            if comp not in leagues:
                leagues[comp] = 0
            leagues[comp] += 1
        return sorted(leagues.items(), key=lambda x: -x[1])

    def display_games(self, games: list, title: str = "GAMES"):
        """Display games in a formatted table."""
        if not games:
            print(f"\n  No {title.lower()} found.\n")
            return

        print(f"\n{'='*70}")
        print(f"  {title} ({len(games)} matches)")
        print(f"{'='*70}")
        print(f"  {'ID':<10} {'League':<28} {'Match':<25} {'Status'}")
        print(f"  {'-'*10} {'-'*28} {'-'*25} {'-'*10}")

        for g in games:
            gid = g["id"]
            league = g["competition"][:27]
            match = f"{g['home']} vs {g['away']}"[:24]
            status = g["status"]
            score = g["score"]
            if score and status == "Ended":
                status = f"{score} (FT)"
            elif status == "Scheduled":
                time_str = g["start_time"]
                if "T" in time_str:
                    try:
                        dt = datetime.fromisoformat(time_str.replace("+06:30", "+06:30"))
                        status = dt.strftime("%m/%d %H:%M")
                    except:
                        status = time_str[:16]
            print(f"  {gid:<10} {league:<28} {match:<25} {status}")

        print(f"{'='*70}")

# ============================================================
# PREDICTION ENGINE (from v1)
# ============================================================

class MatchAnalyzer:
    def __init__(self, game_data, lines_data, props_data, trends_data, news_data):
        self.game_data = game_data
        self.lines_data = lines_data
        self.props_data = props_data
        self.trends_data = trends_data
        self.news_data = news_data
        self.game = game_data.get("game", {})
        self.home = self.game.get("homeCompetitor", {})
        self.away = self.game.get("awayCompetitor", {})

    def get_match_info(self):
        return {
            "game_id": self.game.get("id"),
            "competition": self.game.get("competitionDisplayName", "Unknown"),
            "start_time": self.game.get("startTime"),
            "status": self.game.get("statusText", "Unknown"),
            "home_team": self.home.get("name", "Home"),
            "away_team": self.away.get("name", "Away"),
        }

    def get_odds_analysis(self):
        lines = self.lines_data.get("lines", [])
        analysis = {}
        for line in lines:
            lt_id = line.get("lineType", {}).get("id")
            if lt_id == 1:
                analysis["1x2"] = self._parse_line(line)
            elif lt_id == 3:
                key = line.get("internalOptionValue", "?")
                if "2.5" in str(key):
                    analysis["ou_25"] = self._parse_line(line)
                elif "1.5" in str(key):
                    analysis["ou_15"] = self._parse_line(line)
                elif "3.5" in str(key):
                    analysis["ou_35"] = self._parse_line(line)
            elif lt_id == 14:
                analysis["dc"] = self._parse_line(line)
            elif lt_id == 5:
                analysis["btts"] = self._parse_line(line)
        return analysis

    def _parse_line(self, line):
        result = {}
        for opt in line.get("options", []):
            name = opt.get("name", "")
            rate = opt.get("rate", {}).get("decimal", 1.0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            result[name] = {"odds": rate, "implied_prob": prob}
        return result

    def get_recent_form(self):
        return {
            "home": self._summarize_form(self.home.get("recentGames", []), self.home.get("id")),
            "away": self._summarize_form(self.away.get("recentGames", []), self.away.get("id")),
        }

    def _summarize_form(self, games, team_id):
        if not games:
            return {"played": 0, "wins": 0, "draws": 0, "losses": 0, "goals_for": 0, "goals_against": 0, "form_string": "N/A", "avg_goals_for": 0, "avg_goals_against": 0, "win_rate": 0}
        wins = draws = losses = gf = ga = 0
        form_chars = []
        for g in games[:10]:
            home_c = g.get("homeCompetitor", {})
            scores = g.get("scores", [0, 0])
            hs = int(scores[0]) if len(scores) > 0 else 0
            as_ = int(scores[1]) if len(scores) > 1 else 0
            is_home = home_c.get("id") == team_id
            tg = hs if is_home else as_
            og = as_ if is_home else hs
            gf += tg; ga += og
            if tg > og: wins += 1; form_chars.append("W")
            elif tg == og: draws += 1; form_chars.append("D")
            else: losses += 1; form_chars.append("L")
        played = wins + draws + losses
        return {
            "played": played, "wins": wins, "draws": draws, "losses": losses,
            "goals_for": gf, "goals_against": ga,
            "avg_goals_for": round(gf/played, 2) if played else 0,
            "avg_goals_against": round(ga/played, 2) if played else 0,
            "form_string": "".join(form_chars[:5]),
            "win_rate": round(wins/played*100, 1) if played else 0,
        }

    def get_h2h_results(self):
        h2h = self.game_data.get("h2h", {})
        games = h2h.get("games", []) if isinstance(h2h, dict) else []
        results = []
        for g in games[:5]:
            home_c = g.get("homeCompetitor", {})
            away_c = g.get("awayCompetitor", {})
            scores = g.get("scores", [0, 0])
            results.append({
                "home": home_c.get("name", "?"), "away": away_c.get("name", "?"),
                "score": f"{int(scores[0])}-{int(scores[1])}" if len(scores) >= 2 else "?-?",
                "competition": g.get("competitionDisplayName", ""),
            })
        return results

    def get_trends(self):
        trends = self.trends_data.get("trends", [])
        home_id = self.home.get("id")
        away_id = self.away.get("id")
        return [{"text": t.get("text",""), "pct": t.get("percentage",0)} for t in trends
                if home_id in t.get("competitorIds", []) or away_id in t.get("competitorIds", [])]

class PredictionEngine:
    def __init__(self, analyzer):
        self.a = analyzer

    def predict(self):
        mi = self.a.get_match_info()
        odds = self.a.get_odds_analysis()
        form = self.a.get_recent_form()
        h2h = self.a.get_h2h_results()
        trends = self.a.get_trends()

        return {
            "match_info": mi, "status": mi.get("status",""),
            "predictions": {
                "1x2": self._predict_1x2(odds, form),
                "over_under": self._predict_ou(odds, form),
                "btts": self._predict_btts(odds, form),
                "score": self._predict_score(odds, form),
            },
            "confidence": self._confidence(odds, form, h2h),
            "form": form, "h2h": h2h, "trends": trends,
        }

    def _predict_1x2(self, odds, form):
        x2 = odds.get("1x2", {})
        if not x2: return {"prediction": "N/A", "probabilities": {}, "level": "N/A", "margin": 0}
        hp = x2.get("1",{}).get("implied_prob",33)
        dp = x2.get("X",{}).get("implied_prob",33)
        ap = x2.get("2",{}).get("implied_prob",33)
        hwr = form.get("home",{}).get("win_rate",50)
        awr = form.get("away",{}).get("win_rate",50)
        ah = hp*0.7 + hwr*0.3
        aa = ap*0.7 + awr*0.3
        ad = dp
        t = ah+ad+aa
        if t > 0: ah,ad,aa = round(ah/t*100,1), round(ad/t*100,1), round(aa/t*100,1)
        probs = {"Home Win": ah, "Draw": ad, "Away Win": aa}
        best = max(probs, key=probs.get)
        margin = sorted(probs.values(), reverse=True)[0] - sorted(probs.values(), reverse=True)[1]
        return {"prediction": best, "probabilities": probs, "margin": round(margin,1),
                "level": "HIGH" if margin > 15 else "MEDIUM" if margin > 8 else "LOW"}

    def _predict_ou(self, odds, form):
        ou = odds.get("ou_25", {})
        if not ou: return {"prediction": "N/A", "probabilities": {}}
        op = ou.get("Over",{}).get("implied_prob",50)
        up = ou.get("Under",{}).get("implied_prob",50)
        hf = form.get("home",{})
        af = form.get("away",{})
        avg = (hf.get("avg_goals_for",1.5)+hf.get("avg_goals_against",1.5)+af.get("avg_goals_for",1.5)+af.get("avg_goals_against",1.5))/2
        bias = 5 if avg > 2.5 else -5
        ao, au = op+bias, up-bias
        t = ao+au
        ao, au = round(ao/t*100,1), round(au/t*100,1)
        return {"prediction": "Over 2.5" if ao > au else "Under 2.5",
                "probabilities": {"Over 2.5": ao, "Under 2.5": au}, "avg_total_goals": round(avg,2)}

    def _predict_btts(self, odds, form):
        btts = odds.get("btts", {})
        if not btts: return {"prediction": "N/A", "probabilities": {}}
        yp = btts.get("Yes",{}).get("implied_prob",50)
        np_ = btts.get("No",{}).get("implied_prob",50)
        bias = 3 if form.get("home",{}).get("avg_goals_for",1)>1 and form.get("away",{}).get("avg_goals_for",1)>1 else -3
        ay, an = yp+bias, np_-bias
        t = ay+an
        ay, an = round(ay/t*100,1), round(an/t*100,1)
        return {"prediction": "Yes" if ay > an else "No", "probabilities": {"Yes": ay, "No": an}}

    def _predict_score(self, odds, form):
        hg = max(0, round(form.get("home",{}).get("avg_goals_for",1.3)))
        ag = max(0, round(form.get("away",{}).get("avg_goals_for",1.0)))
        if hg == 0 and ag == 0: hg = 1
        alts = [f"{h}-{a}" for h in range(max(0,hg-1),hg+2) for a in range(max(0,ag-1),ag+2) if (h,a)!=(hg,ag)]
        return {"prediction": f"{hg}-{ag}", "alternatives": alts[:4],
                "based_on": f"Home avg {form.get('home',{}).get('avg_goals_for',0):.1f} | Away avg {form.get('away',{}).get('avg_goals_for',0):.1f}"}

    def _confidence(self, odds, form, h2h):
        score = 0; factors = []
        x2 = odds.get("1x2", {})
        if x2:
            mp = max(v.get("implied_prob",0) for v in x2.values())
            if mp > 60: score += 2; factors.append("Clear favorite")
            elif mp > 45: score += 1; factors.append("Moderate favorite")
        hf, af = form.get("home",{}), form.get("away",{})
        if hf.get("played",0) >= 5 and af.get("played",0) >= 5:
            score += 1; factors.append("Sufficient form data")
        if abs(hf.get("win_rate",50) - af.get("win_rate",50)) > 30:
            score += 1; factors.append("Clear form divergence")
        if h2h: score += 1; factors.append("H2H data available")
        stars = min(5, max(1, score))
        return {"stars": stars, "rating": "★"*stars + "☆"*(5-stars), "factors": factors}

# ============================================================
# REPORT GENERATOR
# ============================================================

def generate_report(pred):
    lines = []
    mi = pred.get("match_info", {})
    preds = pred.get("predictions", {})
    conf = pred.get("confidence", {})
    form = pred.get("form", {})
    h2h = pred.get("h2h", [])
    trends = pred.get("trends", [])
    status = pred.get("status", "")

    lines.append("=" * 55)
    lines.append("  SDRM PREDICTION SYSTEM v2")
    lines.append("=" * 55)
    lines.append("")
    lines.append(f"  {mi.get('home_team','?')}  vs  {mi.get('away_team','?')}")
    lines.append(f"  {mi.get('competition','?')}")
    lines.append(f"  Kick-off: {mi.get('start_time','?')}")
    if status and status != "Unknown":
        lines.append(f"  Status: {status}")
    lines.append("")
    lines.append("-" * 55)

    # 1X2
    p = preds.get("1x2", {})
    lines.append("  📊 MATCH OUTCOME (1X2)")
    lines.append(f"  ➤ Prediction: {p.get('prediction','N/A')}")
    for k, v in p.get("probabilities",{}).items():
        bar = "█" * int(v/5) + "░" * (20 - int(v/5))
        lines.append(f"     {k:>10}: {bar} {v}%")
    lines.append(f"  Level: {p.get('level','N/A')} | Margin: {p.get('margin',0)}%")
    lines.append("")

    # O/U
    p = preds.get("over_under", {})
    lines.append("  ⚽ OVER/UNDER 2.5 GOALS")
    lines.append(f"  ➤ Prediction: {p.get('prediction','N/A')}")
    for k, v in p.get("probabilities",{}).items():
        bar = "█" * int(v/5) + "░" * (20 - int(v/5))
        lines.append(f"     {k:>10}: {bar} {v}%")
    lines.append(f"  Avg Total Goals: {p.get('avg_total_goals','?')}")
    lines.append("")

    # BTTS
    p = preds.get("btts", {})
    lines.append("  🥅 BOTH TEAMS TO SCORE")
    lines.append(f"  ➤ Prediction: {p.get('prediction','N/A')}")
    for k, v in p.get("probabilities",{}).items():
        bar = "█" * int(v/5) + "░" * (20 - int(v/5))
        lines.append(f"     {k:>10}: {bar} {v}%")
    lines.append("")

    # Score
    p = preds.get("score", {})
    lines.append("  🎯 EXACT SCORE PREDICTION")
    lines.append(f"  ➤ Prediction: {p.get('prediction','N/A')}")
    lines.append(f"  Alternatives: {', '.join(p.get('alternatives',[]))}")
    lines.append(f"  Based on: {p.get('based_on','')}")
    lines.append("")

    # Confidence
    lines.append("-" * 55)
    lines.append(f"  CONFIDENCE: {conf.get('rating','N/A')}")
    for f in conf.get("factors",[]):
        lines.append(f"    ✓ {f}")
    lines.append("")

    # Form
    lines.append("-" * 55)
    lines.append("  📈 RECENT FORM (Last 10)")
    for side in ["home", "away"]:
        f = form.get(side, {})
        team = mi.get(f"{side}_team", side.title())
        lines.append(f"  {team}: {f.get('form_string','N/A')} ({f.get('played',0)}P {f.get('wins',0)}W {f.get('draws',0)}D {f.get('losses',0)}L)")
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
            lines.append(f"    • {t['text']} ({int(t.get('pct',0)*100)}%)")
        lines.append("")

    lines.append("=" * 55)
    return "\n".join(lines)

# ============================================================
# MAIN CLI
# ============================================================

def run_prediction(game_id):
    """Run full prediction for a game ID."""
    game_data = fetch_game_info(game_id)
    if "error" in game_data:
        print(f"\n  ❌ Error: {game_data['error']}")
        return

    lines_data = fetch_betting_lines(game_id)
    props_data = fetch_propositions(game_id)
    trends_data = fetch_trends()
    news_data = fetch_news(game_id)

    analyzer = MatchAnalyzer(game_data, lines_data, props_data, trends_data, news_data)
    engine = PredictionEngine(analyzer)
    pred = engine.predict()

    print(generate_report(pred))

def interactive_menu():
    """Interactive menu for custom selection."""
    browser = GameBrowser()

    while True:
        print("\n" + "=" * 55)
        print("  SDRM PREDICTION SYSTEM v2")
        print("=" * 55)
        print("  1. 📅 Browse by Date")
        print("  2. 🏆 Browse by League")
        print("  3. ⚽ Search by Team")
        print("  4. 🔥 Featured / Upcoming Games")
        print("  5. 🎯 Direct Game ID Prediction")
        print("  0. Exit")
        print("-" * 55)

        choice = input("  Select option: ").strip()

        if choice == "0":
            print("\n  Goodbye! ⚽\n")
            break

        elif choice == "1":
            # Browse by Date
            print("\n  📅 DATE SELECTION")
            print("  1. Today")
            print("  2. Tomorrow")
            print("  3. Custom date (DD/MM/YYYY)")
            print("  4. Date range (DD/MM/YYYY - DD/MM/YYYY)")
            dc = input("  Select: ").strip()

            browser = GameBrowser()
            if dc == "1":
                d = datetime.now().strftime("%d/%m/%Y")
                browser.load_by_date(d)
                title = f"Games on {d}"
            elif dc == "2":
                d = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
                browser.load_by_date(d)
                title = f"Games on {d}"
            elif dc == "3":
                d = input("  Enter date (DD/MM/YYYY): ").strip()
                browser.load_by_date(d)
                title = f"Games on {d}"
            elif dc == "4":
                s = input("  Start date (DD/MM/YYYY): ").strip()
                e = input("  End date (DD/MM/YYYY): ").strip()
                browser.load_by_date_range(s, e)
                title = f"Games {s} to {e}"
            else:
                continue

            browser.display_games(browser.all_games, title)

            if browser.all_games:
                gid = input("\n  Enter Game ID for prediction (or Enter to go back): ").strip()
                if gid.isdigit():
                    run_prediction(int(gid))

        elif choice == "2":
            # Browse by League
            print("\n  🏆 LEAGUE SELECTION")
            print("  Popular leagues:")
            for i, (lid, lname) in enumerate(POPULAR_COMPS.items(), 1):
                print(f"    {i:>2}. {lname} (ID: {lid})")
            print(f"    {len(POPULAR_COMPS)+1:>2}. Custom search")

            lc = input("\n  Select number or type league name: ").strip()

            browser = GameBrowser()
            browser.load_featured()

            if lc.isdigit() and 1 <= int(lc) <= len(POPULAR_COMPS):
                lid = list(POPULAR_COMPS.keys())[int(lc)-1]
                games = browser.filter_by_league(POPULAR_COMPS[lid])
                browser.display_games(games, POPULAR_COMPS[lid])
            elif lc == str(len(POPULAR_COMPS)+1):
                kw = input("  Enter league keyword: ").strip()
                games = browser.filter_by_league(kw)
                browser.display_games(games, f"League: {kw}")
            else:
                games = browser.filter_by_league(lc)
                browser.display_games(games, f"League: {lc}")

            if games:
                gid = input("\n  Enter Game ID for prediction (or Enter to go back): ").strip()
                if gid.isdigit():
                    run_prediction(int(gid))

        elif choice == "3":
            # Search by Team
            print("\n  ⚽ TEAM SEARCH")
            team = input("  Enter team name: ").strip()
            if not team:
                continue

            browser = GameBrowser()
            browser.load_featured()

            # Also try to load recent games
            today = datetime.now()
            for i in range(-7, 8):
                d = (today + timedelta(days=i)).strftime("%d/%m/%Y")
                browser.load_by_date(d)

            games = browser.filter_by_team(team)
            browser.display_games(games, f"Team: {team}")

            if games:
                gid = input("\n  Enter Game ID for prediction (or Enter to go back): ").strip()
                if gid.isdigit():
                    run_prediction(int(gid))

        elif choice == "4":
            # Featured games
            browser = GameBrowser()
            browser.load_featured()
            browser.display_games(browser.all_games, "FEATURED / UPCOMING")

            if browser.all_games:
                gid = input("\n  Enter Game ID for prediction (or Enter to go back): ").strip()
                if gid.isdigit():
                    run_prediction(int(gid))

        elif choice == "5":
            # Direct game ID
            gid = input("\n  Enter Game ID: ").strip()
            if gid.isdigit():
                run_prediction(int(gid))

def main():
    if len(sys.argv) > 1:
        # Direct mode: python3 sdrm.py <gameId>
        game_id = int(sys.argv[1])
        run_prediction(game_id)
    else:
        # Interactive mode
        interactive_menu()

if __name__ == "__main__":
    main()
