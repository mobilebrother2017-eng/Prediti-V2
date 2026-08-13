#!/usr/bin/env python3
"""
SDRM Research Engine v5
- Research Verdict: Deep multi-source analysis
- Research Confidence: Data quality & consistency score
- Haugen Game Theory: Strategic game-theoretic analysis
"""

import json
import urllib.request
from datetime import datetime

BASE_URL = "https://webws.365scores.com/web"
PARAMS = "appTypeId=5&langId=1&timezoneName=Asia%2FRangoon&userCountryId=50"
BOOKMAKER_ID = 16

def fetch_json(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SDRM/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}


# ============================================================
# 1. RESEARCH VERDICT
# ============================================================

def research_verdict(game_id):
    """
    Deep research analysis combining ALL data sources.
    Returns: verdict, reasoning chain, key factors, contrarian view.
    """
    h2h_data = fetch_json(f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true")
    if "error" in h2h_data: return {"error": h2h_data["error"]}
    game = h2h_data.get("game", {})
    if not game: return {"error": "Game not found"}

    lines_data = fetch_json(f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}")
    home = game.get("homeCompetitor", {})
    away = game.get("awayCompetitor", {})
    hid, aid = home.get("id"), away.get("id")

    # === SOURCE 1: Market Consensus ===
    market_verdict = analyze_market_consensus(lines_data)

    # === SOURCE 2: Form Analysis ===
    form_verdict = analyze_form_deep(home, away, hid, aid)

    # === SOURCE 3: H2H Intelligence ===
    h2h_verdict = analyze_h2h_deep(game.get("h2hGames", []), hid, aid)

    # === SOURCE 4: Odds Movement Intelligence ===
    movement_verdict = analyze_odds_movement(lines_data)

    # === SOURCE 5: Strategic Positioning ===
    strategic_verdict = analyze_strategic(game, home, away)

    # === SYNTHESIZE ===
    verdict = synthesize_verdict(market_verdict, form_verdict, h2h_verdict, movement_verdict, strategic_verdict)

    return {
        "verdict": verdict["prediction"],
        "confidence": verdict["confidence"],
        "reasoning": verdict["reasoning"],
        "key_factors": verdict["key_factors"],
        "contrarian": verdict["contrarian"],
        "sources": {
            "market": market_verdict,
            "form": form_verdict,
            "h2h": h2h_verdict,
            "movement": movement_verdict,
            "strategic": strategic_verdict
        }
    }


def analyze_market_consensus(lines_data):
    """Analyze all 21+ markets for consensus."""
    signals = {"home": 0, "draw": 0, "away": 0}
    total_weight = 0

    for l in lines_data.get("lines", []):
        lt_id = l.get("lineType", {}).get("id")
        opts = l.get("options", [])

        # Weight different markets
        weight = 1.0
        if lt_id == 1: weight = 3.0  # 1X2
        elif lt_id == 11: weight = 2.5  # Asian Handicap
        elif lt_id == 15: weight = 2.0  # Draw No Bet
        elif lt_id == 14: weight = 1.5  # Double Chance
        elif lt_id == 7: weight = 1.5  # First to Score
        elif lt_id == 5: weight = 1.0  # 1st Half
        else: weight = 0.5

        if lt_id == 1:  # 1X2
            for o in opts:
                name = o.get("name", "")
                rate = o.get("rate", {}).get("decimal", 1)
                prob = 100 / rate if rate > 0 else 33
                if name == "1": signals["home"] += prob * weight
                elif name == "X": signals["draw"] += prob * weight
                elif name == "2": signals["away"] += prob * weight
                total_weight += prob * weight

        elif lt_id == 11:  # Asian Handicap
            for o in opts:
                name = o.get("name", "")
                rate = o.get("rate", {}).get("decimal", 1)
                prob = 100 / rate if rate > 0 else 50
                io_val = l.get("internalOptionValue", "")
                if "Home" in name:
                    if "-" in str(io_val): signals["home"] += prob * weight
                    else: signals["home"] += prob * weight
                elif "Away" in name:
                    if "-" in str(io_val): signals["away"] += prob * weight
                    else: signals["away"] += prob * weight
                total_weight += prob * weight

        elif lt_id == 15:  # Draw No Bet
            for o in opts:
                name = o.get("name", "")
                rate = o.get("rate", {}).get("decimal", 1)
                prob = 100 / rate if rate > 0 else 50
                if name == "Home": signals["home"] += prob * weight
                elif name == "Away": signals["away"] += prob * weight
                total_weight += prob * weight

    if total_weight > 0:
        for k in signals:
            signals[k] = round(signals[k] / total_weight * 100, 1)

    best = max(signals, key=signals.get)
    margin = sorted(signals.values(), reverse=True)[0] - sorted(signals.values(), reverse=True)[1]

    return {
        "prediction": best,
        "signals": signals,
        "margin": round(margin, 1),
        "strength": "STRONG" if margin > 15 else "MODERATE" if margin > 8 else "WEAK"
    }


def analyze_form_deep(home, away, hid, aid):
    """Deep form analysis with weighted recent games."""
    def weighted_form(games, team_id):
        if not games: return {"score": 50, "trend": "NEUTRAL", "momentum": 0}
        total_weight = 0; weighted_score = 0; recent_results = []
        for i, g in enumerate(games[:10]):
            weight = 1.0 - (i * 0.08)  # Recent games weighted more
            hc = g.get("homeCompetitor", {})
            sc = g.get("scores", [0, 0])
            hs = int(sc[0]); as_ = int(sc[1])
            is_home = hc.get("id") == team_id
            tg = hs if is_home else as_
            og = as_ if is_home else hs
            if tg > og: result = 3  # Win
            elif tg == og: result = 1  # Draw
            else: result = 0  # Loss
            weighted_score += result * weight
            total_weight += weight
            recent_results.append(result)

        score = weighted_score / total_weight * 33.3 if total_weight else 50

        # Momentum: last 3 vs previous 3
        recent_3 = sum(recent_results[:3]) / 3 * 33.3 if len(recent_results) >= 3 else 50
        prev_3 = sum(recent_results[3:6]) / 3 * 33.3 if len(recent_results) >= 6 else 50
        momentum = recent_3 - prev_3

        if momentum > 15: trend = "RISING"
        elif momentum < -15: trend = "FALLING"
        else: trend = "STABLE"

        return {"score": round(score, 1), "trend": trend, "momentum": round(momentum, 1)}

    home_wf = weighted_form(home.get("recentGames", []), hid)
    away_wf = weighted_form(away.get("recentGames", []), aid)

    total = home_wf["score"] + away_wf["score"]
    home_pct = round(home_wf["score"] / total * 100, 1) if total else 50
    away_pct = 100 - home_pct

    if home_pct > away_pct + 10: pred = "home"
    elif away_pct > home_pct + 10: pred = "away"
    else: pred = "neutral"

    return {
        "prediction": pred,
        "home_score": home_wf["score"],
        "away_score": away_wf["score"],
        "home_trend": home_wf["trend"],
        "away_trend": away_wf["trend"],
        "home_momentum": home_wf["momentum"],
        "away_momentum": away_wf["momentum"],
        "home_pct": home_pct,
        "away_pct": away_pct
    }


def analyze_h2h_deep(h2h_games, hid, aid):
    """Deep H2H analysis with pattern detection."""
    if not h2h_games: return {"prediction": "neutral", "patterns": [], "dominance": "BALANCED"}

    results = []
    home_goals = []; away_goals = []

    for g in h2h_games[:10]:
        hc = g.get("homeCompetitor", {})
        sc = g.get("scores", [0, 0])
        hs = int(sc[0]); as_ = int(sc[1])
        is_home_team = hc.get("id") == hid
        results.append({"home": hs, "away": as_, "is_home_team": is_home_team})
        if is_home_team:
            home_goals.append(hs); away_goals.append(as_)
        else:
            home_goals.append(as_); away_goals.append(hs)

    # Win rates
    home_wins = sum(1 for r in results if (r["home"] > r["away"] and r["is_home_team"]) or (r["away"] > r["home"] and not r["is_home_team"]))
    draws = sum(1 for r in results if r["home"] == r["away"])
    away_wins = len(results) - home_wins - draws

    # Patterns
    patterns = []
    if home_wins > away_wins + 2: patterns.append("Home team dominates H2H")
    if away_wins > home_wins + 2: patterns.append("Away team dominates H2H")
    if draws >= 3: patterns.append("High draw tendency in H2H")

    avg_total = sum(home_goals) + sum(away_goals)
    avg_total = avg_total / len(results) if results else 2.5
    if avg_total > 3: patterns.append("High-scoring H2H")
    if avg_total < 1.5: patterns.append("Low-scoring H2H")

    # Dominance
    if home_wins > away_wins + 1: dominance = "HOME"
    elif away_wins > home_wins + 1: dominance = "AWAY"
    else: dominance = "BALANCED"

    pred = "home" if dominance == "HOME" else ("away" if dominance == "AWAY" else "neutral")

    return {
        "prediction": pred,
        "home_wins": home_wins, "draws": draws, "away_wins": away_wins,
        "total": len(results),
        "avg_goals": round(avg_total, 2),
        "patterns": patterns,
        "dominance": dominance
    }


def analyze_odds_movement(lines_data):
    """Analyze odds movement for sharp money signals."""
    signals = {"home": 0, "away": 0, "total_movement": 0}
    sharp_signals = []

    for l in lines_data.get("lines", []):
        lt_id = l.get("lineType", {}).get("id")
        opts = l.get("options", [])

        for o in opts:
            rate = o.get("rate", {}).get("decimal", 0)
            orig = o.get("originalRate", {}).get("decimal", 0)
            if not orig or not rate: continue

            prob = 100 / rate
            orig_prob = 100 / orig
            movement = prob - orig_prob
            abs_move = abs(movement)

            signals["total_movement"] += abs_move

            # Sharp money detection: significant movement
            if abs_move > 2:
                name = o.get("name", "")
                if lt_id == 1:  # 1X2
                    if name == "1": signals["home"] += movement
                    elif name == "2": signals["away"] += movement
                elif lt_id == 11:  # AH
                    if "Home" in name: signals["home"] += movement
                    elif "Away" in name: signals["away"] += movement
                elif lt_id == 15:  # DNB
                    if name == "Home": signals["home"] += movement
                    elif name == "Away": signals["away"] += movement

                if abs_move > 3:
                    sharp_signals.append({
                        "market": l.get("lineType", {}).get("name", "?"),
                        "option": name,
                        "movement": round(movement, 1),
                        "direction": "towards" if movement > 0 else "away"
                    })

    # Determine signal
    if signals["home"] > 2 and signals["away"] < -1:
        pred = "home"
        reason = "Sharp money flowing towards home"
    elif signals["away"] > 2 and signals["home"] < -1:
        pred = "away"
        reason = "Sharp money flowing towards away"
    elif signals["total_movement"] < 2:
        pred = "stable"
        reason = "Market is stable, no significant movement"
    else:
        pred = "mixed"
        reason = "Mixed signals from market movement"

    return {
        "prediction": pred,
        "home_signal": round(signals["home"], 1),
        "away_signal": round(signals["away"], 1),
        "total_movement": round(signals["total_movement"], 1),
        "sharp_signals": sharp_signals,
        "reason": reason
    }


def analyze_strategic(game, home, away):
    """Strategic analysis: competition context, motivation, etc."""
    factors = []
    comp = game.get("competitionDisplayName", "")
    stage = game.get("stageName", "")
    status = game.get("statusText", "")

    # Competition importance
    importance = "MEDIUM"
    if "Champions League" in comp or "Super Cup" in comp or "Final" in stage:
        importance = "HIGH"
        factors.append("High-stakes competition")
    elif "Friendly" in comp:
        importance = "LOW"
        factors.append("Friendly match - reduced intensity")

    # Motivation analysis
    home_motivation = "NORMAL"
    away_motivation = "NORMAL"

    # Check if one team is defending champion
    if "winDescription" in str(game):
        wd = game.get("winDescription", "")
        if home.get("name", "") in wd:
            factors.append(f"{home.get('name')} defending title")
            home_motivation = "HIGH"
        elif away.get("name", "") in wd:
            factors.append(f"{away.get('name')} defending title")
            away_motivation = "HIGH"

    return {
        "importance": importance,
        "factors": factors,
        "home_motivation": home_motivation,
        "away_motivation": away_motivation
    }


def synthesize_verdict(market, form, h2h, movement, strategic):
    """Synthesize all sources into final verdict."""
    scores = {"home": 0, "draw": 0, "away": 0}
    reasoning = []
    key_factors = []

    # Market consensus (weight: 35%)
    if market["prediction"] == "home":
        scores["home"] += 35 * (market["margin"] / 20)
        reasoning.append(f"Market consensus favors home ({market['signals']['home']}%)")
    elif market["prediction"] == "away":
        scores["away"] += 35 * (market["margin"] / 20)
        reasoning.append(f"Market consensus favors away ({market['signals']['away']}%)")
    else:
        scores["draw"] += 15
        reasoning.append("Market is split, no clear favorite")

    # Form (weight: 25%)
    if form["prediction"] == "home":
        scores["home"] += 25
        reasoning.append(f"Form analysis: Home ({form['home_pct']}%) > Away ({form['away_pct']}%)")
        if form["home_trend"] == "RISING": key_factors.append("Home team rising form")
    elif form["prediction"] == "away":
        scores["away"] += 25
        reasoning.append(f"Form analysis: Away ({form['away_pct']}%) > Home ({form['home_pct']}%)")
        if form["away_trend"] == "RISING": key_factors.append("Away team rising form")

    # H2H (weight: 20%)
    if h2h["prediction"] == "home":
        scores["home"] += 20
        reasoning.append(f"H2H: Home dominates ({h2h['home_wins']}W-{h2h['draws']}D-{h2h['away_wins']}L)")
    elif h2h["prediction"] == "away":
        scores["away"] += 20
        reasoning.append(f"H2H: Away dominates ({h2h['home_wins']}W-{h2h['draws']}D-{h2h['away_wins']}L)")
    else:
        scores["draw"] += 10
        reasoning.append(f"H2H: Balanced ({h2h['home_wins']}W-{h2h['draws']}D-{h2h['away_wins']}L)")

    if h2h["patterns"]:
        for p in h2h["patterns"]: key_factors.append(p)

    # Movement (weight: 15%)
    if movement["prediction"] == "home":
        scores["home"] += 15
        reasoning.append(f"Sharp money towards home (signal: {movement['home_signal']:+.1f})")
        key_factors.append("Sharp money supporting home")
    elif movement["prediction"] == "away":
        scores["away"] += 15
        reasoning.append(f"Sharp money towards away (signal: {movement['away_signal']:+.1f})")
        key_factors.append("Sharp money supporting away")
    elif movement["prediction"] == "stable":
        reasoning.append("Market stable, no sharp signals")

    # Strategic (weight: 5%)
    if strategic["importance"] == "HIGH":
        reasoning.append("High-stakes match - expect competitive intensity")
    if strategic["factors"]:
        for f in strategic["factors"]: key_factors.append(f)

    # Final verdict
    total = scores["home"] + scores["draw"] + scores["away"]
    if total > 0:
        for k in scores: scores[k] = round(scores[k] / total * 100, 1)

    pred = max(scores, key=scores.get)
    sorted_scores = sorted(scores.values(), reverse=True)
    margin = sorted_scores[0] - sorted_scores[1]

    # Confidence
    if margin > 25: confidence = "VERY HIGH"
    elif margin > 15: confidence = "HIGH"
    elif margin > 10: confidence = "MEDIUM"
    elif margin > 5: confidence = "LOW"
    else: confidence = "VERY LOW"

    # Contrarian view
    contrarian = None
    if movement["prediction"] in ["home", "away"] and movement["prediction"] != pred:
        contrarian = f"Contrarian: Market moving towards {movement['prediction']} despite {pred} being favored"

    pred_label = {"home": "Home Win", "draw": "Draw", "away": "Away Win"}[pred]

    return {
        "prediction": pred_label,
        "scores": scores,
        "margin": round(margin, 1),
        "confidence": confidence,
        "reasoning": reasoning,
        "key_factors": key_factors,
        "contrarian": contrarian
    }


# ============================================================
# 2. RESEARCH CONFIDENCE
# ============================================================

def research_confidence(game_id):
    """
    Calculate research confidence based on:
    - Data completeness
    - Source consistency
    - Sample size
    - Market efficiency
    """
    h2h_data = fetch_json(f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true")
    if "error" in h2h_data: return {"error": h2h_data["error"]}
    game = h2h_data.get("game", {})
    if not game: return {"error": "Game not found"}

    lines_data = fetch_json(f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}")
    home = game.get("homeCompetitor", {})
    away = game.get("awayCompetitor", {})

    scores = {}
    details = {}

    # 1. Data Completeness (0-100)
    completeness = 0
    if game.get("homeCompetitor", {}).get("recentGames"): completeness += 20
    if game.get("awayCompetitor", {}).get("recentGames"): completeness += 20
    if game.get("h2hGames"): completeness += 20
    if lines_data.get("lines"): completeness += 20
    if game.get("hasLineups"): completeness += 20
    scores["completeness"] = completeness
    details["completeness"] = f"{completeness}% data available"

    # 2. Sample Size (0-100)
    home_games = len(home.get("recentGames", []))
    away_games = len(away.get("recentGames", []))
    h2h_games = len(game.get("h2hGames", []))
    sample = min(100, (home_games + away_games + h2h_games) * 3)
    scores["sample_size"] = sample
    details["sample_size"] = f"{home_games + away_games + h2h_games} total data points"

    # 3. Source Consistency (0-100)
    # Check if multiple markets agree
    consistency = 50  # Base
    lines = lines_data.get("lines", [])
    market_signals = []
    for l in lines:
        lt_id = l.get("lineType", {}).get("id")
        if lt_id in [1, 11, 15]:  # 1X2, AH, DNB
            for o in l.get("options", []):
                rate = o.get("rate", {}).get("decimal", 1)
                prob = 100 / rate if rate > 0 else 33
                if prob > 55: market_signals.append(o.get("name", ""))

    if len(set(market_signals)) == 1: consistency = 90  # All agree
    elif len(set(market_signals)) <= 2: consistency = 70
    scores["consistency"] = consistency
    details["consistency"] = f"{'High' if consistency > 70 else 'Medium' if consistency > 50 else 'Low'} agreement across markets"

    # 4. Market Efficiency (0-100)
    # Check odds movement - stable = efficient
    total_movement = 0
    for l in lines:
        for o in l.get("options", []):
            rate = o.get("rate", {}).get("decimal", 0)
            orig = o.get("originalRate", {}).get("decimal", 0)
            if orig and rate:
                total_movement += abs(100/rate - 100/orig)

    efficiency = max(0, 100 - total_movement * 2)
    scores["efficiency"] = round(efficiency, 1)
    details["efficiency"] = f"{'Stable' if efficiency > 70 else 'Moderate' if efficiency > 40 else 'Volatile'} market"

    # Overall confidence
    overall = round(sum(scores.values()) / len(scores), 1)
    if overall > 80: level = "VERY HIGH"
    elif overall > 65: level = "HIGH"
    elif overall > 50: level = "MEDIUM"
    elif overall > 35: level = "LOW"
    else: level = "VERY LOW"

    stars = min(5, max(1, int(overall / 20) + 1))

    return {
        "overall": overall,
        "level": level,
        "stars": stars,
        "rating": "★" * stars + "☆" * (5 - stars),
        "scores": scores,
        "details": details
    }


# ============================================================
# 3. HAUGEN GAME THEORY
# ============================================================

def haugen_game_theory(game_id):
    """
    Haugen Game Theory Analysis:
    - Models match as strategic game between two teams
    - Calculates optimal strategies (Attack vs Defense)
    - Nash Equilibrium for expected outcome
    - Expected Value (EV) for betting decisions
    - Risk-adjusted recommendations
    """
    h2h_data = fetch_json(f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true")
    if "error" in h2h_data: return {"error": h2h_data["error"]}
    game = h2h_data.get("game", {})
    if not game: return {"error": "Game not found"}

    lines_data = fetch_json(f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}")
    home = game.get("homeCompetitor", {})
    away = game.get("awayCompetitor", {})
    hid, aid = home.get("id"), away.get("id")

    # Get form data
    def get_team_stats(games, team_id):
        gf = ga = w = d = l = 0; total = 0
        for g in games[:10]:
            hc = g.get("homeCompetitor", {})
            sc = g.get("scores", [0, 0])
            hs = int(sc[0]); as_ = int(sc[1])
            is_home = hc.get("id") == team_id
            tg = hs if is_home else as_
            og = as_ if is_home else hs
            gf += tg; ga += og; total += 1
            if tg > og: w += 1
            elif tg == og: d += 1
            else: l += 1
        return {
            "avg_gf": round(gf/total, 2) if total else 1.3,
            "avg_ga": round(ga/total, 2) if total else 1.3,
            "win_rate": round(w/total, 2) if total else 0.33,
            "draw_rate": round(d/total, 2) if total else 0.33,
            "loss_rate": round(l/total, 2) if total else 0.33
        }

    home_stats = get_team_stats(home.get("recentGames", []), hid)
    away_stats = get_team_stats(away.get("recentGames", []), aid)

    # === GAME THEORY MATRIX ===
    # Strategies: Attack (A) or Defend (D)
    # Payoff matrix based on expected goals

    # Attack vs Defense payoff
    home_attack_vs_away_defend = home_stats["avg_gf"] * 1.2  # Home attacking, away defending
    home_attack_vs_away_attack = home_stats["avg_gf"] * 0.8 - away_stats["avg_gf"] * 0.3  # Both attack
    home_defend_vs_away_attack = -away_stats["avg_gf"] * 0.6 + home_stats["avg_gf"] * 0.4  # Home defend, away attack
    home_defend_vs_away_defend = 0  # Both defend = low scoring

    # Payoff matrix (Home perspective)
    payoff_matrix = {
        "home_attack": {
            "away_attack": round(home_attack_vs_away_attack, 2),
            "away_defend": round(home_attack_vs_away_defend, 2)
        },
        "home_defend": {
            "away_attack": round(home_defend_vs_away_attack, 2),
            "away_defend": round(home_defend_vs_away_defend, 2)
        }
    }

    # === NASH EQUILIBRIUM ===
    # Find optimal mixed strategy
    home_attack_ev = (payoff_matrix["home_attack"]["away_attack"] + payoff_matrix["home_attack"]["away_defend"]) / 2
    home_defend_ev = (payoff_matrix["home_defend"]["away_attack"] + payoff_matrix["home_defend"]["away_defend"]) / 2

    if home_attack_ev > home_defend_ev:
        home_optimal = "ATTACK"
        home_optimal_pct = round(min(80, 50 + (home_attack_ev - home_defend_ev) * 10), 1)
    else:
        home_optimal = "DEFEND"
        home_optimal_pct = round(min(80, 50 + (home_defend_ev - home_attack_ev) * 10), 1)

    away_attack_ev = (-payoff_matrix["home_attack"]["away_attack"] + -payoff_matrix["home_defend"]["away_attack"]) / 2
    away_defend_ev = (-payoff_matrix["home_attack"]["away_defend"] + -payoff_matrix["home_defend"]["away_defend"]) / 2

    if away_attack_ev > away_defend_ev:
        away_optimal = "ATTACK"
        away_optimal_pct = round(min(80, 50 + (away_attack_ev - away_defend_ev) * 10), 1)
    else:
        away_optimal = "DEFEND"
        away_optimal_pct = round(min(80, 50 + (away_defend_ev - away_attack_ev) * 10), 1)

    # === EXPECTED VALUE (EV) ANALYSIS ===
    # Calculate EV for each betting outcome
    ev_analysis = {}
    for l in lines_data.get("lines", []):
        lt_id = l.get("lineType", {}).get("id")
        if lt_id == 1:  # 1X2
            for o in l.get("options", []):
                name = o.get("name", "")
                rate = o.get("rate", {}).get("decimal", 1)
                # Estimate true probability based on game theory
                if name == "1":
                    true_prob = home_stats["win_rate"] * 0.6 + 0.15  # Home advantage
                elif name == "X":
                    true_prob = (home_stats["draw_rate"] + away_stats["draw_rate"]) / 2
                else:
                    true_prob = away_stats["win_rate"] * 0.6 + 0.05

                ev = round((true_prob * rate - 1) * 100, 1)
                ev_analysis[name] = {
                    "odds": rate,
                    "implied_prob": round(100/rate, 1),
                    "true_prob": round(true_prob * 100, 1),
                    "ev": ev,
                    "value": "POSITIVE" if ev > 5 else ("NEGATIVE" if ev < -5 else "NEUTRAL")
                }

    # === RISK-ADJUSTED RECOMMENDATION ===
    # Kelly Criterion for optimal bet sizing
    kelly_bets = {}
    for name, data in ev_analysis.items():
        if data["ev"] > 0:
            kelly = round((data["true_prob"] * data["odds"] - 1) / (data["odds"] - 1) * 100, 1)
            kelly_bets[name] = {
                "kelly_pct": min(kelly, 10),  # Cap at 10%
                "recommended": kelly > 2,
                "confidence": "HIGH" if kelly > 5 else "MEDIUM" if kelly > 2 else "LOW"
            }

    # === STRATEGIC PREDICTION ===
    # Game theory suggests optimal play leads to...
    expected_goals_home = home_stats["avg_gf"] * (0.6 if home_optimal == "ATTACK" else 0.4)
    expected_goals_away = away_stats["avg_gf"] * (0.6 if away_optimal == "ATTACK" else 0.4)

    if expected_goals_home > expected_goals_away + 0.3:
        pred = "Home Win"
    elif expected_goals_away > expected_goals_home + 0.3:
        pred = "Away Win"
    else:
        pred = "Draw"

    total_expected = expected_goals_home + expected_goals_away
    ou_pred = "Over 2.5" if total_expected > 2.5 else "Under 2.5"

    return {
        "prediction": pred,
        "ou_pred": ou_pred,
        "expected_goals": {"home": round(expected_goals_home, 2), "away": round(expected_goals_away, 2)},
        "nash_equilibrium": {
            "home_strategy": home_optimal,
            "home_strength": home_optimal_pct,
            "away_strategy": away_optimal,
            "away_strength": away_optimal_pct
        },
        "payoff_matrix": payoff_matrix,
        "ev_analysis": ev_analysis,
        "kelly_bets": kelly_bets,
        "strategic_insight": generate_strategic_insight(home_optimal, away_optimal, home_stats, away_stats)
    }


def generate_strategic_insight(home_strat, away_strat, home_stats, away_stats):
    """Generate human-readable strategic insight."""
    insights = []

    if home_strat == "ATTACK" and away_strat == "ATTACK":
        insights.append("Open, attacking game expected - high goal potential")
        insights.append("Both teams prefer to attack - expect end-to-end action")
    elif home_strat == "ATTACK" and away_strat == "DEFEND":
        insights.append("Home pressing, away counter-attacking setup")
        insights.append("Home dominance expected but away dangerous on break")
    elif home_strat == "DEFEND" and away_strat == "ATTACK":
        insights.append("Away pressing, home sitting deep")
        insights.append("Counter-attacking opportunity for home")
    else:
        insights.append("Cagey, defensive affair expected")
        insights.append("Low-scoring game likely")

    if home_stats["avg_gf"] > 2:
        insights.append(f"Home prolific scorers ({home_stats['avg_gf']} goals/game)")
    if away_stats["avg_gf"] > 2:
        insights.append(f"Away prolific scorers ({away_stats['avg_gf']} goals/game)")

    return insights


if __name__ == "__main__":
    import sys
    gid = int(sys.argv[1]) if len(sys.argv) > 1 else 4733214

    print("\n" + "=" * 60)
    print("  SDRM RESEARCH ENGINE")
    print("=" * 60)

    # Research Verdict
    print("\n📊 RESEARCH VERDICT")
    print("-" * 40)
    rv = research_verdict(gid)
    if "error" not in rv:
        print(f"  Verdict: {rv['verdict']}")
        print(f"  Confidence: {rv['confidence']}")
        print(f"  Margin: {rv['verdict']} by {rv.get('sources', {}).get('market', {}).get('margin', 0)}%")
        print(f"\n  Reasoning:")
        for r in rv["reasoning"]: print(f"    • {r}")
        print(f"\n  Key Factors:")
        for f in rv["key_factors"]: print(f"    ⚡ {f}")
        if rv["contrarian"]:
            print(f"\n  ⚠️ Contrarian: {rv['contrarian']}")
        print(f"\n  Source Breakdown:")
        for src, data in rv["sources"].items():
            print(f"    {src}: {data.get('prediction', '?')}")

    # Research Confidence
    print("\n📈 RESEARCH CONFIDENCE")
    print("-" * 40)
    rc = research_confidence(gid)
    if "error" not in rc:
        print(f"  Overall: {rc['overall']}% ({rc['level']})")
        print(f"  Rating: {rc['rating']}")
        for k, v in rc["scores"].items():
            print(f"    {k}: {v}% - {rc['details'][k]}")

    # Haugen Game Theory
    print("\n🎮 HAUGEN GAME THEORY")
    print("-" * 40)
    hg = haugen_game_theory(gid)
    if "error" not in hg:
        print(f"  Prediction: {hg['prediction']}")
        print(f"  O/U: {hg['ou_pred']}")
        print(f"  xG: {hg['expected_goals']['home']} - {hg['expected_goals']['away']}")
        print(f"\n  Nash Equilibrium:")
        ne = hg["nash_equilibrium"]
        print(f"    Home: {ne['home_strategy']} ({ne['home_strength']}%)")
        print(f"    Away: {ne['away_strategy']} ({ne['away_strength']}%)")
        print(f"\n  Strategic Insights:")
        for i in hg["strategic_insight"]: print(f"    💡 {i}")
        print(f"\n  EV Analysis:")
        for name, data in hg["ev_analysis"].items():
            print(f"    {name}: Odds {data['odds']} | True {data['true_prob']}% | EV {data['ev']:+.1f}% | {data['value']}")
        print(f"\n  Kelly Criterion:")
        for name, data in hg["kelly_bets"].items():
            print(f"    {name}: {data['kelly_pct']}% | {'✅' if data['recommended'] else '❌'} | {data['confidence']}")

    print("\n" + "=" * 60)
