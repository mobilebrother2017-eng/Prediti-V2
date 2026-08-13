#!/usr/bin/env python3
"""
SDRM Prediction System v5 - Multi-Sport, League Filter, Enhanced UI
"""

import json
import http.server
import urllib.request
import urllib.parse
import os
from datetime import datetime, timedelta
from research_engine import research_verdict, research_confidence, haugen_game_theory

BASE_URL = "https://webws.365scores.com/web"
LOGO_BASE = "https://imagecache.365scores.com/image/upload/f_auto,w_100,h_100,c_limit/v2/Competitors"
PARAMS = "appTypeId=5&langId=1&timezoneName=Asia%2FRangoon&userCountryId=50"
BOOKMAKER_ID = 16
PORT = int(os.environ.get("PORT", 8080))

SPORTS = {
    1: {"name": "Football", "icon": "⚽", "color": "#22c55e"},
    2: {"name": "Basketball", "icon": "🏀", "color": "#f97316"},
    3: {"name": "Tennis", "icon": "🎾", "color": "#eab308"},
    4: {"name": "Hockey", "icon": "🏒", "color": "#3b82f6"},
    5: {"name": "Handball", "icon": "🤾", "color": "#8b5cf6"},
    6: {"name": "Volleyball", "icon": "🏐", "color": "#ec4899"},
    7: {"name": "Baseball", "icon": "⚾", "color": "#ef4444"},
    8: {"name": "A.Football", "icon": "🏈", "color": "#6366f1"},
    9: {"name": "Rugby", "icon": "🏉", "color": "#14b8a6"},
}

def team_logo(tid):
    return f"{LOGO_BASE}/{tid}.png" if tid else ""

def fetch_json(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SDRM/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

def fetch_sport_games(sport_id, count=50):
    return fetch_json(f"{BASE_URL}/games/featured/?{PARAMS}&sports={sport_id}&showOdds=true&numberOfGames={count}&context=1&topBookmaker={BOOKMAKER_ID}")

def fetch_games_date(date_str, sport_id=1):
    return fetch_json(f"{BASE_URL}/games/?{PARAMS}&startDate={date_str}&endDate={date_str}&sports={sport_id}")

def fetch_game_h2h(game_id):
    return fetch_json(f"{BASE_URL}/games/h2h/?{PARAMS}&gameId={game_id}&topBookmaker={BOOKMAKER_ID}&addMainOdds=true")

def fetch_lines(game_id):
    return fetch_json(f"{BASE_URL}/bets/lines/?{PARAMS}&games={game_id}")

def fetch_propositions(game_id):
    return fetch_json(f"{BASE_URL}/bets/proposition/?{PARAMS}&gameId={game_id}&topBookmakerId={BOOKMAKER_ID}")

def fetch_trends():
    today = datetime.now().strftime("%d/%m/%Y")
    return fetch_json(f"{BASE_URL}/trends/?{PARAMS}&sportType=1&date={today}&isTop=true&topBookmaker={BOOKMAKER_ID}")

def parse_games_data(data, sport_id=1):
    games = []
    countries = {c["id"]: c.get("name", "?") for c in data.get("countries", [])}
    comp_map = {}
    for comp in data.get("competitions", []):
        comp_map[comp["id"]] = {
            "name": comp.get("name", "?"),
            "country": countries.get(comp.get("countryId"), "?"),
            "sport_id": comp.get("sportId", sport_id)
        }
    for comp in data.get("competitions", []):
        cn = comp.get("name", "?")
        country = countries.get(comp.get("countryId"), "?")
        for g in comp.get("games", []):
            home = g.get("homeCompetitor", {})
            away = g.get("awayCompetitor", {})
            sc = g.get("scores", [])
            score = f"{int(sc[0])}-{int(sc[1])}" if len(sc) >= 2 else ""
            hid, aid = home.get("id"), away.get("id")
            games.append({
                "id": g.get("id"), "comp": cn, "country": country,
                "comp_id": comp.get("id"),
                "sport_id": comp.get("sportId", sport_id),
                "home": home.get("name", "?"), "away": away.get("name", "?"),
                "home_id": hid, "away_id": aid,
                "home_logo": team_logo(hid), "away_logo": team_logo(aid),
                "home_long": home.get("longName", home.get("name", "?")),
                "away_long": away.get("longName", away.get("name", "?")),
                "home_color": home.get("color", "#333"), "away_color": away.get("color", "#333"),
                "time": g.get("startTime", "?"), "status": g.get("statusText", "?"),
                "score": score, "has_lineups": g.get("hasLineups", False),
                "lineups_status": g.get("lineupsStatusText", "")
            })
    for g in data.get("games", []):
        if not any(x["id"] == g.get("id") for x in games):
            home = g.get("homeCompetitor", {})
            away = g.get("awayCompetitor", {})
            sc = g.get("scores", [])
            score = f"{int(sc[0])}-{int(sc[1])}" if len(sc) >= 2 else ""
            hid, aid = home.get("id"), away.get("id")
            games.append({
                "id": g.get("id"), "comp": g.get("competitionDisplayName", "?"), "country": "",
                "comp_id": g.get("competitionId", 0),
                "sport_id": g.get("sportId", sport_id),
                "home": home.get("name", "?"), "away": away.get("name", "?"),
                "home_id": hid, "away_id": aid,
                "home_logo": team_logo(hid), "away_logo": team_logo(aid),
                "home_long": home.get("longName", home.get("name", "?")),
                "away_long": away.get("longName", away.get("name", "?")),
                "home_color": home.get("color", "#333"), "away_color": away.get("color", "#333"),
                "time": g.get("startTime", "?"), "status": g.get("statusText", "?"),
                "score": score, "has_lineups": g.get("hasLineups", False),
                "lineups_status": g.get("lineupsStatusText", "")
            })
    return games

def extract_form(games, team_id):
    if not games:
        return {"played":0,"wins":0,"draws":0,"losses":0,"gf":0,"ga":0,"avg_gf":0,"avg_ga":0,"form":"N/A","wr":0,"scored_pct":0,"cs_pct":0,"home":"","away":"","home_wr":0,"away_wr":0}
    w=d=l=gf=ga=scored=clean=0; fc=[]; home_f=[]; away_f=[]
    for g in games[:15]:
        hc=g.get("homeCompetitor",{})
        sc=g.get("scores",[0,0])
        hs=int(sc[0]) if len(sc)>0 else 0
        as_=int(sc[1]) if len(sc)>1 else 0
        is_h=hc.get("id")==team_id
        tg=hs if is_h else as_; og=as_ if is_h else hs
        result="W" if tg>og else ("D" if tg==og else "L")
        if is_h: home_f.append(result)
        else: away_f.append(result)
        if len(fc)<10:
            gf+=tg; ga+=og; fc.append(result)
            if tg>0: scored+=1
            if og==0: clean+=1
    p=len(fc)
    w=fc.count("W"); d=fc.count("D"); l=fc.count("L")
    return {"played":p,"wins":w,"draws":d,"losses":l,"gf":gf,"ga":ga,
            "avg_gf":round(gf/p,2) if p else 0,"avg_ga":round(ga/p,2) if p else 0,
            "form":"".join(fc),"wr":round(w/p*100,1) if p else 0,
            "scored_pct":round(scored/p*100) if p else 0,"cs_pct":round(clean/p*100) if p else 0,
            "home":"".join(home_f[:10]),"away":"".join(away_f[:10]),
            "home_wr":round(home_f.count("W")/len(home_f)*100,1) if home_f else 50,
            "away_wr":round(away_f.count("W")/len(away_f)*100,1) if away_f else 50}

def extract_h2h(h2h_games, home_id, away_id):
    results=[]; hw=dr=aw=0; tg=0
    for g in h2h_games[:10]:
        hc=g.get("homeCompetitor",{}); ac=g.get("awayCompetitor",{})
        sc=g.get("scores",[0,0]); hs=int(sc[0]); as_=int(sc[1]); tg+=hs+as_
        if hs>as_:
            if hc.get("id")==home_id: hw+=1
            else: aw+=1
        elif hs==as_: dr+=1
        else:
            if hc.get("id")==home_id: aw+=1
            else: hw+=1
        results.append({"home":hc.get("name","?"),"away":ac.get("name","?"),"score":f"{hs}-{as_}","comp":g.get("competitionDisplayName","?")})
    t=len(results)
    return {"games":results,"home_wins":hw,"draws":dr,"away_wins":aw,"total":t,"avg_goals":round(tg/t,2) if t else 2.5,"home_dom":round(hw/t*100) if t else 33}

def extract_lineup(game_id):
    prop_data = fetch_propositions(game_id)
    if "error" in prop_data: return {"home": [], "away": []}
    athletes = {a['id']: a for a in prop_data.get('athletes', [])}
    home_players = []; away_players = []
    for prop in prop_data.get('propositionBets', []):
        for section in prop.get('sections', []):
            comp_id = section.get('competitorId')
            for row in section.get('rows', []):
                ath_id = row.get('athleteId')
                ath = athletes.get(ath_id, {})
                player = {
                    "id": ath_id, "name": ath.get('name', '?'),
                    "position": row.get('secondaryName', '?'),
                    "short": ath.get('shortName', '?')
                }
                if comp_id and not any(p['id'] == ath_id for p in (home_players if len(home_players) < 15 else away_players)):
                    if len(home_players) < 15 and any(g.get('homeCompetitor',{}).get('id') == comp_id for g in []):
                        home_players.append(player)
                    else:
                        away_players.append(player)
    return {"home": home_players, "away": away_players}

def extract_all_odds(lines_data):
    odds = {}
    for l in lines_data.get("lines", []):
        lt = l.get("lineType", {})
        lt_id = lt.get("id")
        io_val = l.get("internalOptionValue", "")
        market_key = f"{lt_id}_{io_val}".rstrip("_")
        options = {}
        for o in l.get("options", []):
            name = o.get("name", "")
            rate = o.get("rate", {}).get("decimal", 0)
            orig = o.get("originalRate", {}).get("decimal", 0)
            prob = round(100 / rate, 1) if rate > 0 else 0
            orig_prob = round(100 / orig, 1) if orig > 0 else prob
            options[name] = {"odds": rate, "orig_odds": orig, "prob": prob, "movement": round(prob - orig_prob, 1)}
        odds[market_key] = {"id": lt_id, "name": lt.get("name",""), "value": io_val, "options": options}
    return odds

def predict_football(game_id):
    h2h_data = fetch_game_h2h(game_id)
    if "error" in h2h_data: return {"error": h2h_data["error"]}
    game = h2h_data.get("game", {})
    if not game: return {"error": "Game not found"}
    lines_data = fetch_lines(game_id)
    trends_data = fetch_trends()
    home = game.get("homeCompetitor", {}); away = game.get("awayCompetitor", {})
    hid, aid = home.get("id"), away.get("id")
    all_odds = extract_all_odds(lines_data)
    hf = extract_form(home.get("recentGames", []), hid)
    af = extract_form(away.get("recentGames", []), aid)
    h2h = extract_h2h(game.get("h2hGames", []), hid, aid)
    lineup = extract_lineup(game_id)
    mi = {"id":game_id,"comp":game.get("competitionDisplayName","?"),"time":game.get("startTime","?"),"status":game.get("statusText","?"),
          "home":home.get("name","?"),"away":away.get("name","?"),"home_long":home.get("longName",""),"away_long":away.get("longName",""),
          "home_logo":team_logo(hid),"away_logo":team_logo(aid),"home_color":home.get("color","#333"),"away_color":away.get("color","#333"),
          "win_desc":game.get("winDescription",""),"stage":game.get("stageName",""),"round":game.get("roundName",""),
          "has_lineups":game.get("hasLineups",False),"lineups_status":game.get("lineupsStatusText",""),
          "home_symbolic":home.get("symbolicName",""),"away_symbolic":away.get("symbolicName","")}

    # Odds
    m1x2 = all_odds.get("1_", {}).get("options", {})
    odds_h = m1x2.get("1", {}).get("prob", 33); odds_d = m1x2.get("X", {}).get("prob", 33); odds_a = m1x2.get("2", {}).get("prob", 33)
    ah_m = all_odds.get("11_-0.25", {}).get("options", {}); ah_p = all_odds.get("11_0.25", {}).get("options", {})
    ah_h = ah_m.get("Home", {}).get("prob", 50) if ah_m else 50; ah_a = ah_p.get("Away", {}).get("prob", 50) if ah_p else 50
    dnb = all_odds.get("15_", {}).get("options", {})
    dnb_h = dnb.get("Home", {}).get("prob", 50) if dnb else 50; dnb_a = dnb.get("Away", {}).get("prob", 50) if dnb else 50
    move_h = m1x2.get("1", {}).get("movement", 0); move_a = m1x2.get("2", {}).get("movement", 0)
    fts = all_odds.get("7_", {}).get("options", {})
    fts_h = fts.get("Home", {}).get("prob", 33) if fts else 33; fts_a = fts.get("Away", {}).get("prob", 33) if fts else 33

    # Form
    f_h = hf["wr"]*0.6 + hf["home_wr"]*0.4; f_a = af["wr"]*0.6 + af["away_wr"]*0.4
    f_t = f_h + f_a; f_hp = f_h/f_t*100 if f_t else 50; f_ap = f_a/f_t*100 if f_t else 50

    # H2H
    h2h_t = h2h["home_dom"] + (100 - h2h["home_dom"] - h2h["draws"]/h2h["total"]*100 if h2h["total"] else 0)
    h2h_hp = h2h["home_dom"]; h2h_ap = 100 - h2h_hp - (h2h["draws"]/h2h["total"]*100 if h2h["total"] else 0)

    # Weights
    W={"odds":0.25,"ah":0.15,"dnb":0.10,"form":0.20,"h2h":0.10,"move":0.10,"fts":0.10}
    home_s = odds_h*W["odds"] + ah_h/(ah_h+ah_a)*100*W["ah"] + dnb_h/(dnb_h+dnb_a)*100*W["dnb"] + f_hp*W["form"] + h2h_hp*W["h2h"] + (50+move_h*2)*W["move"] + fts_h/(fts_h+fts_a)*100*W["fts"]
    away_s = odds_a*W["odds"] + ah_a/(ah_h+ah_a)*100*W["ah"] + dnb_a/(dnb_h+dnb_a)*100*W["dnb"] + f_ap*W["form"] + h2h_ap*W["h2h"] + (50+move_a*2)*W["move"] + fts_a/(fts_h+fts_a)*100*W["fts"]
    draw_base = odds_d; h2h_dr = h2h["draws"]/h2h["total"]*100 if h2h["total"] else 25; form_sim = 100 - abs(f_hp - f_ap)
    draw_s = draw_base*0.6 + h2h_dr*0.2 + form_sim*0.2
    t = home_s + draw_s + away_s
    hp = round(home_s/t*100,1); dp = round(draw_s/t*100,1); ap = round(away_s/t*100,1)

    probs = {"Home Win":hp,"Draw":dp,"Away Win":ap}
    sorted_p = sorted(probs.values(), reverse=True)
    margin = round(sorted_p[0] - sorted_p[1], 1)
    pred = max(probs, key=probs.get)
    level = "HIGH" if margin > 15 else "MEDIUM" if margin > 8 else "LOW"

    # O/U
    ou25 = all_odds.get("3_2.5", {}).get("options", {})
    ou_o = ou25.get("Over", {}).get("prob", 50); ou_u = ou25.get("Under", {}).get("prob", 50)
    form_avg = (hf["avg_gf"]+hf["avg_ga"]+af["avg_gf"]+af["avg_ga"])/2
    h2h_avg = h2h["avg_goals"]
    ou_pct = ou_o*0.5 + (50+(form_avg-2.5)*15)*0.25 + (50+(h2h_avg-2.5)*10)*0.15 + 50*0.1
    pred_ou = "Over 2.5" if ou_pct > 50 else "Under 2.5"

    # BTTS
    btts = all_odds.get("12_", {}).get("options", {})
    btts_y = btts.get("Yes", {}).get("prob", 50); btts_n = btts.get("No", {}).get("prob", 50)
    both = (hf["scored_pct"]+af["scored_pct"])/2
    btts_pct = btts_y*0.6 + both*0.4
    pred_btts = "Yes" if btts_pct > 50 else "No"

    # Score
    cs_home = all_odds.get("144_", {}).get("options", {}).get("Yes", {}).get("prob", 25)
    cs_away = all_odds.get("145_", {}).get("options", {}).get("Yes", {}).get("prob", 25)
    home_xg = hf["avg_gf"]*0.4 + (100-cs_away)/100*2.5*0.3 + fts_h/(fts_h+fts_a)*2*0.3
    away_xg = af["avg_gf"]*0.4 + (100-cs_home)/100*2.5*0.3 + fts_a/(fts_h+fts_a)*2*0.3
    home_xg = home_xg*0.7 + (h2h_avg*hp/100)*0.3
    away_xg = away_xg*0.7 + (h2h_avg*ap/100)*0.3
    hg = max(0, round(home_xg)); ag = max(0, round(away_xg))
    if hg==0 and ag==0: hg=1
    alts = [f"{h}-{a}" for h in range(max(0,hg-1),hg+2) for a in range(max(0,ag-1),ag+2) if (h,a)!=(hg,ag)]

    # Advanced markets
    h1 = all_odds.get("5_", {}).get("options", {})
    corners = all_odds.get("137_8.5", {}).get("options", {})
    cards = all_odds.get("141_3.5", {}).get("options", {})
    h1_05 = all_odds.get("9_0.5", {}).get("options", {})

    # Confidence
    cs=0; cf=[]
    if margin>15: cs+=2; cf.append("Strong odds favorite")
    elif margin>8: cs+=1; cf.append("Moderate favorite")
    if hf["played"]>=5 and af["played"]>=5: cs+=1; cf.append("Sufficient form data")
    if h2h["total"]>=3: cs+=1; cf.append(f"H2H history ({h2h['total']} games)")
    if pred=="Home Win" and ah_h>50 and dnb_h>50: cs+=1; cf.append("Multiple markets agree")
    if pred=="Away Win" and ah_a>50 and dnb_a>50: cs+=1; cf.append("Multiple markets agree")
    stars=min(5,max(1,cs))

    trends = [{"text":t.get("text",""),"pct":int(t.get("percentage",0)*100)} for t in trends_data.get("trends",[]) if hid in t.get("competitorIds",[]) or aid in t.get("competitorIds",[])]

    # Research modules
    try: rv = research_verdict(game_id)
    except: rv = {}
    try: rc = research_confidence(game_id)
    except: rc = {}
    try: hg_data = haugen_game_theory(game_id)
    except: hg_data = {}
    return {
        "mi":mi,"status":mi["status"],"sport":"football",
        "pred_1x2":{"pred":pred,"probs":probs,"margin":margin,"level":level},
        "pred_ou":{"pred":pred_ou,"probs":{"Over 2.5":round(ou_pct,1),"Under 2.5":round(100-ou_pct,1)},"avg":round(form_avg,2),"h2h_avg":h2h_avg},
        "pred_btts":{"pred":pred_btts,"probs":{"Yes":round(btts_pct,1),"No":round(100-btts_pct,1)}},
        "pred_score":{"pred":f"{hg}-{ag}","alts":alts[:4],"home_xg":round(home_xg,2),"away_xg":round(away_xg,2)},
        "conf":{"stars":stars,"rating":"★"*stars+"☆"*(5-stars),"factors":cf},
        "home_form":hf,"away_form":af,"h2h":h2h,"trends":trends,"lineup":lineup,
        "clean_sheet":{"home":round(100-cs_away,1) if cs_away else 50,"away":round(100-cs_home,1) if cs_home else 50},
        "first_half":{"home":round(h1.get("1",{}).get("prob",33),1) if h1 else 33,"draw":round(h1.get("X",{}).get("prob",40),1) if h1 else 40,"away":round(h1.get("2",{}).get("prob",33),1) if h1 else 33,"over05":round(h1_05.get("Over",{}).get("prob",65),1) if h1_05 else 65},
        "corners":{"over":round(corners.get("Over",{}).get("prob",50),1) if corners else 50,"under":round(corners.get("Under",{}).get("prob",50),1) if corners else 50},
        "cards":{"over35":round(cards.get("Over",{}).get("prob",50),1) if cards else 50},
        "first_to_score":{"home":round(fts_h,1),"away":round(fts_a,1)},
        "all_odds":{k:{"name":v["name"],"options":v["options"]} for k,v in all_odds.items()},
        "factors":{"odds":{"home":round(odds_h,1),"draw":round(odds_d,1),"away":round(odds_a,1)},"ah":{"home":round(ah_h/(ah_h+ah_a)*100,1) if ah_h+ah_a else 50,"away":round(ah_a/(ah_h+ah_a)*100,1) if ah_h+ah_a else 50},"form":{"home":round(f_hp,1),"away":round(f_ap,1)},"h2h":{"home":round(h2h_hp,1),"away":round(h2h_ap,1)},"movement":{"home":move_h,"away":move_a}},
        "research_verdict": rv if "error" not in rv else {},
        "research_confidence": rc if "error" not in rc else {},
        "haugen_game": hg_data if "error" not in hg_data else {},
    }

def predict_generic(game_id):
    h2h_data = fetch_game_h2h(game_id)
    if "error" in h2h_data: return {"error": h2h_data["error"]}
    game = h2h_data.get("game", {})
    if not game: return {"error": "Game not found"}
    home = game.get("homeCompetitor", {}); away = game.get("awayCompetitor", {})
    hid, aid = home.get("id"), away.get("id")
    hf = extract_form(home.get("recentGames", []), hid)
    af = extract_form(away.get("recentGames", []), aid)
    mi = {"id":game_id,"comp":game.get("competitionDisplayName","?"),"time":game.get("startTime","?"),"status":game.get("statusText","?"),
          "home":home.get("name","?"),"away":away.get("name","?"),"home_long":home.get("longName",""),"away_long":away.get("longName",""),
          "home_logo":team_logo(hid),"away_logo":team_logo(aid),"home_color":home.get("color","#333"),"away_color":away.get("color","#333"),
          "win_desc":game.get("winDescription",""),"stage":game.get("stageName","")}
    t = hf["wr"] + af["wr"]
    hp = round(hf["wr"]/t*100,1) if t else 50
    ap = round(af["wr"]/t*100,1) if t else 50
    pred = "Home Win" if hp > ap else "Away Win"
    margin = abs(hp - ap)
    level = "HIGH" if margin > 15 else "MEDIUM" if margin > 8 else "LOW"
    cs = 0; cf = []
    if hf["played"]>=5 and af["played"]>=5: cs+=1; cf.append("Sufficient form data")
    stars = min(5, max(1, cs))
    return {
        "mi":mi,"status":mi["status"],"sport":"other",
        "pred_1x2":{"pred":pred,"probs":{"Home Win":hp,"Away Win":ap},"margin":round(margin,1),"level":level},
        "conf":{"stars":stars,"rating":"★"*stars+"☆"*(5-stars),"factors":cf},
        "home_form":hf,"away_form":af
    }

# ============================================================
# HTML
# ============================================================

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SDRM Prediction System</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
*{margin:0;padding:0;box-sizing:border-box}
:root{--bg:#0b0f1a;--card:#111827;--card2:#1a2035;--border:#1e293b;--text:#e2e8f0;--muted:#64748b;--accent:#3b82f6;--accent2:#8b5cf6;--green:#22c55e;--red:#ef4444;--yellow:#eab308;--orange:#f97316}
body{font-family:'Inter',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh;line-height:1.5}
.container{max-width:1200px;margin:0 auto;padding:16px}
header{text-align:center;padding:24px 0 16px}
header h1{font-size:1.8em;font-weight:800;background:linear-gradient(135deg,var(--accent),var(--accent2));-webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:-0.5px}
header p{color:var(--muted);font-size:.85em;margin-top:4px}
.sport-tabs{display:flex;gap:6px;margin-bottom:16px;overflow-x:auto;padding-bottom:4px;-webkit-overflow-scrolling:touch}
.sport-tab{padding:8px 16px;background:var(--card);border:1px solid var(--border);border-radius:20px;cursor:pointer;transition:.2s;font-size:.85em;white-space:nowrap;display:flex;align-items:center;gap:6px}
.sport-tab:hover{border-color:var(--accent);background:var(--card2)}
.sport-tab.active{background:linear-gradient(135deg,var(--accent),var(--accent2));border-color:transparent;color:#fff;font-weight:600}
.sport-tab .icon{font-size:1.1em}
.league-bar{display:flex;gap:6px;margin-bottom:16px;flex-wrap:wrap}
.league-chip{padding:6px 14px;background:var(--card);border:1px solid var(--border);border-radius:8px;cursor:pointer;font-size:.8em;transition:.2s}
.league-chip:hover{border-color:var(--accent)}
.league-chip.active{background:var(--accent);border-color:var(--accent);color:#fff}
.filter-row{display:flex;gap:10px;margin-bottom:16px;flex-wrap:wrap;align-items:center}
input[type=date],input[type=text]{background:var(--card);border:1px solid var(--border);color:var(--text);padding:8px 14px;border-radius:8px;font-size:.85em;font-family:inherit}
input:focus{outline:none;border-color:var(--accent)}
.btn{padding:8px 20px;background:linear-gradient(135deg,var(--accent),var(--accent2));border:none;color:#fff;border-radius:8px;cursor:pointer;font-size:.85em;font-weight:600;font-family:inherit;transition:.2s}
.btn:hover{opacity:.85;transform:translateY(-1px)}
.btn-sm{padding:6px 14px;font-size:.8em}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;margin-bottom:12px}
.card:hover{border-color:#2a3a52}
.card h3{font-size:.95em;font-weight:600;margin-bottom:12px;display:flex;align-items:center;gap:8px}
.panel{display:none}.panel.active{display:block}
.game-row{display:flex;align-items:center;padding:10px 14px;border-bottom:1px solid var(--border);cursor:pointer;transition:.15s;gap:10px}
.game-row:hover{background:var(--card2)}
.game-row:last-child{border-bottom:none}
.game-id{color:var(--muted);font-size:.75em;min-width:50px}
.game-comp{color:var(--accent);font-size:.7em;min-width:100px}
.game-match{flex:1;display:flex;align-items:center;gap:10px;font-weight:600;font-size:.9em}
.game-match img{width:24px;height:24px;object-fit:contain}
.game-match .vs{color:var(--muted);font-size:.75em;font-weight:400}
.game-status{font-size:.8em;color:var(--muted);min-width:80px;text-align:right}
.game-status.sched{color:var(--green)}
.game-status.live{color:var(--red);font-weight:700;animation:pulse 1.5s infinite}
.lineup-badge{font-size:.65em;background:var(--green);color:#fff;padding:1px 6px;border-radius:4px;margin-left:6px}
.match-header{text-align:center;padding:24px 16px;background:linear-gradient(135deg,var(--card),var(--card2));border-radius:12px;margin-bottom:16px}
.comp-name{color:var(--accent);font-size:.95em;font-weight:600;margin-bottom:4px}
.teams-display{display:flex;align-items:center;justify-content:center;gap:24px;margin:16px 0}
.team-block{display:flex;flex-direction:column;align-items:center;gap:8px;min-width:120px}
.team-logo-big{width:72px;height:72px;object-fit:contain;filter:drop-shadow(0 4px 12px rgba(59,130,246,.2))}
.team-name-big{font-size:1.2em;font-weight:700}
.team-full-name{font-size:.75em;color:var(--muted)}
.vs-big{font-size:1.5em;font-weight:800;color:var(--muted);min-width:40px}
.match-meta{color:var(--muted);font-size:.8em;margin-top:8px}
.pred-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-top:12px}
.pred-card{background:var(--card2);border:1px solid var(--border);border-radius:10px;padding:16px}
.pred-card h3{font-size:.9em;margin-bottom:10px}
.pred-val{font-size:1.4em;font-weight:700;margin:6px 0}
.bar-row{display:flex;align-items:center;gap:8px;margin:4px 0}
.bar-label{min-width:70px;font-size:.8em;text-align:right;color:var(--muted)}
.bar-track{flex:1;height:20px;background:var(--border);border-radius:4px;overflow:hidden}
.bar-fill{height:100%;border-radius:4px;display:flex;align-items:center;padding-left:8px;font-size:.7em;font-weight:600}
.bar-fill.home{background:linear-gradient(90deg,#3b82f644,#3b82f6)}
.bar-fill.draw{background:linear-gradient(90deg,#eab30844,#eab308)}
.bar-fill.away{background:linear-gradient(90deg,#ef444444,#ef4444)}
.bar-fill.over{background:linear-gradient(90deg,#22c55e44,#22c55e)}
.bar-fill.under{background:linear-gradient(90deg,#f9731644,#f97316)}
.bar-fill.yes{background:linear-gradient(90deg,#22c55e44,#22c55e)}
.bar-fill.no{background:linear-gradient(90deg,#ef444444,#ef4444)}
.form-box{display:flex;gap:4px;margin:4px 0}
.form-char{width:22px;height:22px;display:flex;align-items:center;justify-content:center;border-radius:4px;font-size:.7em;font-weight:700}
.form-char.W{background:#22c55e22;color:#22c55e}
.form-char.D{background:#eab30822;color:#eab308}
.form-char.L{background:#ef444422;color:#ef4444}
.stat-row{display:flex;justify-content:space-between;padding:3px 0;font-size:.85em}
.stat-row span:last-child{color:var(--accent);font-weight:600}
.score-box{text-align:center;padding:12px;background:linear-gradient(135deg,var(--accent)11,var(--accent2)11);border-radius:10px;margin:8px 0}
.score-val{font-size:2.2em;font-weight:800;background:linear-gradient(135deg,var(--accent),var(--accent2));-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.recent-table{width:100%;border-collapse:collapse;margin-top:8px;font-size:.8em}
.recent-table th{text-align:left;color:var(--muted);font-weight:400;padding:5px 6px;border-bottom:1px solid var(--border)}
.recent-table td{padding:5px 6px;border-bottom:1px solid #1a1e2e;vertical-align:middle}
.recent-table img{width:18px;height:18px;object-fit:contain;vertical-align:middle;margin-right:4px}
.result-badge{display:inline-block;width:20px;height:20px;line-height:20px;text-align:center;border-radius:4px;font-size:.65em;font-weight:700}
.result-badge.W{background:#22c55e22;color:#22c55e}
.result-badge.D{background:#eab30822;color:#eab308}
.result-badge.L{background:#ef444422;color:#ef4444}
.badge{display:inline-block;padding:2px 8px;border-radius:4px;font-size:.7em;font-weight:600}
.badge-high{background:#22c55e22;color:#22c55e;border:1px solid #22c55e44}
.badge-med{background:#eab30822;color:#eab308;border:1px solid #eab30844}
.badge-low{background:#ef444422;color:#ef4444;border:1px solid #ef444444}
.back-btn{display:inline-block;margin-bottom:12px;color:var(--accent);cursor:pointer;font-size:.85em}
.back-btn:hover{text-decoration:underline}
.loading{text-align:center;padding:40px;color:var(--muted)}
.spin{display:inline-block;width:28px;height:28px;border:3px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:spin 1s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.5}}
.lineup-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:8px}
.lineup-player{display:flex;align-items:center;gap:8px;padding:6px 8px;background:var(--card);border-radius:6px;font-size:.8em}
.lineup-pos{color:var(--muted);font-size:.7em;min-width:60px}
.trend-item{padding:6px 0;border-bottom:1px solid var(--border);font-size:.85em;display:flex;justify-content:space-between}
.trend-item:last-child{border-bottom:none}
.factor-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.factor-item{background:var(--card2);border-radius:8px;padding:10px}
.factor-item .label{font-size:.75em;color:var(--muted);margin-bottom:4px}
.factor-item .value{font-size:1em;font-weight:600}
.odds-movement{font-size:.75em;margin-left:4px}
.odds-movement.up{color:#22c55e}
.odds-movement.down{color:#ef4444}
</style>
</head>
<body>
<div class="container">
<header>
<h1>SDRM Prediction System</h1>
<p>Multi-Sport Match Analysis & Prediction Engine</p>
</header>

<div class="sport-tabs" id="sport-tabs"></div>
<div class="league-bar" id="league-bar"></div>

<div class="filter-row">
<input type="date" id="date-input" onchange="loadDate()">
<button class="btn btn-sm" onclick="loadToday()">Today</button>
<button class="btn btn-sm" onclick="loadTomorrow()">Tomorrow</button>
<input type="text" id="search-input" placeholder="Search team..." onkeyup="if(event.key==='Enter')searchTeam()" style="max-width:200px">
</div>

<div id="games-list"></div>
<div id="panel-prediction" class="panel"></div>
</div>

<script>
var allGames = [];
var currentSport = 1;
var currentLeague = '';
var API = '/api';

var SPORTS = {1:{name:'Football',icon:'⚽',color:'#22c55e'},2:{name:'Basketball',icon:'🏀',color:'#f97316'},3:{name:'Tennis',icon:'🎾',color:'#eab308'},4:{name:'Hockey',icon:'🏒',color:'#3b82f6'},5:{name:'Handball',icon:'🤾',color:'#8b5cf6'},6:{name:'Volleyball',icon:'🏐',color:'#ec4899'},7:{name:'Baseball',icon:'⚾',color:'#ef4444'},8:{name:'A.Football',icon:'🏈',color:'#6366f1'},9:{name:'Rugby',icon:'🏉',color:'#14b8a6'}};

function init() {
    var tabs = '';
    for (var sid in SPORTS) {
        var s = SPORTS[sid];
        tabs += '<div class="sport-tab' + (parseInt(sid)===currentSport?' active':'') + '" onclick="switchSport('+sid+')"><span class="icon">'+s.icon+'</span>'+s.name+'</div>';
    }
    document.getElementById('sport-tabs').innerHTML = tabs;
    loadGames();
}

function switchSport(sid) {
    currentSport = sid;
    currentLeague = '';
    document.querySelectorAll('.sport-tab').forEach(function(t){t.classList.remove('active')});
    var tabs = document.querySelectorAll('.sport-tab');
    var idx = Object.keys(SPORTS).indexOf(String(sid));
    if (idx >= 0) tabs[idx].classList.add('active');
    document.getElementById('league-bar').innerHTML = '';
    document.getElementById('panel-prediction').classList.remove('active');
    document.getElementById('games-list').style.display = '';
    loadGames();
}

function loadGames() {
    document.getElementById('games-list').innerHTML = '<div class="card"><div class="loading"><div class="spin"></div> Loading...</div></div>';
    fetch(API + '?action=sport&sport=' + currentSport)
        .then(function(r){return r.json()})
        .then(function(games){
            allGames = games;
            buildLeagueBar(games);
            renderGames(games);
        })
        .catch(function(e){
            document.getElementById('games-list').innerHTML = '<div class="card"><p style="color:var(--red)">Error: '+e.message+'</p></div>';
        });
}

function buildLeagueBar(games) {
    var leagues = {};
    for (var i=0;i<games.length;i++) {
        var c = games[i].comp;
        if (!leagues[c]) leagues[c] = 0;
        leagues[c]++;
    }
    var h = '<div class="league-chip' + (currentLeague===''?' active':'') + '" onclick="filterLeague(\'\')">All</div>';
    for (var l in leagues) {
        h += '<div class="league-chip' + (currentLeague===l?' active':'') + '" onclick="filterLeague(\''+l.replace(/'/g,"\\'")+'\')">'+l+' ('+leagues[l]+')</div>';
    }
    document.getElementById('league-bar').innerHTML = h;
}

function filterLeague(league) {
    currentLeague = league;
    var filtered = league ? allGames.filter(function(g){return g.comp===league}) : allGames;
    document.querySelectorAll('.league-chip').forEach(function(c){c.classList.remove('active')});
    var chips = document.querySelectorAll('.league-chip');
    for (var i=0;i<chips.length;i++) {
        if ((i===0 && league==='') || chips[i].textContent.indexOf(league)===0) {chips[i].classList.add('active');break;}
    }
    renderGames(filtered);
}

function loadDate() {
    var d = document.getElementById('date-input').value;
    if (!d) return;
    var parts = d.split('-');
    var ds = parts[2]+'/'+parts[1]+'/'+parts[0];
    document.getElementById('games-list').innerHTML = '<div class="card"><div class="loading"><div class="spin"></div> Loading...</div></div>';
    fetch(API+'?action=date&date='+encodeURIComponent(ds)+'&sport='+currentSport)
        .then(function(r){return r.json()})
        .then(function(games){
            allGames = games;
            buildLeagueBar(games);
            renderGames(games);
        });
}

function loadToday() {
    var n=new Date();
    document.getElementById('date-input').value=n.getFullYear()+'-'+('0'+(n.getMonth()+1)).slice(-2)+'-'+('0'+n.getDate()).slice(-2);
    loadDate();
}

function loadTomorrow() {
    var n=new Date();n.setDate(n.getDate()+1);
    document.getElementById('date-input').value=n.getFullYear()+'-'+('0'+(n.getMonth()+1)).slice(-2)+'-'+('0'+n.getDate()).slice(-2);
    loadDate();
}

function searchTeam() {
    var q = document.getElementById('search-input').value.trim().toLowerCase();
    if (!q) return;
    var found = allGames.filter(function(g){return g.home.toLowerCase().indexOf(q)>=0 || g.away.toLowerCase().indexOf(q)>=0});
    renderGames(found);
}

function renderGames(games) {
    var el = document.getElementById('games-list');
    if (!games || !games.length) {
        el.innerHTML = '<div class="card"><p style="color:var(--muted);text-align:center;padding:20px">No matches found</p></div>';
        return;
    }
    var h = '<div class="card">';
    for (var i=0;i<games.length;i++) {
        var g = games[i];
        var st=g.status||'', stClass='', stText=st;
        if(st==='Ended'){stText=g.score?g.score+' (FT)':'Ended';}
        else if(st==='Scheduled'){try{var dt=new Date(g.time);stText=('0'+(dt.getMonth()+1)).slice(-2)+'/('+('0'+dt.getDate()).slice(-2)+' '+('0'+dt.getHours()).slice(-2)+':'+('0'+dt.getMinutes()).slice(-2);stClass='sched';}catch(e){stText='Scheduled';stClass='sched';}}
        else if(st&&st!=='Unknown'){stClass='live';}
        var lineupHtml = g.has_lineups ? '<span class="lineup-badge">Lineup</span>' : '';
        h+='<div class="game-row" onclick="loadPrediction('+g.id+')">';
        h+='<span class="game-id">#'+g.id+'</span>';
        h+='<span class="game-comp">'+g.comp+'</span>';
        h+='<span class="game-match">';
        h+='<img src="'+g.home_logo+'" alt="" onerror="this.style.display=\'none\'">';
        h+=g.home+' <span class="vs">vs</span> '+g.away;
        h+='<img src="'+g.away_logo+'" alt="" onerror="this.style.display=\'none\'">';
        h+=lineupHtml;
        h+='</span>';
        h+='<span class="game-status '+stClass+'">'+stText+'</span>';
        h+='</div>';
    }
    h+='</div>';
    el.innerHTML = h;
}

function loadPrediction(gameId) {
    var p = document.getElementById('panel-prediction');
    p.innerHTML = '<div class="card"><div class="loading"><div class="spin"></div> Analyzing match #'+gameId+'...</div></div>';
    document.getElementById('games-list').style.display = 'none';
    p.classList.add('active');
    fetch(API+'?action=predict&id='+gameId)
        .then(function(r){return r.json()})
        .then(function(d){
            if(d.error){p.innerHTML='<div class="card"><p style="color:var(--red)">'+d.error+'</p></div>';return;}
            renderPrediction(d);
        })
        .catch(function(e){p.innerHTML='<div class="card"><p style="color:var(--red)">Error: '+e.message+'</p></div>';});
}

function backToList() {
    document.getElementById('panel-prediction').classList.remove('active');
    document.getElementById('games-list').style.display = '';
}

function renderPrediction(d) {
    var p = document.getElementById('panel-prediction');
    var mi=d.mi, p1=d.pred_1x2, conf=d.conf, hf=d.home_form, af=d.away_form;

    function barPct(val,cls,label){return '<div class="bar-row"><span class="bar-label">'+label+'</span><div class="bar-track"><div class="bar-fill '+cls+'" style="width:'+val+'%">'+val+'%</div></div></div>';}
    function formBox(form){if(!form||form==='N/A')return '<div class="form-box"><span style="color:var(--muted)">N/A</span></div>';var h='<div class="form-box">';for(var i=0;i<form.length;i++)h+='<span class="form-char '+form[i]+'">'+form[i]+'</span>';return h+'</div>';}
    function recentTable(games){if(!games||!games.length)return '<p style="color:var(--muted)">No recent games</p>';var h='<table class="recent-table"><tr><th>Opponent</th><th>Score</th><th>Comp</th></tr>';for(var i=0;i<games.length;i++){var g=games[i];h+='<tr><td><img src="'+g.opp_logo+'" alt="" onerror="this.style.display=\'none\'">'+(g.is_home?'(H) ':'(A) ')+g.opp+'</td><td>'+g.score+' <span class="result-badge '+g.result+'">'+g.result+'</span></td><td style="color:var(--muted);font-size:.8em">'+g.comp+'</td></tr>';}return h+'</table>';}
    function moveHtml(m){if(!m||m===0)return '';return '<span class="odds-movement '+(m>0?'up':'down')+'">'+(m>0?'▲':'▼')+Math.abs(m).toFixed(1)+'%</span>';}

    var htm = '<div class="back-btn" onclick="backToList()">&#8592; Back to matches</div>';

    // Match Header
    htm+='<div class="match-header"><div class="comp-name">'+mi.comp+'</div>';
    if(mi.stage)htm+='<div style="color:var(--muted);font-size:.8em">'+mi.stage+'</div>';
    htm+='<div class="teams-display">';
    htm+='<div class="team-block"><img class="team-logo-big" src="'+mi.home_logo+'" alt=""><div class="team-name-big">'+mi.home+'</div><div class="team-full-name">'+mi.home_long+'</div></div>';
    htm+='<div class="vs-big">VS</div>';
    htm+='<div class="team-block"><img class="team-logo-big" src="'+mi.away_logo+'" alt=""><div class="team-name-big">'+mi.away+'</div><div class="team-full-name">'+mi.away_long+'</div></div>';
    htm+='</div>';
    htm+='<div class="match-meta">'+mi.time+' | '+mi.status+'</div>';
    if(mi.win_desc)htm+='<div style="color:var(--accent);margin-top:6px">'+mi.win_desc+'</div>';
    if(mi.has_lineups)htm+='<div style="margin-top:6px"><span class="lineup-badge">'+mi.lineups_status+'</span></div>';
    htm+='</div>';

    // 1X2
    htm+='<div class="pred-grid">';
    htm+='<div class="pred-card"><h3>Match Outcome (1X2)</h3>';
    htm+='<div class="pred-val" style="color:var(--accent)">'+p1.pred+'</div>';
    var bcls=p1.level==='HIGH'?'high':(p1.level==='MEDIUM'?'med':'low');
    htm+='<div class="badge badge-'+bcls+'">'+p1.level+' | Margin '+p1.margin+'%</div>';
    htm+=barPct(p1.probs['Home Win'],'home',mi.home);
    htm+=barPct(p1.probs['Draw'],'draw','Draw');
    htm+=barPct(p1.probs['Away Win'],'away',mi.away);
    htm+='</div>';

    // O/U
    if(d.pred_ou){var ou=d.pred_ou;
    htm+='<div class="pred-card"><h3>Over/Under 2.5</h3>';
    htm+='<div class="pred-val" style="color:var(--green)">'+ou.pred+'</div>';
    htm+='<div style="color:var(--muted);font-size:.8em">Form avg: '+ou.avg+' | H2H avg: '+ou.h2h_avg+'</div>';
    htm+=barPct(ou.probs['Over 2.5'],'over','Over 2.5');
    htm+=barPct(ou.probs['Under 2.5'],'under','Under 2.5');
    htm+='</div>';}

    // BTTS
    if(d.pred_btts){var btts=d.pred_btts;
    htm+='<div class="pred-card"><h3>Both Teams To Score</h3>';
    htm+='<div class="pred-val" style="color:var(--yellow)">'+btts.pred+'</div>';
    htm+='<div style="color:var(--muted);font-size:.8em">Home scored: '+hf.scored_pct+'% | Away scored: '+af.scored_pct+'%</div>';
    htm+=barPct(btts.probs['Yes'],'yes','Yes');
    htm+=barPct(btts.probs['No'],'no','No');
    htm+='</div>';}

    // Score
    if(d.pred_score){var sc=d.pred_score;
    htm+='<div class="pred-card"><h3>Exact Score</h3>';
    htm+='<div class="score-box"><div class="score-val">'+sc.pred+'</div></div>';
    htm+='<div style="font-size:.8em;color:var(--muted)">xG: '+sc.home_xg+' - '+sc.away_xg+'</div>';
    htm+='<div style="font-size:.75em;color:var(--muted);margin-top:4px">Alt: '+sc.alts.join(', ')+'</div>';
    htm+='</div>';}
    htm+='</div>';

    // Confidence
    htm+='<div class="card"><h3>Confidence '+conf.rating+'</h3>';
    htm+='<div style="font-size:.85em;color:var(--muted)">';
    for(var i=0;i<conf.factors.length;i++)htm+='&#10003; '+conf.factors[i]+'<br>';
    htm+='</div></div>';

    // Factor Breakdown
    if(d.factors){var fac=d.factors;
    htm+='<div class="card"><h3>Factor Breakdown</h3><div class="factor-grid">';
    htm+='<div class="factor-item"><div class="label">Odds Implied</div><div class="value">'+fac.odds.home+'% / '+fac.odds.draw+'% / '+fac.odds.away+'%</div></div>';
    htm+='<div class="factor-item"><div class="label">Asian Handicap</div><div class="value">'+fac.ah.home+'% / '+fac.ah.away+'%</div></div>';
    htm+='<div class="factor-item"><div class="label">Form (H/A)</div><div class="value">'+fac.form.home+'% / '+fac.form.away+'%</div></div>';
    htm+='<div class="factor-item"><div class="label">H2H History</div><div class="value">'+fac.h2h.home+'% / '+fac.h2h.away+'%</div></div>';
    htm+='<div class="factor-item"><div class="label">Odds Movement</div><div class="value">'+(fac.movement.home>=0?'+':'')+fac.movement.home+' / '+(fac.movement.away>=0?'+':'')+fac.movement.away+'</div></div>';
    htm+='</div></div>';}

    // Advanced Markets
    if(d.clean_sheet||d.first_half||d.corners||d.cards||d.first_to_score){
    htm+='<div class="card"><h3>Advanced Markets</h3><div class="pred-grid" style="gap:8px">';
    if(d.clean_sheet){htm+='<div class="factor-item"><div class="label">Clean Sheet</div><div class="value">'+mi.home+': '+d.clean_sheet.home+'% | '+mi.away+': '+d.clean_sheet.away+'%</div></div>';}
    if(d.first_half){htm+='<div class="factor-item"><div class="label">1st Half</div><div class="value">H:'+d.first_half.home+'% D:'+d.first_half.draw+'% A:'+d.first_half.away+'%<br>O0.5: '+d.first_half.over05+'%</div></div>';}
    if(d.corners){htm+='<div class="factor-item"><div class="label">Corners O/U 8.5</div><div class="value">Over: '+d.corners.over+'% | Under: '+d.corners.under+'%</div></div>';}
    if(d.cards){htm+='<div class="factor-item"><div class="label">Cards O/U 3.5</div><div class="value">Over: '+d.cards.over35+'%</div></div>';}
    if(d.first_to_score){htm+='<div class="factor-item"><div class="label">First to Score</div><div class="value">'+mi.home+': '+d.first_to_score.home+'% | '+mi.away+': '+d.first_to_score.away+'%</div></div>';}
    htm+='</div></div>';}

    // Team Details
    htm+='<div class="pred-grid">';
    htm+='<div class="card"><div style="display:flex;align-items:center;gap:10px;margin-bottom:12px"><img src="'+mi.home_logo+'" style="width:40px;height:40px;object-fit:contain"><div><h3>'+mi.home+'</h3><div style="font-size:.75em;color:var(--muted)">'+mi.home_long+'</div></div></div>';
    htm+='<h4 style="color:var(--muted);margin-bottom:6px;font-size:.85em">Form</h4>';
    htm+=formBox(hf.form);
    htm+='<div class="stat-row"><span>W-D-L</span><span>'+hf.wins+'-'+hf.draws+'-'+hf.losses+'</span></div>';
    htm+='<div class="stat-row"><span>Goals</span><span>'+hf.gf+'F '+hf.ga+'A</span></div>';
    htm+='<div class="stat-row"><span>Win Rate</span><span>'+hf.wr+'%</span></div>';
    if(hf.home){htm+='<div class="stat-row"><span>Home Form</span><span>'+hf.home+' ('+hf.home_wr+'%)</span></div>';}
    htm+='<div class="stat-row"><span>Scored %</span><span>'+hf.scored_pct+'%</span></div>';
    htm+='<div class="stat-row"><span>Clean Sheet</span><span>'+hf.cs_pct+'%</span></div>';
    htm+='<h4 style="color:var(--muted);margin:10px 0 6px;font-size:.85em">Last 10</h4>';
    htm+=recentTable(d.home_recent);
    htm+='</div>';

    htm+='<div class="card"><div style="display:flex;align-items:center;gap:10px;margin-bottom:12px"><img src="'+mi.away_logo+'" style="width:40px;height:40px;object-fit:contain"><div><h3>'+mi.away+'</h3><div style="font-size:.75em;color:var(--muted)">'+mi.away_long+'</div></div></div>';
    htm+='<h4 style="color:var(--muted);margin-bottom:6px;font-size:.85em">Form</h4>';
    htm+=formBox(af.form);
    htm+='<div class="stat-row"><span>W-D-L</span><span>'+af.wins+'-'+af.draws+'-'+af.losses+'</span></div>';
    htm+='<div class="stat-row"><span>Goals</span><span>'+af.gf+'F '+af.ga+'A</span></div>';
    htm+='<div class="stat-row"><span>Win Rate</span><span>'+af.wr+'%</span></div>';
    if(af.away){htm+='<div class="stat-row"><span>Away Form</span><span>'+af.away+' ('+af.away_wr+'%)</span></div>';}
    htm+='<div class="stat-row"><span>Scored %</span><span>'+af.scored_pct+'%</span></div>';
    htm+='<div class="stat-row"><span>Clean Sheet</span><span>'+af.cs_pct+'%</span></div>';
    htm+='<h4 style="color:var(--muted);margin:10px 0 6px;font-size:.85em">Last 10</h4>';
    htm+=recentTable(d.away_recent);
    htm+='</div>';
    htm+='</div>';

    // H2H
    if(d.h2h&&d.h2h.games&&d.h2h.games.length>0){
    htm+='<div class="card"><h3>Head to Head ('+d.h2h.total+' games)</h3>';
    htm+='<div class="stat-row"><span>'+mi.home+' Wins</span><span>'+d.h2h.home_wins+'</span></div>';
    htm+='<div class="stat-row"><span>Draws</span><span>'+d.h2h.draws+'</span></div>';
    htm+='<div class="stat-row"><span>'+mi.away+' Wins</span><span>'+d.h2h.away_wins+'</span></div>';
    htm+='<div class="stat-row"><span>Avg Goals</span><span>'+d.h2h.avg_goals+'</span></div>';
    htm+='<table class="recent-table" style="margin-top:8px"><tr><th>Home</th><th>Score</th><th>Away</th><th>Comp</th></tr>';
    for(var i=0;i<Math.min(5,d.h2h.games.length);i++){var hg=d.h2h.games[i];htm+='<tr><td>'+hg.home+'</td><td>'+hg.score+'</td><td>'+hg.away+'</td><td style="color:var(--muted);font-size:.8em">'+hg.comp+'</td></tr>';}
    htm+='</table></div>';}

    // Lineup
    if(d.lineup&&(d.lineup.home.length>0||d.lineup.away.length>0)){
    htm+='<div class="card"><h3>Lineup</h3><div class="lineup-grid">';
    htm+='<div><h4 style="color:var(--accent);font-size:.85em;margin-bottom:6px">'+mi.home+'</h4>';
    for(var i=0;i<d.lineup.home.length;i++){var pl=d.lineup.home[i];htm+='<div class="lineup-player"><span class="lineup-pos">'+pl.position+'</span>'+pl.name+'</div>';}
    htm+='</div>';
    htm+='<div><h4 style="color:var(--red);font-size:.85em;margin-bottom:6px">'+mi.away+'</h4>';
    for(var i=0;i<d.lineup.away.length;i++){var pl=d.lineup.away[i];htm+='<div class="lineup-player"><span class="lineup-pos">'+pl.position+'</span>'+pl.name+'</div>';}
    htm+='</div></div></div>';}

    // Trends
    if(d.trends&&d.trends.length>0){
    htm+='<div class="card"><h3>Trends</h3>';
    for(var i=0;i<d.trends.length;i++)htm+='<div class="trend-item"><span>'+d.trends[i].text+'</span><span>'+d.trends[i].pct+'%</span></div>';
    htm+='</div>';}


    // Research Verdict
    if(d.research_verdict && d.research_verdict.verdict){
    var rv = d.research_verdict;
    htm+='<div class="card" style="border:2px solid var(--accent)"><h3>Research Verdict</h3>';
    htm+='<div style="text-align:center;margin:12px 0">';
    htm+='<div style="font-size:1.8em;font-weight:800;color:var(--accent)">'+rv.verdict+'</div>';
    htm+='<div style="color:var(--muted);font-size:.9em">Confidence: '+rv.confidence+'</div>';
    htm+='</div>';
    htm+='<div style="font-size:.85em;color:var(--muted)">';
    if(rv.reasoning){for(var i=0;i<rv.reasoning.length;i++)htm+='• '+rv.reasoning[i]+'<br>';}
    htm+='</div>';
    if(rv.key_factors&&rv.key_factors.length>0){
    htm+='<div style="margin-top:8px"><strong style="font-size:.85em">Key Factors:</strong><br>';
    for(var i=0;i<rv.key_factors.length;i++)htm+='<span style="color:var(--yellow);font-size:.85em">⚡ '+rv.key_factors[i]+'</span><br>';
    htm+='</div>';}
    if(rv.contrarian){htm+='<div style="margin-top:8px;color:var(--orange);font-size:.85em">⚠️ '+rv.contrarian+'</div>';}
    htm+='</div>';}

    // Research Confidence
    if(d.research_confidence && d.research_confidence.overall !== undefined){
    var rc = d.research_confidence;
    htm+='<div class="card"><h3>Research Confidence '+rc.rating+'</h3>';
    htm+='<div style="text-align:center;margin:8px 0">';
    htm+='<div style="font-size:1.5em;font-weight:700;color:var(--accent)">'+rc.overall+'%</div>';
    htm+='<div style="color:var(--muted);font-size:.85em">'+rc.level+'</div>';
    htm+='</div>';
    htm+='<div class="factor-grid" style="margin-top:10px">';
    for(var k in rc.scores){
    htm+='<div class="factor-item"><div class="label">'+k.charAt(0).toUpperCase()+k.slice(1)+'</div>';
    htm+='<div class="value">'+rc.scores[k]+'%</div>';
    htm+='<div style="font-size:.7em;color:var(--muted)">'+(rc.details[k]||'')+'</div></div>';}
    htm+='</div></div>';}

    // Haugen Game Theory
    if(d.haugen_game && d.haugen_game.prediction){
    var hg = d.haugen_game;
    htm+='<div class="card" style="border:2px solid var(--accent2)"><h3>Haugen Game Theory</h3>';
    htm+='<div class="pred-grid" style="gap:10px">';
    htm+='<div class="factor-item"><div class="label">Strategic Prediction</div><div class="value" style="font-size:1.2em;color:var(--accent2)">'+hg.prediction+'</div></div>';
    htm+='<div class="factor-item"><div class="label">Expected Goals</div><div class="value">'+hg.expected_goals.home+' - '+hg.expected_goals.away+'</div></div>';
    htm+='<div class="factor-item"><div class="label">O/U Prediction</div><div class="value">'+hg.ou_pred+'</div></div>';
    htm+='</div>';

    if(hg.nash_equilibrium){
    htm+='<div style="margin-top:12px"><strong style="font-size:.85em">Nash Equilibrium</strong>';
    htm+='<div class="pred-grid" style="gap:8px;margin-top:6px">';
    htm+='<div class="factor-item"><div class="label">Home Strategy</div><div class="value">'+hg.nash_equilibrium.home_strategy+' ('+hg.nash_equilibrium.home_strength+'%)</div></div>';
    htm+='<div class="factor-item"><div class="label">Away Strategy</div><div class="value">'+hg.nash_equilibrium.away_strategy+' ('+hg.nash_equilibrium.away_strength+'%)</div></div>';
    htm+='</div></div>';}

    if(hg.strategic_insight&&hg.strategic_insight.length>0){
    htm+='<div style="margin-top:10px">';
    for(var i=0;i<hg.strategic_insight.length;i++)htm+='<div style="font-size:.85em;color:var(--muted);margin:3px 0">💡 '+hg.strategic_insight[i]+'</div>';
    htm+='</div>';}

    if(hg.ev_analysis){
    htm+='<div style="margin-top:12px"><strong style="font-size:.85em">Expected Value (EV) Analysis</strong>';
    htm+='<table class="recent-table" style="margin-top:6px"><tr><th>Option</th><th>Odds</th><th>True %</th><th>EV</th><th>Value</th></tr>';
    for(var k in hg.ev_analysis){var ev=hg.ev_analysis[k];
    var evColor=ev.value==='POSITIVE'?'var(--green)':(ev.value==='NEGATIVE'?'var(--red)':'var(--muted)');
    htm+='<tr><td>'+k+'</td><td>'+ev.odds+'</td><td>'+ev.true_prob+'%</td><td style="color:'+evColor+'">'+(ev.ev>=0?'+':'')+ev.ev+'%</td><td style="color:'+evColor+'">'+ev.value+'</td></tr>';}
    htm+='</table></div>';}

    if(hg.kelly_bets&&Object.keys(hg.kelly_bets).length>0){
    htm+='<div style="margin-top:10px"><strong style="font-size:.85em">Kelly Criterion</strong><br>';
    for(var k in hg.kelly_bets){var kb=hg.kelly_bets[k];
    htm+='<span style="font-size:.85em">'+k+': <strong>'+kb.kelly_pct+'%</strong> '+(kb.recommended?'✅':'❌')+' '+kb.confidence+'</span><br>';}
    htm+='</div>';}

    htm+='</div>';}
    // Odds
    if(d.all_odds){
    htm+='<div class="card"><h3>Odds</h3><div class="pred-grid" style="gap:8px">';
    var show=['1_','3_2.5','12_','14_','7_','15_','11_-0.25','137_8.5','141_3.5'];
    var labels={'1_':'1X2','3_2.5':'O/U 2.5','12_':'BTTS','14_':'Double Chance','7_':'First to Score','15_':'Draw No Bet','11_-0.25':'Asian HCP -0.25','137_8.5':'Corners 8.5','141_3.5':'Cards 3.5'};
    for(var si=0;si<show.length;si++){
        var od=d.all_odds[show[si]];
        if(od&&od.options&&Object.keys(od.options).length>0){
            htm+='<div class="factor-item"><div class="label">'+(labels[show[si]]||od.name)+'</div>';
            for(var k in od.options){var v=od.options[k];htm+='<div class="stat-row"><span>'+k+'</span><span>'+v.odds+' ('+v.prob+'%) '+moveHtml(v.movement)+'</span></div>';}
            htm+='</div>';
        }
    }
    htm+='</div></div>';}

    p.innerHTML = htm;
}

init();
</script>
</body>
</html>"""

# ============================================================
# SERVER
# ============================================================

class SDRMHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = dict(urllib.parse.parse_qsl(parsed.query))

            if path == '/' or path == '/index.html':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(HTML_PAGE.encode('utf-8'))

            elif path == '/api':
                action = qs.get('action', '')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    if action == 'sport':
                        sport_id = int(qs.get('sport', 1))
                        count = int(qs.get('count', 50))
                        data = fetch_sport_games(sport_id, count)
                        games = parse_games_data(data, sport_id)
                        self.wfile.write(json.dumps(games, ensure_ascii=False).encode('utf-8'))

                    elif action == 'featured':
                        data = fetch_sport_games(1, 50)
                        games = parse_games_data(data, 1)
                        self.wfile.write(json.dumps(games, ensure_ascii=False).encode('utf-8'))

                    elif action == 'date':
                        date_str = qs.get('date', '')
                        sport_id = int(qs.get('sport', 1))
                        data = fetch_games_date(date_str, sport_id)
                        games = parse_games_data(data, sport_id)
                        self.wfile.write(json.dumps(games, ensure_ascii=False).encode('utf-8'))

                    elif action == 'predict':
                        gid = int(qs.get('id', 0))
                        try:
                            result = predict_football(gid)
                            if 'error' in result:
                                result = predict_generic(gid)
                        except Exception:
                            result = predict_generic(gid)
                        self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))

                    else:
                        self.wfile.write(json.dumps({"error": "Unknown action"}).encode('utf-8'))
                except Exception as e:
                    import traceback; traceback.print_exc()
                    self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))

            elif path == '/health':
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')
            else:
                self.send_response(404)
                self.end_headers()
        except Exception as e:
            import traceback; traceback.print_exc()
            try: self.send_response(500); self.end_headers()
            except: pass

    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")

def main():
    print(f"\n{'='*55}")
    print(f"  SDRM Prediction System v5")
    print(f"  http://localhost:{PORT}")
    print(f"{'='*55}\n")
    server = http.server.HTTPServer(('0.0.0.0', PORT), SDRMHandler)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\n  Stopped."); server.server_close()

if __name__ == '__main__':
    main()
