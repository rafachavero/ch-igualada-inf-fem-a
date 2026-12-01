"""
Script de sincronización automática semanal (ejecutado cada lunes por GitHub Actions).
Extrae en vivo de iSquad / FCH la Segunda Fase - Sèrie A1 - Grup B (id=1041165):
  1) Resultados reales disputados en las 14 jornadas (#v=calendario -> Tabla)
  2) Goleadoras en vivo de la 2ª Fase (#v=goleadoras)
Recalcula clasificación oficial, ratings dinámicos, 25.000 simulaciones Monte Carlo
y ficha automática del próximo rival para el entrenador del CH Igualada Infantil Femení A.
"""
from __future__ import annotations
import asyncio
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

from playwright.async_api import async_playwright

from analytics_engine import (
    OUR_TEAM, TARGET_TEAMS, SHORT_NAMES,
    compute_group_standings, run_phase2_simulation
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_JSON = BASE_DIR / "data" / "dashboard_data.json"
DATA_JS = BASE_DIR / "data" / "dashboard_data.js"

ISQUAD_CALENDARIO_URL = (
    "https://resultadosbalonmano.isquad.es/maqueta/"
    "#v=calendario&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1041165"
)
ISQUAD_GOLEADORAS_URL = (
    "https://resultadosbalonmano.isquad.es/maqueta/"
    "#v=goleadoras&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1041165"
)

SCORE_RE = re.compile(r"^\s*(\d{1,2})\s*[-:]\s*(\d{1,2})\s*$")


def normalize_team_name(raw: str) -> str:
    clean = " ".join(raw.split()).strip()
    for official in TARGET_TEAMS:
        if official.lower() == clean.lower():
            return official
        if official.lower() in clean.lower() or clean.lower() in official.lower():
            return official
    return clean


async def wait_isquad_ready(page) -> None:
    loading = page.get_by_text("Cargando datos reales…")
    if await loading.count() > 0:
        try:
            await loading.first.wait_for(state="hidden", timeout=20000)
        except Exception:
            pass
    await page.wait_for_timeout(1200)


async def scrape_phase2_live() -> tuple[list[dict], list[dict]]:
    scraped_scores: list[dict] = []
    scorers_live: list[dict] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 950}, locale="es-ES")
        page = await context.new_page()

        # 1. Calendario -> vista Tabla (las 14 jornadas completas)
        await page.goto(ISQUAD_CALENDARIO_URL, wait_until="domcontentloaded", timeout=30000)
        await wait_isquad_ready(page)

        tabla_btn = page.locator("main button", has_text=re.compile(r"^Tabla$"))
        if await tabla_btn.count() > 0:
            await tabla_btn.first.click()
            await page.wait_for_timeout(1200)

        # Extraer todas las filas con botón "<Local> contra <Visitante>"
        extracted = await page.evaluate(
            """() => {
                const results = [];
                const rows = document.querySelectorAll('main tr');
                let currentJornada = null;
                for (const row of rows) {
                    const prevHeading = row.closest('table')?.previousElementSibling?.innerText || '';
                    const jMatch = prevHeading.match(/Jornada\\s+(\\d+)/i);
                    if (jMatch) currentJornada = parseInt(jMatch[1], 10);

                    const btn = row.querySelector('button[aria-label*=" contra "], button');
                    const tds = Array.from(row.querySelectorAll('td')).map(td => td.innerText.trim());
                    if (!btn || tds.length < 2) continue;

                    const aria = btn.getAttribute('aria-label') || btn.innerText || '';
                    results.push({
                        jornada: currentJornada,
                        aria: aria.replace(/\\s+/g, ' ').trim(),
                        cells: tds
                    });
                }
                return results;
            }"""
        )

        for row in extracted:
            aria = row.get("aria", "")
            if " contra " not in aria:
                continue
            parts = aria.split(" contra ", 1)
            home = normalize_team_name(parts[0])
            away = normalize_team_name(parts[1])
            score_cell = row["cells"][1] if len(row["cells"]) > 1 else ""
            m_score = SCORE_RE.match(score_cell)
            hg = int(m_score.group(1)) if m_score else None
            ag = int(m_score.group(2)) if m_score else None
            venue = row["cells"][3] if len(row["cells"]) > 3 else ""
            scraped_scores.append({
                "jornada": row.get("jornada"),
                "home": home,
                "away": away,
                "home_goals": hg,
                "away_goals": ag,
                "venue": venue,
            })

        # 2. Goleadoras en vivo de la 2ª Fase
        await page.goto(ISQUAD_GOLEADORAS_URL, wait_until="domcontentloaded", timeout=30000)
        await wait_isquad_ready(page)
        scorers_live = await page.evaluate(
            """() => {
                const out = [];
                const rows = document.querySelectorAll('main table tr');
                for (const r of rows) {
                    const cells = Array.from(r.querySelectorAll('td')).map(c => c.innerText.trim().replace(/\\s+/g, ' '));
                    if (cells.length >= 4) {
                        out.push({
                            player: cells[0],
                            goals: parseInt(cells[1], 10) || 0,
                            pj: parseInt(cells[2], 10) || 0,
                            avg: cells[3]
                        });
                    }
                }
                return out.slice(0, 30);
            }"""
        )

        await browser.close()

    return scraped_scores, scorers_live


async def main() -> None:
    if not DATA_JSON.exists():
        raise FileNotFoundError(f"No existe {DATA_JSON}. Ejecuta primero build_initial_data.py.")

    dataset = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    schedule = dataset["phase2"]["schedule"]

    scraped_scores, scorers_live = await scrape_phase2_live()
    print(f"[iSquad Sync] Filas de calendario leídas: {len(scraped_scores)} | Goleadoras 2ªF: {len(scorers_live)}")

    # Cruzar resultados reales leídos con el calendario oficial
    score_lookup = {(r["home"], r["away"]): r for r in scraped_scores}
    updated_count = 0
    raw_p2_matches = []
    for m in schedule:
        base_m = {
            "jornada": m["jornada"],
            "date": m["date"],
            "home": m["home"],
            "away": m["away"],
            "home_goals": m.get("home_goals"),
            "away_goals": m.get("away_goals"),
            "venue": m.get("venue", ""),
        }
        live = score_lookup.get((m["home"], m["away"]))
        if live and live["home_goals"] is not None and live["away_goals"] is not None:
            if base_m["home_goals"] != live["home_goals"] or base_m["away_goals"] != live["away_goals"]:
                updated_count += 1
            base_m["home_goals"] = live["home_goals"]
            base_m["away_goals"] = live["away_goals"]
            if live.get("venue"):
                base_m["venue"] = live["venue"]
        raw_p2_matches.append(base_m)

    # Recalcular clasificación oficial 2ª Fase y simulación Monte Carlo
    p2_live = compute_group_standings(
        "1041165",
        "Segunda Fase - Sèrie A1 - Grup B",
        "Lliga Catalana Infantil Femenina",
        dataset["metadata"]["urls"]["phase2_grup_b"],
        raw_p2_matches,
    )
    if not p2_live["standings"]:
        p2_live["standings"] = [
            {
                "pos": i + 1, "team": t, "short_name": SHORT_NAMES[t],
                "pj": 0, "pg": 0, "pe": 0, "pp": 0, "pts": 0,
                "gf": 0, "gc": 0, "dif": 0, "gf_avg": 0.0, "gc_avg": 0.0, "dif_avg": 0.0, "last5": "—"
            }
            for i, t in enumerate(TARGET_TEAMS)
        ]

    projections, enriched_schedule, _ = run_phase2_simulation(raw_p2_matches, n_sims=25000)
    proj_map = {p["team"]: p for p in projections}

    for team_entry in dataset["teams"]:
        team_entry["projection"] = proj_map[team_entry["team"]]
    dataset["teams"].sort(key=lambda x: x["projection"]["exp_pts"], reverse=True)

    ig_schedule = [m for m in enriched_schedule if m["home"] == OUR_TEAM or m["away"] == OUR_TEAM]
    next_match = next((m for m in ig_schedule if not m["played"]), ig_schedule[-1])

    now_madrid = datetime.now(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d %H:%M CET")
    dataset["metadata"]["last_updated"] = now_madrid
    dataset["phase2"]["played_matches"] = p2_live["played_matches"]
    dataset["phase2"]["standings"] = p2_live["standings"]
    dataset["phase2"]["projections"] = projections
    dataset["phase2"]["schedule"] = enriched_schedule
    dataset["phase2"]["igualada_schedule"] = ig_schedule
    dataset["phase2"]["next_match"] = next_match
    dataset["phase2"]["scorers_live"] = scorers_live

    json_str = json.dumps(dataset, ensure_ascii=False, indent=2)
    DATA_JSON.write_text(json_str, encoding="utf-8")
    DATA_JS.write_text(f"window.DASHBOARD_DATA = {json_str};\n", encoding="utf-8")
    print(f"[OK] Sincronización completada ({now_madrid}). Nuevos marcadores actualizados: {updated_count}.")


if __name__ == "__main__":
    asyncio.run(main())
