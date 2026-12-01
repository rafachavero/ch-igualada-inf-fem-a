"""
Motor analítico reutilizable para el Hub de Inteligencia Deportiva
Club Handbol Igualada Infantil Femení A (FCH / iSquad).
Usado tanto en la generación inicial como cada lunes en GitHub Actions.
"""
from __future__ import annotations
import random
from statistics import mean, pstdev
from typing import Dict, List, Any, Tuple

OUR_TEAM = "Club Handbol Igualada A"

TARGET_TEAMS = [
    "Mgc Mutua Handol Ribes Ecoclean",
    "Handbol Sant Quirze Verd",
    "Mubak BM la Roca",
    "Club Handbol Igualada A",
    "Ceh Vendrell",
    "Llibreria Barbus Handbol Cooperativa Sant Boi A",
    "Unio Esportiva Sarrià",
    "Handbol Poblenou Blanc",
]

SHORT_NAMES = {
    "Club Handbol Igualada A": "CH Igualada A",
    "Mgc Mutua Handol Ribes Ecoclean": "MGC H. Ribes",
    "Handbol Sant Quirze Verd": "H. Sant Quirze Verd",
    "Mubak BM la Roca": "Mubak BM La Roca",
    "Ceh Vendrell": "CEH Vendrell",
    "Llibreria Barbus Handbol Cooperativa Sant Boi A": "Coop. Sant Boi A",
    "Unio Esportiva Sarrià": "UE Sarrià",
    "Handbol Poblenou Blanc": "H. Poblenou Blanc",
    "Club Handbol Vilanova del Cami": "CH Vilanova del Camí",
    "CH Montornes": "CH Montornès",
    "AEH Les Franqueses Negre": "AEH Les Franqueses Negre",
    "Club Handbol Cardedeu Vermell": "CH Cardedeu Vermell",
    "C.H. Amposta": "CH Amposta",
    "Molins de Q-Handbol Molins": "Handbol Molins",
    "Handbol Sant Joan Despi A": "H. Sant Joan Despí A",
    "Fundacio Handbol Sant Vicenç": "FH Sant Vicenç",
    "Kh-7 BM. Granollers": "KH-7 BM Granollers",
}

WINLESS_BOTTOM_TEAMS = {
    "AEH Les Franqueses Negre",
    "Molins de Q-Handbol Molins",
}


def compute_group_standings(group_id: str, group_name: str, comp_name: str, url: str, matches: List[Dict[str, Any]]) -> Dict[str, Any]:
    teams: Dict[str, Dict[str, Any]] = {}
    for m in matches:
        j = m["jornada"]
        h, a = m["home"], m["away"]
        hg, ag = m["home_goals"], m["away_goals"]
        if hg is None or ag is None:
            continue
        for t in (h, a):
            if t not in teams:
                teams[t] = {
                    "team": t,
                    "short_name": SHORT_NAMES.get(t, t),
                    "group_id": group_id,
                    "group_name": group_name,
                    "pj": 0, "pg": 0, "pe": 0, "pp": 0, "pts": 0,
                    "gf": 0, "gc": 0, "dif": 0,
                    "home_pj": 0, "home_pts": 0, "home_gf": 0, "home_gc": 0,
                    "away_pj": 0, "away_pts": 0, "away_gf": 0, "away_gc": 0,
                    "close_g": 0, "close_e": 0, "close_p": 0,
                    "blowout_g": 0, "blowout_p": 0,
                    "gf_series": [], "gc_series": [], "pace_series": [],
                    "form": [],
                    "matches": [],
                }
        diff = hg - ag
        th = teams[h]
        th["pj"] += 1; th["home_pj"] += 1
        th["gf"] += hg; th["gc"] += ag; th["dif"] += diff
        th["home_gf"] += hg; th["home_gc"] += ag
        th["gf_series"].append(hg); th["gc_series"].append(ag); th["pace_series"].append(hg + ag)

        ta = teams[a]
        ta["pj"] += 1; ta["away_pj"] += 1
        ta["gf"] += ag; ta["gc"] += hg; ta["dif"] -= diff
        ta["away_gf"] += ag; ta["away_gc"] += hg
        ta["gf_series"].append(ag); ta["gc_series"].append(hg); ta["pace_series"].append(hg + ag)

        if diff > 0:
            th["pg"] += 1; th["pts"] += 2; th["home_pts"] += 2; th["form"].append("G")
            ta["pp"] += 1; ta["form"].append("P")
            if abs(diff) <= 3:
                th["close_g"] += 1; ta["close_p"] += 1
            if abs(diff) >= 10:
                th["blowout_g"] += 1; ta["blowout_p"] += 1
        elif diff < 0:
            ta["pg"] += 1; ta["pts"] += 2; ta["away_pts"] += 2; ta["form"].append("G")
            th["pp"] += 1; th["form"].append("P")
            if abs(diff) <= 3:
                ta["close_g"] += 1; th["close_p"] += 1
            if abs(diff) >= 10:
                ta["blowout_g"] += 1; th["blowout_p"] += 1
        else:
            th["pe"] += 1; th["pts"] += 1; th["home_pts"] += 1; th["form"].append("E")
            ta["pe"] += 1; ta["pts"] += 1; ta["away_pts"] += 1; ta["form"].append("E")
            th["close_e"] += 1; ta["close_e"] += 1

        th["matches"].append({
            "jornada": j, "date": m.get("date", ""), "venue": m.get("venue", ""),
            "loc": "Local", "opponent": a, "opponent_short": SHORT_NAMES.get(a, a),
            "gf": hg, "gc": ag, "diff": diff,
            "result": "G" if diff > 0 else ("E" if diff == 0 else "P"),
            "is_close": abs(diff) <= 3,
        })
        ta["matches"].append({
            "jornada": j, "date": m.get("date", ""), "venue": m.get("venue", ""),
            "loc": "Visitante", "opponent": h, "opponent_short": SHORT_NAMES.get(h, h),
            "gf": ag, "gc": hg, "diff": -diff,
            "result": "G" if diff < 0 else ("E" if diff == 0 else "P"),
            "is_close": abs(diff) <= 3,
        })

    ranked = sorted(teams.values(), key=lambda d: (d["pts"], d["dif"], d["gf"]), reverse=True)
    n_teams = len(ranked)
    pos_map = {d["team"]: i + 1 for i, d in enumerate(ranked)}

    for idx, d in enumerate(ranked, 1):
        pj = max(1, d["pj"])
        hpj = max(1, d["home_pj"])
        apj = max(1, d["away_pj"])
        d["pos"] = idx
        d["n_teams"] = n_teams
        d["pts_pct"] = round(d["pts"] / (2 * pj) * 100, 1)
        d["gf_avg"] = round(d["gf"] / pj, 2)
        d["gc_avg"] = round(d["gc"] / pj, 2)
        d["dif_avg"] = round(d["dif"] / pj, 2)
        d["pace_avg"] = round(mean(d["pace_series"]), 2) if d["pace_series"] else 0.0
        d["gf_sd"] = round(pstdev(d["gf_series"]), 2) if len(d["gf_series"]) > 1 else 0.0
        d["gc_sd"] = round(pstdev(d["gc_series"]), 2) if len(d["gc_series"]) > 1 else 0.0
        d["gf_min"] = min(d["gf_series"]) if d["gf_series"] else 0
        d["gf_max"] = max(d["gf_series"]) if d["gf_series"] else 0
        d["gc_min"] = min(d["gc_series"]) if d["gc_series"] else 0
        d["gc_max"] = max(d["gc_series"]) if d["gc_series"] else 0
        d["games_30_gf"] = sum(1 for x in d["gf_series"] if x >= 30)
        d["games_23_gc"] = sum(1 for x in d["gc_series"] if x <= 23)
        d["games_30_gc"] = sum(1 for x in d["gc_series"] if x >= 30)
        d["home_gf_avg"] = round(d["home_gf"] / hpj, 2)
        d["home_gc_avg"] = round(d["home_gc"] / hpj, 2)
        d["away_gf_avg"] = round(d["away_gf"] / apj, 2)
        d["away_gc_avg"] = round(d["away_gc"] / apj, 2)
        d["last5"] = "".join(d["form"][-5:])
        d["matches"].sort(key=lambda x: x["jornada"])
        for m_item in d["matches"]:
            m_item["opp_pos"] = pos_map.get(m_item["opponent"], 0)
            m_item["opp_n_teams"] = n_teams

        a1_matches = [m_item for m_item in d["matches"] if m_item["opponent"] not in WINLESS_BOTTOM_TEAMS]
        a1_pj = max(1, len(a1_matches))
        a1_gf = sum(m_item["gf"] for m_item in a1_matches)
        a1_gc = sum(m_item["gc"] for m_item in a1_matches)
        a1_pts = sum(2 if m_item["diff"] > 0 else (1 if m_item["diff"] == 0 else 0) for m_item in a1_matches)
        d["a1_pj"] = len(a1_matches)
        d["a1_pts_pct"] = round(a1_pts / (2 * a1_pj) * 100, 1)
        d["a1_gf_avg"] = round(a1_gf / a1_pj, 2)
        d["a1_gc_avg"] = round(a1_gc / a1_pj, 2)
        d["a1_dif_avg"] = round((a1_gf - a1_gc) / a1_pj, 2)

    played_matches = [m for m in matches if m["home_goals"] is not None and m["away_goals"] is not None]
    tot_goals = sum(m["home_goals"] + m["away_goals"] for m in played_matches)
    n_m = max(1, len(played_matches))

    return {
        "group_id": group_id,
        "group_name": group_name,
        "comp_name": comp_name,
        "url": url,
        "total_matches": len(matches),
        "played_matches": len(played_matches),
        "avg_total_goals": round(tot_goals / n_m, 2),
        "avg_team_goals": round(tot_goals / (2 * n_m), 2),
        "standings": ranked,
        "matches": matches,
    }


def compute_h2h_phase1(phase1_groups: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    h2h_list = []
    target_set = set(TARGET_TEAMS)
    for g in phase1_groups:
        pairs: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        for m in g["matches"]:
            if m["home"] in target_set and m["away"] in target_set and m["home_goals"] is not None:
                pair = tuple(sorted([m["home"], m["away"]]))
                pairs.setdefault(pair, []).append(m)
        for (t1, t2), mlist in pairs.items():
            t1_pts = t2_pts = t1_gf = t2_gf = 0
            games_str = []
            for m in sorted(mlist, key=lambda x: x["jornada"]):
                hg, ag = m["home_goals"], m["away_goals"]
                games_str.append(f"J{m['jornada']}: {SHORT_NAMES.get(m['home'], m['home'])} {hg}–{ag} {SHORT_NAMES.get(m['away'], m['away'])}")
                if m["home"] == t1:
                    t1_gf += hg; t2_gf += ag
                    if hg > ag: t1_pts += 2
                    elif hg < ag: t2_pts += 2
                    else: t1_pts += 1; t2_pts += 1
                else:
                    t2_gf += hg; t1_gf += ag
                    if hg > ag: t2_pts += 2
                    elif hg < ag: t1_pts += 2
                    else: t1_pts += 1; t2_pts += 1
            diff = t1_gf - t2_gf
            if t1_pts > t2_pts or (t1_pts == t2_pts and diff > 0):
                winner = SHORT_NAMES.get(t1, t1)
                margin_txt = f"{t1_pts}-{t2_pts} pts ({t1_gf}-{t2_gf}, {diff:+d})"
            elif t2_pts > t1_pts or (t2_pts == t1_pts and diff < 0):
                winner = SHORT_NAMES.get(t2, t2)
                margin_txt = f"{t2_pts}-{t1_pts} pts ({t2_gf}-{t1_gf}, {-diff:+d})"
            else:
                winner = "Empate total"
                margin_txt = f"{t1_pts}-{t2_pts} pts ({t1_gf}-{t2_gf})"
            h2h_list.append({
                "group_name": g["group_name"],
                "team_a": t1,
                "team_a_short": SHORT_NAMES.get(t1, t1),
                "team_b": t2,
                "team_b_short": SHORT_NAMES.get(t2, t2),
                "games": games_str,
                "winner": winner,
                "summary": margin_txt,
            })
    return h2h_list


def run_phase2_simulation(
    phase2_matches: List[Dict[str, Any]],
    n_sims: int = 25000,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Tuple[float, float]]]:
    base = 26.5
    prior_cal: Dict[str, Tuple[float, float]] = {
        "Mgc Mutua Handol Ribes Ecoclean": (3.5, -3.5),
        "Handbol Sant Quirze Verd": (2.8, -1.6),
        "Mubak BM la Roca": (-0.8, -3.5),
        "Club Handbol Igualada A": (3.3, 0.8),
        "Ceh Vendrell": (0.5, -1.2),
        "Llibreria Barbus Handbol Cooperativa Sant Boi A": (-3.5, -3.5),
        "Unio Esportiva Sarrià": (-4.2, 1.8),
        "Handbol Poblenou Blanc": (-2.3, 4.7),
    }

    p2_stats = {t: {"pj": 0, "gf": 0, "gc": 0, "exp_gf": 0.0, "exp_gc": 0.0} for t in TARGET_TEAMS}
    for m in phase2_matches:
        hg, ag = m.get("home_goals"), m.get("away_goals")
        if hg is not None and ag is not None:
            h, a = m["home"], m["away"]
            exp_h = base + prior_cal[h][0] + prior_cal[a][1] + 0.7
            exp_a = base + prior_cal[a][0] + prior_cal[h][1] - 0.7
            p2_stats[h]["pj"] += 1; p2_stats[h]["gf"] += hg; p2_stats[h]["gc"] += ag
            p2_stats[h]["exp_gf"] += exp_h; p2_stats[h]["exp_gc"] += exp_a
            p2_stats[a]["pj"] += 1; p2_stats[a]["gf"] += ag; p2_stats[a]["gc"] += hg
            p2_stats[a]["exp_gf"] += exp_a; p2_stats[a]["exp_gc"] += exp_h

    live_cal: Dict[str, Tuple[float, float]] = {}
    for t in TARGET_TEAMS:
        off0, def0 = prior_cal[t]
        pj2 = p2_stats[t]["pj"]
        if pj2 > 0:
            w = min(0.65, pj2 / (pj2 + 8.0))
            off_delta = (p2_stats[t]["gf"] - p2_stats[t]["exp_gf"]) / pj2
            def_delta = (p2_stats[t]["gc"] - p2_stats[t]["exp_gc"]) / pj2
            live_cal[t] = (round(off0 + w * off_delta, 2), round(def0 + w * def_delta, 2))
        else:
            live_cal[t] = (off0, def0)

    random.seed(42)
    pos_counts = {t: [0] * 8 for t in TARGET_TEAMS}
    pts_sum = {t: 0.0 for t in TARGET_TEAMS}
    dif_sum = {t: 0.0 for t in TARGET_TEAMS}

    match_accum = {idx: {"w_h": 0, "d": 0, "w_a": 0, "hg_sum": 0.0, "ag_sum": 0.0} for idx in range(len(phase2_matches))}

    for _ in range(n_sims):
        tb = {t: [0, 0, 0] for t in TARGET_TEAMS}
        for idx, m in enumerate(phase2_matches):
            h, a = m["home"], m["away"]
            if m.get("home_goals") is not None and m.get("away_goals") is not None:
                hg, ag = int(m["home_goals"]), int(m["away_goals"])
            else:
                mh = base + live_cal[h][0] + live_cal[a][1] + 0.7
                ma = base + live_cal[a][0] + live_cal[h][1] - 0.7
                hg = max(10, round(random.gauss(mh, 4.5)))
                ag = max(10, round(random.gauss(ma, 4.5)))

            tb[h][1] += hg; tb[h][2] += ag
            tb[a][1] += ag; tb[a][2] += hg
            acc = match_accum[idx]
            acc["hg_sum"] += hg; acc["ag_sum"] += ag
            if hg > ag:
                tb[h][0] += 2; acc["w_h"] += 1
            elif ag > hg:
                tb[a][0] += 2; acc["w_a"] += 1
            else:
                tb[h][0] += 1; tb[a][0] += 1; acc["d"] += 1

        rk = sorted(TARGET_TEAMS, key=lambda t: (tb[t][0], tb[t][1] - tb[t][2], tb[t][1]), reverse=True)
        for pos_idx, t in enumerate(rk):
            pos_counts[t][pos_idx] += 1
            pts_sum[t] += tb[t][0]
            dif_sum[t] += (tb[t][1] - tb[t][2])

    projections = []
    for t in sorted(TARGET_TEAMS, key=lambda x: pts_sum[x], reverse=True):
        off_v, def_v = live_cal[t]
        projections.append({
            "team": t,
            "short_name": SHORT_NAMES.get(t, t),
            "power_off": off_v,
            "power_def": def_v,
            "power_net": round(off_v - def_v, 2),
            "exp_pts": round(pts_sum[t] / n_sims, 1),
            "exp_dif": round(dif_sum[t] / n_sims, 1),
            "prob_1st": round(pos_counts[t][0] / n_sims * 100, 1),
            "prob_top2": round(sum(pos_counts[t][:2]) / n_sims * 100, 1),
            "prob_top3": round(sum(pos_counts[t][:3]) / n_sims * 100, 1),
            "prob_top4": round(sum(pos_counts[t][:4]) / n_sims * 100, 1),
            "pos_dist": [round(c / n_sims * 100, 1) for c in pos_counts[t]],
        })

    enriched_schedule = []
    for idx, m in enumerate(phase2_matches):
        acc = match_accum[idx]
        eh = round(acc["hg_sum"] / n_sims, 1)
        ea = round(acc["ag_sum"] / n_sims, 1)
        p_wh = round(acc["w_h"] / n_sims * 100, 1)
        p_d = round(acc["d"] / n_sims * 100, 1)
        p_wa = round(acc["w_a"] / n_sims * 100, 1)
        item = dict(m)
        item["home_short"] = SHORT_NAMES.get(m["home"], m["home"])
        item["away_short"] = SHORT_NAMES.get(m["away"], m["away"])
        item["exp_home_goals"] = eh
        item["exp_away_goals"] = ea
        item["prob_home_win"] = p_wh
        item["prob_draw"] = p_d
        item["prob_away_win"] = p_wa
        item["played"] = (m.get("home_goals") is not None and m.get("away_goals") is not None)

        if m["home"] == OUR_TEAM or m["away"] == OUR_TEAM:
            is_home = (m["home"] == OUR_TEAM)
            ig_win = p_wh if is_home else p_wa
            ig_loss = p_wa if is_home else p_wh
            if ig_win >= 80:
                comp_tag = "Favorito claro"
                comp_level = "favorable"
            elif ig_win >= 58:
                comp_tag = "Ligero favorito"
                comp_level = "moderate-fav"
            elif ig_win >= 36:
                comp_tag = "Partido igualado"
                comp_level = "tossup"
            else:
                comp_tag = "Rival muy exigente"
                comp_level = "hard"
            item["ig_is_home"] = is_home
            item["ig_opponent"] = m["away"] if is_home else m["home"]
            item["ig_opponent_short"] = SHORT_NAMES.get(item["ig_opponent"], item["ig_opponent"])
            item["ig_win_prob"] = ig_win
            item["ig_draw_prob"] = p_d
            item["ig_loss_prob"] = ig_loss
            item["ig_exp_gf"] = eh if is_home else ea
            item["ig_exp_gc"] = ea if is_home else eh
            item["competitiveness_tag"] = comp_tag
            item["competitiveness_level"] = comp_level

        enriched_schedule.append(item)

    return projections, enriched_schedule, live_cal
