#!/usr/bin/env python3
"""
SDRM Enhanced Prediction Engine
Uses 21+ betting markets, H2H, form splits, odds movement, and more
"""

import json
import urllib.request
from datetime import datetime

BASE_URL = "https://webws.365scores.com/web"
LOGO_BASE = "https://imagecache.365scores.com/image/upload/f_auto,w_100,h_100,c_limit/v2/Competitors"
PARAMS = "appTypeId=5&langId=1&timezoneName=Asia%2FRangoon&userCountryId=50"
BOOKMAKER_ID = 16

def fetch_json(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SDRM/4.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

def team_logo(tid):
    return f"{LOGO_BASE}/{tid}.png" if tid else ""

# ============================================================
# DATA EXTRACTION
# ============================================================

def extract_all_odds(lines_data):
    """Extract all 21+ betting markets with odds movement."""
    odds = {}
    for l in lines_data.get("lines", []):
        lt = l.get("lineType", {})
        lt_id = lt.get("id")
        lt_name = lt.get("name", "")
        io = l.get("internalOption", "")
        io_val = l.get("internalOptionValue", "")

        market_key = f"{lt_id}_{io_val}".rstrip("_")
        options = {}
        for o in l.get("options", []):
            name = o.get("name", "")
            rate = o.get("rate", {}).get("decimal", 0)
            orig = o.get("originalRate", {}).get("decimal", 0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            orig_prob = round(100 / orig, 1) if orig > 0 else prob
            movement = round(prob - orig_prob, 1) if orig else 0
            options[name] = {
                "odds": rate, "orig_odds": orig,
                "prob": prob, "orig_prob": orig_prob,
                "movement": movement,  # positive = more likely
                "trend": o.get("trend", 0)
            }

        odds[market_key] = {
            "id": lt_id, "name": lt_name,
            "internal": io, "value": io_val,
            "options": options
        }
    return odds

def extract_form_split(games, team_id):
    """Split form into home/away."""
    home_form = []; away_form = []
    gf = ga = 0; scored = 0; clean = 0; total = 0

    for g in games[:15]:
        hc = g.get("homeCompetitor", {})
        ac = g.get("awayCompetitor", {})
        sc = g.get("scores", [0, 0])
        hs = int(sc[0]) if len(sc) > 0 else 0
        as_ = int(sc[1]) if len(sc) > 1 else 0
        is_home = hc.get("id") == team_id
        tg = hs if is_home else as_
        og = as_ if is_home else hs

        if total < 10:
            gf += tg; ga += og; total += 1
            if tg > 0: scored += 1
            if og == 0: clean += 1

        result = "W" if tg > og else ("D" if tg == og else "L")
        if is_home:
            home_form.append(result)
        else:
            away_form.append(result)

    all_form = []
    for g in games[:10]:
        hc = g.get("homeCompetitor", {})
        sc = g.get("scores", [0, 0])
        hs = int(sc[0]); as_ = int(sc[1])
        is_home = hc.get("id") == team_id
        tg = hs if is_home else as_
        og = as_ if is_home else hs
        all_form.append("W" if tg > og else ("D" if tg == og else "L"))

    w = all_form.count("W"); d = all_form.count("D"); l = all_form.count("L")
    p = w + d + l

    return {
        "overall": "".join(all_form),
        "home": "".join(home_form[:10]),
        "away": "".join(away_form[:10]),
        "played": p, "wins": w, "draws": d, "losses": l,
        "gf": gf, "ga": ga,
        "avg_gf": round(gf / p, 2) if p else 0,
        "avg_ga": round(ga / p, 2) if p else 0,
        "wr": round(w / p * 100, 1) if p else 0,
        "scored_pct": round(scored / total * 100) if total else 0,
        "cs_pct": round(clean / total * 100) if total else 0,
        "home_wr": round(home_form.count("W") / len(home_form) * 100, 1) if home_form else 50,
        "away_wr": round(away_form.count("W") / len(away_form) * 100, 1) if away_form else 50,
    }

def extract_h2h(h2h_games, home_id, away_id):
    """Extract head-to-head history."""
    results = []
    home_wins = draws = away_wins = 0
    total_goals = 0

    for g in h2h_games[:10]:
        hc = g.get("homeCompetitor", {})
        ac = g.get("awayCompetitor", {})
        sc = g.get("scores", [0, 0])
        hs = int(sc[0]) if len(sc) > 0 else 0
        as_ = int(sc[1]) if len(sc) > 1 else 0
        total_goals += hs + as_

        h_name = hc.get("name", "?")
        a_name = ac.get("name", "?")
        h_id = hc.get("id")

        if hs > as_:
            if h_id == home_id: home_wins += 1
            else: away_wins += 1
        elif hs == as_:
            draws += 1
        else:
            if h_id == home_id: away_wins += 1
            else: home_wins += 1

        results.append({
            "home": h_name, "away": a_name,
            "score": f"{hs}-{as_}",
            "comp": g.get("competitionDisplayName", "?")
        })

    total = len(results)
    return {
        "games": results,
        "home_wins": home_wins, "draws": draws, "away_wins": away_wins,
        "total": total,
        "avg_goals": round(total_goals / total, 2) if total else 2.5,
        "home_dominance": round(home_wins / total * 100) if total else 33
    }

# ============================================================
# ENHANCED PREDICTION ENGINE
# ============================================================

def predict_match(game_id):
    """Full enhanced prediction."""
    # Fetch all data
    h2h_data = fetch_json(f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true")
    if "error" in h2h_data: return {"error": h2h_data["error"]}
    game = h2h_data.get("game", {})
    if not game: return {"error": "Game not found"}

    lines_data = fetch_json(f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}")
    trends_data = fetch_json(f"{BASE_URL}/trends/?{PARAMS}&sportType=1&date={datetime.now().strftime('%d/%m/%Y')}&isTop=true&topBookmaker={BOOKMAKER_ID}")

    home = game.get("homeCompetitor", {})
    away = game.get("awayCompetitor", {})
    hid, aid = home.get("id"), away.get("id")

    # Extract all data
    all_odds = extract_all_odds(lines_data)
    home_form = extract_form_split(home.get("recentGames", []), hid)
    away_form = extract_form_split(away.get("recentGames", []), aid)
    h2h = extract_h2h(game.get("h2hGames", []), hid, aid)

    # Match info
    mi = {
        "id": game_id, "comp": game.get("competitionDisplayName", "?"),
        "time": game.get("startTime", "?"), "status": game.get("statusText", "?"),
        "home": home.get("name", "?"), "away": away.get("name", "?"),
        "home_long": home.get("longName", ""), "away_long": away.get("longName", ""),
        "home_logo": team_logo(hid), "away_logo": team_logo(aid),
        "home_color": home.get("color", "#333"), "away_color": away.get("color", "#333"),
        "win_desc": game.get("winDescription", ""),
        "stage": game.get("stageName", ""), "round": game.get("roundName", ""),
    }

    # ============================================================
    # PREDICTION ALGORITHM - Multi-factor weighted
    # ============================================================

    # Factor 1: 1X2 Odds (weight: 25%)
    m1x2 = all_odds.get("1_", {})
    odds_home = m1x2.get("options", {}).get("1", {}).get("prob", 33)
    odds_draw = m1x2.get("options", {}).get("X", {}).get("prob", 33)
    odds_away = m1x2.get("options", {}).get("2", {}).get("prob", 33)

    # Factor 2: Asian Handicap (weight: 15%) - more accurate than 1X2
    ah_minus = all_odds.get("11_-0.25", {}).get("options", {})
    ah_plus = all_odds.get("11_0.25", {}).get("options", {})
    ah_home_prob = ah_minus.get("Home", {}).get("prob", 50) if ah_minus else 50
    ah_away_prob = ah_plus.get("Away", {}).get("prob", 50) if ah_plus else 50

    # Factor 3: Draw No Bet (weight: 10%)
    dnb = all_odds.get("15_", {}).get("options", {})
    dnb_home = dnb.get("Home", {}).get("prob", 50) if dnb else 50
    dnb_away = dnb.get("Away", {}).get("prob", 50) if dnb else 50

    # Factor 4: Form (weight: 20%)
    form_home_score = home_form["wr"] * 0.6 + home_form["home_wr"] * 0.4  # Blend overall + home-specific
    form_away_score = away_form["wr"] * 0.6 + away_form["away_wr"] * 0.4

    # Factor 5: H2H (weight: 10%)
    h2h_home = h2h["home_dominance"]
    h2h_away = 100 - h2h_home - (h2h["draws"] / h2h["total"] * 100 if h2h["total"] else 0)

    # Factor 6: Clean Sheet (weight: 5%)
    cs_home_yes = all_odds.get("144_", {}).get("options", {}).get("Yes", {}).get("prob", 25)
    cs_away_yes = all_odds.get("145_", {}).get("options", {}).get("Yes", {}).get("prob", 25)

    # Factor 7: First To Score (weight: 5%)
    fts = all_odds.get("7_", {}).get("options", {})
    fts_home = fts.get("Home", {}).get("prob", 33) if fts else 33
    fts_away = fts.get("Away", {}).get("prob", 33) if fts else 33

    # Factor 8: Odds Movement (weight: 10%)
    move_home = m1x2.get("options", {}).get("1", {}).get("movement", 0)
    move_away = m1x2.get("options", {}).get("2", {}).get("movement", 0)

    # WEIGHTED CALCULATION
    W_ODDS = 0.25; W_AH = 0.15; W_DNB = 0.10; W_FORM = 0.20
    W_H2H = 0.10; W_CS = 0.05; W_FTS = 0.05; W_MOVE = 0.10

    # Normalize form scores to percentage
    total_form = form_home_score + form_away_score
    if total_form > 0:
        form_home_pct = form_home_score / total_form * 100
        form_away_pct = form_away_score / total_form * 100
    else:
        form_home_pct = form_away_pct = 50

    # Normalize H2H
    h2h_total = h2h_home + h2h_away
    if h2h_total > 0:
        h2h_home_pct = h2h_home / h2h_total * 100
        h2h_away_pct = h2h_away / h2h_total * 100
    else:
        h2h_home_pct = h2h_away_pct = 50

    # Normalize DNB
    dnb_total = dnb_home + dnb_away
    dnb_home_pct = dnb_home / dnb_total * 100 if dnb_total else 50
    dnb_away_pct = dnb_away / dnb_total * 100 if dnb_total else 50

    # Normalize AH
    ah_total = ah_home_prob + ah_away_prob
    ah_home_pct = ah_home_prob / ah_total * 100 if ah_total else 50
    ah_away_pct = ah_away_prob / ah_total * 100 if ah_total else 50

    # Normalize FTS
    fts_total = fts_home + fts_away
    fts_home_pct = fts_home / fts_total * 100 if fts_total else 50
    fts_away_pct = fts_away / fts_total * 100 if fts_total else 50

    # Odds movement bonus (positive = more likely)
    move_home_adj = 50 + move_home * 2  # amplify movement
    move_away_adj = 50 + move_away * 2

    # Final weighted score
    home_score = (
        odds_home * W_ODDS +
        ah_home_pct * W_AH +
        dnb_home_pct * W_DNB +
        form_home_pct * W_FORM +
        h2h_home_pct * W_H2H +
        (100 - cs_away_yes) * W_CS +  # If away can't keep clean sheet, home benefits
        fts_home_pct * W_FTS +
        move_home_adj * W_MOVE
    )
    away_score = (
        odds_away * W_ODDS +
        ah_away_pct * W_AH +
        dnb_away_pct * W_DNB +
        form_away_pct * W_FORM +
        h2h_away_pct * W_H2H +
        (100 - cs_home_yes) * W_CS +
        fts_away_pct * W_FTS +
        move_away_adj * W_MOVE
    )

    # Draw factor: use odds + H2H draw rate + form similarity
    draw_base = odds_draw
    h2h_draw_pct = h2h["draws"] / h2h["total"] * 100 if h2h["total"] else 25
    form_similar = 100 - abs(form_home_pct - form_away_pct)  # Similar form = higher draw chance
    draw_score = draw_base * 0.6 + h2h_draw_pct * 0.2 + form_similar * 0.2

    # Normalize to 100%
    total = home_score + draw_score + away_score
    home_pct = round(home_score / total * 100, 1)
    draw_pct = round(draw_score / total * 100, 1)
    away_pct = round(away_score / total * 100, 1)

    # Confidence margin
    probs = {"Home Win": home_pct, "Draw": draw_pct, "Away Win": away_pct}
    sorted_probs = sorted(probs.values(), reverse=True)
    margin = round(sorted_probs[0] - sorted_probs[1], 1)
    pred_1x2 = max(probs, key=probs.get)
    level = "HIGH" if margin > 15 else "MEDIUM" if margin > 8 else "LOW"

    # ---- OVER/UNDER ----
    ou25 = all_odds.get("3_2.5", {}).get("options", {})
    ou15 = all_odds.get("3_1.5", {}).get("options", {})
    ou35 = all_odds.get("3_3.5", {}).get("options", {})

    ou25_over = ou25.get("Over", {}).get("prob", 50) if ou25 else 50
    ou25_under = ou25.get("Under", {}).get("prob", 50) if ou25 else 50

    # H2H goals
    h2h_avg = h2h["avg_goals"]

    # Form goals
    form_avg = (home_form["avg_gf"] + home_form["avg_ga"] + away_form["avg_gf"] + away_form["avg_ga"]) / 2

    # First half goals tendency
    h1_05 = all_odds.get("9_0.5", {}).get("options", {})
    h1_over05 = h1_05.get("Over", {}).get("prob", 65) if h1_05 else 65

    # Blend
    ou_over_pct = ou25_over * 0.5 + (50 + (form_avg - 2.5) * 15) * 0.25 + (50 + (h2h_avg - 2.5) * 10) * 0.15 + h1_over05 * 0.1
    ou_under_pct = 100 - ou_over_pct
    pred_ou = "Over 2.5" if ou_over_pct > ou_under_pct else "Under 2.5"

    # ---- BTTS ----
    btts = all_odds.get("12_", {}).get("options", {})
    btts_yes = btts.get("Yes", {}).get("prob", 50) if btts else 50
    btts_no = btts.get("No", {}).get("prob", 50) if btts else 50

    # Adjust with scored percentage
    both_score_pct = (home_form["scored_pct"] + away_form["scored_pct"]) / 2
    btts_adj_yes = btts_yes * 0.6 + both_score_pct * 0.4
    btts_adj_no = 100 - btts_adj_yes
    pred_btts = "Yes" if btts_adj_yes > btts_adj_no else "No"

    # ---- CLEAN SHEET ----
    cs_home = round(100 - cs_away_yes, 1) if cs_away_yes else 50  # Home keeps CS = Away doesn't score
    cs_away = round(100 - cs_home_yes, 1) if cs_home_yes else 50

    # ---- FIRST HALF ----
    h1_15 = all_odds.get("9_1.5", {}).get("options", {})
    h1_over15 = h1_15.get("Over", {}).get("prob", 35) if h1_15 else 35
    h1_result = all_odds.get("5_", {}).get("options", {})
    h1_home = h1_result.get("1", {}).get("prob", 33) if h1_result else 33
    h1_draw = h1_result.get("X", {}).get("prob", 40) if h1_result else 40
    h1_away = h1_result.get("2", {}).get("prob", 33) if h1_result else 33

    # ---- CORNERS ----
    corners = all_odds.get("137_8.5", {}).get("options", {})
    corner_over = corners.get("Over", {}).get("prob", 50) if corners else 50
    corner_under = corners.get("Under", {}).get("prob", 50) if corners else 50

    # ---- CARDS ----
    cards = all_odds.get("141_3.5", {}).get("options", {})
    card_over = cards.get("Over", {}).get("prob", 50) if cards else 50
    red_card = all_odds.get("142_", {}).get("options", {})
    red_yes = red_card.get("Yes", {}).get("prob", 15) if red_card else 15

    # ---- SCORE PREDICTION ----
    # Use expected goals from multiple sources
    home_xg = home_form["avg_gf"] * 0.4 + (100 - cs_away_yes) / 100 * 2.5 * 0.3 + fts_home / 100 * 2 * 0.3
    away_xg = away_form["avg_gf"] * 0.4 + (100 - cs_home_yes) / 100 * 2.5 * 0.3 + fts_away / 100 * 2 * 0.3

    # Adjust with H2H
    home_xg = home_xg * 0.7 + (h2h_avg * home_pct / 100) * 0.3
    away_xg = away_xg * 0.7 + (h2h_avg * away_pct / 100) * 0.3

    home_goals = max(0, round(home_xg))
    away_goals = max(0, round(away_xg))
    if home_goals == 0 and away_goals == 0:
        home_goals = 1

    alts = []
    for h in range(max(0, home_goals - 1), home_goals + 2):
        for a in range(max(0, away_goals - 1), away_goals + 2):
            if (h, a) != (home_goals, away_goals):
                alts.append(f"{h}-{a}")

    # ---- CONFIDENCE ----
    conf_score = 0; conf_factors = []
    if margin > 15: conf_score += 2; conf_factors.append("Strong odds favorite")
    elif margin > 8: conf_score += 1; conf_factors.append("Moderate favorite")

    if home_form["played"] >= 5 and away_form["played"] >= 5:
        conf_score += 1; conf_factors.append("Sufficient form data (10+ games)")

    if h2h["total"] >= 3:
        conf_score += 1; conf_factors.append(f"H2H history ({h2h['total']} games)")

    # Check if multiple markets agree
    markets_agree = 0
    if (pred_1x2 == "Home Win" and ah_home_pct > 50 and dnb_home_pct > 50): markets_agree += 1
    if (pred_1x2 == "Away Win" and ah_away_pct > 50 and dnb_away_pct > 50): markets_agree += 1
    if markets_agree > 0:
        conf_score += 1; conf_factors.append("Multiple markets agree")

    # Odds movement consistency
    if pred_1x2 == "Home Win" and move_home < -1: conf_score += 1; conf_factors.append("Odds moving towards home")
    if pred_1x2 == "Away Win" and move_away < -1: conf_score += 1; conf_factors.append("Odds moving towards away")

    # Home/Away form split
    if pred_1x2 == "Home Win" and home_form["home_wr"] > 60:
        conf_factors.append(f"Strong home form ({home_form['home_wr']}% WR)")
    if pred_1x2 == "Away Win" and away_form["away_wr"] > 60:
        conf_factors.append(f"Strong away form ({away_form['away_wr']}% WR)")

    stars = min(5, max(1, conf_score))

    # Trends
    trends = []
    for t in trends_data.get("trends", []):
        cids = t.get("competitorIds", [])
        if hid in cids or aid in cids:
            trends.append({"text": t.get("text", ""), "pct": int(t.get("percentage", 0) * 100)})

    return {
        "mi": mi, "status": mi["status"],
        "pred_1x2": {"pred": pred_1x2, "probs": probs, "margin": margin, "level": level},
        "pred_ou": {"pred": pred_ou, "probs": {"Over 2.5": round(ou_over_pct, 1), "Under 2.5": round(ou_under_pct, 1)}, "avg": round(form_avg, 2), "h2h_avg": h2h_avg},
        "pred_btts": {"pred": pred_btts, "probs": {"Yes": round(btts_adj_yes, 1), "No": round(btts_adj_no, 1)}},
        "pred_score": {"pred": f"{home_goals}-{away_goals}", "alts": alts[:4], "home_xg": round(home_xg, 2), "away_xg": round(away_xg, 2)},
        "conf": {"stars": stars, "rating": "★" * stars + "☆" * (5 - stars), "factors": conf_factors},
        "home_form": home_form, "away_form": away_form,
        "h2h": h2h,
        "trends": trends,
        # Advanced markets
        "clean_sheet": {"home": cs_home, "away": cs_away},
        "first_half": {"home": round(h1_home, 1), "draw": round(h1_draw, 1), "away": round(h1_away, 1), "over15": round(h1_over15, 1)},
        "corners": {"over": round(corner_over, 1), "under": round(corner_under, 1)},
        "cards": {"over35": round(card_over, 1), "red_card": round(red_yes, 1)},
        "first_to_score": {"home": round(fts_home, 1), "away": round(fts_away, 1)},
        # All odds for display
        "all_odds": {k: {"name": v["name"], "options": v["options"]} for k, v in all_odds.items()},
        # Factor breakdown
        "factors": {
            "odds": {"home": round(odds_home, 1), "draw": round(odds_draw, 1), "away": round(odds_away, 1)},
            "asian_handicap": {"home": round(ah_home_pct, 1), "away": round(ah_away_pct, 1)},
            "dnb": {"home": round(dnb_home_pct, 1), "away": round(dnb_away_pct, 1)},
            "form": {"home": round(form_home_pct, 1), "away": round(form_away_pct, 1)},
            "h2h": {"home": round(h2h_home_pct, 1), "away": round(h2h_away_pct, 1)},
            "movement": {"home": move_home, "away": move_away}
        }
    }

if __name__ == "__main__":
    import sys
    gid = int(sys.argv[1]) if len(sys.argv) > 1 else 4733214
    result = predict_match(gid)
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        mi = result["mi"]
        p1 = result["pred_1x2"]
        ou = result["pred_ou"]
        btts = result["pred_btts"]
        sc = result["pred_score"]
        conf = result["conf"]
        hf = result["home_form"]
        af = result["away_form"]
        h2h = result["h2h"]

        print(f"\n{'='*60}")
        print(f"  SDRM ENHANCED PREDICTION")
        print(f"{'='*60}")
        print(f"  {mi['home']} vs {mi['away']}")
        print(f"  {mi['comp']}")
        print(f"  {mi['time']} | {mi['status']}")
        if mi['win_desc']: print(f"  {mi['win_desc']}")
        print(f"{'='*60}")

        print(f"\n  1X2: {p1['pred']} ({p1['level']}, margin {p1['margin']}%)")
        for k, v in p1['probs'].items():
            bar = '█' * int(v / 5) + '░' * (20 - int(v / 5))
            print(f"    {k:>10}: {bar} {v}%")

        print(f"\n  O/U 2.5: {ou['pred']}")
        print(f"    Form avg: {ou['avg']} | H2H avg: {ou['h2h_avg']}")

        print(f"\n  BTTS: {btts['pred']}")
        print(f"    Home scored%: {hf['scored_pct']}% | Away scored%: {af['scored_pct']}%")

        print(f"\n  Score: {sc['pred']} (xG: {sc['home_xg']}-{sc['away_xg']})")
        print(f"    Alt: {', '.join(sc['alts'])}")

        print(f"\n  Confidence: {conf['rating']}")
        for f in conf['factors']:
            print(f"    ✓ {f}")

        print(f"\n  H2H: {h2h['home_wins']}W-{h2h['draws']}D-{h2h['away_wins']}L ({h2h['total']} games, avg {h2h['avg_goals']} goals)")

        print(f"\n  Form Split:")
        print(f"    {mi['home']}: Overall {hf['overall']} | Home {hf['home']} | WR:{hf['wr']}%")
        print(f"    {mi['away']}: Overall {af['overall']} | Away {af['away']} | WR:{af['wr']}%")

        print(f"\n  Advanced Markets:")
        print(f"    Clean Sheet: Home {result['clean_sheet']['home']}% | Away {result['clean_sheet']['away']}%")
        print(f"    1st Half: Home {result['first_half']['home']}% | Draw {result['first_half']['draw']}% | Away {result['first_half']['away']}%")
        print(f"    1st Half O/U 1.5: Over {result['first_half']['over15']}%")
        print(f"    Corners O/U 8.5: Over {result['corners']['over']}%")
        print(f"    Cards O/U 3.5: Over {result['cards']['over35']}%")
        print(f"    Red Card: {result['cards']['red_card']}%")
        print(f"    First to Score: Home {result['first_to_score']['home']}% | Away {result['first_to_score']['away']}%")

        print(f"\n  Factor Breakdown:")
        fac = result['factors']
        print(f"    Odds:      Home {fac['odds']['home']}% | Draw {fac['odds']['draw']}% | Away {fac['odds']['away']}%")
        print(f"    AH:        Home {fac['asian_handicap']['home']}% | Away {fac['asian_handicap']['away']}%")
        print(f"    DNB:       Home {fac['dnb']['home']}% | Away {fac['dnb']['away']}%")
        print(f"    Form:      Home {fac['form']['home']}% | Away {fac['form']['away']}%")
        print(f"    H2H:       Home {fac['h2h']['home']}% | Away {fac['h2h']['away']}%")
        print(f"    Movement:  Home {fac['movement']['home']:+.1f} | Away {fac['movement']['away']:+.1f}")

        print(f"{'='*60}")
