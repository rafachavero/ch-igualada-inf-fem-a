"""
Script de sincronización automática semanal (ejecutado cada lunes por GitHub Actions).
Extrae en vivo de iSquad / FCH la Segunda Fase - Sèrie A1 - Grup B (id=1041165):
  1) Resultados reales disputados y horarios/pabellones confirmados en las 14 jornadas (#v=calendario -> Tabla)
  2) Goleadoras en vivo de la 2ª Fase (#v=goleadoras)
Recalcula clasificación oficial, ratings dinámicos, 25.000 simulaciones Monte Carlo
y ficha automática del próximo rival para el entrenador del CH Igualada Infantil Femení A.
"""
from __future__ import annotations
import asyncio
import json
import os
import re
import subprocess
import sys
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

ISQUAD_BASE_URL = "https://resultadosbalonmano.isquad.es/maqueta/"
ISQUAD_CALENDARIO_HASH = "#v=calendario&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1041165"
ISQUAD_GOLEADORAS_HASH = "#v=goleadoras&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1041165"
ISQUAD_CALENDARIO_URL = f"{ISQUAD_BASE_URL}{ISQUAD_CALENDARIO_HASH}"
ISQUAD_GOLEADORAS_URL = f"{ISQUAD_BASE_URL}{ISQUAD_GOLEADORAS_HASH}"

SCORE_RE = re.compile(r"^\s*(\d{1,2})\s*[-:–]\s*(\d{1,2})\s*$")
DATE_EXTRACT_RE = re.compile(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})")
TIME_EXTRACT_RE = re.compile(r"(\d{1,2}:\d{2})")

BLOCKED_TRACKER_PATTERNS = (
    "google-analytics.com",
    "googletagmanager.com",
    "doubleclick.net",
    "googlesyndication.com",
    "facebook.net",
    "clarity.ms",
)

CHROME_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def normalize_team_name(raw: str) -> str:
    clean = " ".join(raw.split()).strip()
    for official in TARGET_TEAMS:
        if official.lower() == clean.lower():
            return official
        if official.lower() in clean.lower() or clean.lower() in official.lower():
            return official
    return clean


def normalize_date_time(raw_cell: str) -> str | None:
    if not raw_cell or "confirmar" in raw_cell.lower():
        return None
    m_date = DATE_EXTRACT_RE.search(raw_cell)
    if not m_date:
        return None
    dd = m_date.group(1).zfill(2)
    mm = m_date.group(2).zfill(2)
    yyyy = m_date.group(3)
    m_time = TIME_EXTRACT_RE.search(raw_cell)
    if m_time:
        return f"{dd}-{mm}-{yyyy} · {m_time.group(1)}"
    return f"{dd}-{mm}-{yyyy}"


async def wait_isquad_ready(page) -> None:
    try:
        await page.wait_for_selector("main", timeout=60000)
    except Exception:
        pass
    loading = page.get_by_text("Cargando datos reales")
    if await loading.count() > 0:
        try:
            await loading.first.wait_for(state="hidden", timeout=35000)
        except Exception:
            pass
    await page.wait_for_timeout(1800)


async def _scrape_once() -> tuple[list[dict], list[dict]]:
    scraped_scores: list[dict] = []
    scorers_live: list[dict] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        context = await browser.new_context(
            viewport={"width": 1280, "height": 950},
            locale="es-ES",
            user_agent=CHROME_UA,
            ignore_https_errors=True,
        )

        async def _route_handler(route):
            url = route.request.url.lower()
            if any(pat in url for pat in BLOCKED_TRACKER_PATTERNS):
                await route.abort()
            else:
                await route.continue_()

        await context.route("**/*", _route_handler)
        page = await context.new_page()

        try:
            # 1. Calendario -> vista Tabla (las 14 jornadas completas)
            await page.goto(ISQUAD_CALENDARIO_URL, wait_until="commit", timeout=90000)
            await wait_isquad_ready(page)

            tabla_btn = page.locator("main button", has_text=re.compile(r"^Tabla$", re.I))
            try:
                await tabla_btn.first.wait_for(state="visible", timeout=25000)
                await tabla_btn.first.click()
                await page.wait_for_timeout(1800)
            except Exception:
                pass

            # Esperar a que las filas de tabla estén renderizadas en el DOM
            try:
                await page.wait_for_selector("main tr td", timeout=25000)
            except Exception:
                pass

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
                date_cell = row["cells"][2] if len(row["cells"]) > 2 else ""
                venue_cell = row["cells"][3] if len(row["cells"]) > 3 else ""
                m_score = SCORE_RE.match(score_cell)
                hg = int(m_score.group(1)) if m_score else None
                ag = int(m_score.group(2)) if m_score else None
                norm_dt = normalize_date_time(date_cell)
                clean_venue = venue_cell if (venue_cell and "confirmar" not in venue_cell.lower()) else ""
                scraped_scores.append({
                    "jornada": row.get("jornada"),
                    "home": home,
                    "away": away,
                    "home_goals": hg,
                    "away_goals": ag,
                    "date": norm_dt,
                    "venue": clean_venue,
                })

            # 2. Goleadoras en vivo de la 2ª Fase (cambio de hash dentro de la SPA)
            await page.evaluate("(h) => { window.location.hash = h; }", ISQUAD_GOLEADORAS_HASH)
            await page.wait_for_timeout(1500)
            await wait_isquad_ready(page)

            scorers_live = await page.evaluate(
                """() => {
                    const out = [];
                    const rows = document.querySelectorAll('main table tr');
                    for (const r of rows) {
                        const cells = Array.from(r.querySelectorAll('td')).map(c => c.innerText.trim().replace(/\\s+/g, ' '));
                        if (cells.length >= 4) {
                            const hasTeamCol = cells.length >= 5 && isNaN(parseInt(cells[1], 10));
                            out.push({
                                player: cells[0],
                                team: hasTeamCol ? cells[1] : "",
                                goals: parseInt(hasTeamCol ? cells[2] : cells[1], 10) || 0,
                                pj: parseInt(hasTeamCol ? cells[3] : cells[2], 10) || 0,
                                avg: hasTeamCol ? cells[4] : cells[3]
                            });
                        }
                    }
                    return out.slice(0, 30);
                }"""
            )
        finally:
            await browser.close()

    if not scraped_scores:
        raise RuntimeError("No se extrajeron filas del calendario de iSquad (posible carga incompleta de la SPA).")

    return scraped_scores, scorers_live


async def scrape_phase2_live(max_retries: int = 3) -> tuple[list[dict], list[dict]]:
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            print(f"[iSquad Sync] Intento {attempt}/{max_retries} conectando a iSquad...")
            return await _scrape_once()
        except Exception as exc:
            last_err = exc
            print(f"[WARN] Intento {attempt}/{max_retries} falló: {exc}")
            if attempt < max_retries:
                await asyncio.sleep(5 * attempt)
    assert last_err is not None
    raise last_err


def apply_phase2_updates(
    dataset: dict,
    scraped_scores: list[dict],
    scorers_live: list[dict] | None = None,
) -> int:
    schedule = dataset["phase2"]["schedule"]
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
        if live:
            if live.get("date"):
                base_m["date"] = live["date"]
            if live.get("venue"):
                base_m["venue"] = live["venue"]
            if live.get("home_goals") is not None and live.get("away_goals") is not None:
                if base_m["home_goals"] != live["home_goals"] or base_m["away_goals"] != live["away_goals"]:
                    updated_count += 1
                base_m["home_goals"] = live["home_goals"]
                base_m["away_goals"] = live["away_goals"]
        raw_p2_matches.append(base_m)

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
    if scorers_live:
        dataset["phase2"]["scorers_live"] = scorers_live

    json_str = json.dumps(dataset, ensure_ascii=False, indent=2)
    DATA_JSON.write_text(json_str, encoding="utf-8")
    DATA_JS.write_text(f"window.DASHBOARD_DATA = {json_str};\n", encoding="utf-8")
    print(f"[OK] Sincronización local completada ({now_madrid}). Nuevos marcadores actualizados: {updated_count}.")
    return updated_count


def publish_to_github_if_local() -> None:
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true" or "--no-push" in sys.argv:
        return

    print("[GitHub] Subiendo datos actualizados a GitHub Pages...")
    try:
        subprocess.run(
            ["git", "add", "data/dashboard_data.json", "data/dashboard_data.js"],
            cwd=BASE_DIR,
            check=True,
        )
        diff_res = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=BASE_DIR)
        if diff_res.returncode == 0:
            print("[GitHub] No hay cambios pendientes de subir.")
            return

        now_str = datetime.now(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d %H:%M")
        subprocess.run(
            ["git", "commit", "-m", f"chore(sync): actualizacion iSquad ({now_str})"],
            cwd=BASE_DIR,
            check=True,
        )
        subprocess.run(
            ["git", "pull", "--rebase", "--autostash", "origin", "main"],
            cwd=BASE_DIR,
            check=True,
        )
        subprocess.run(
            ["git", "push", "origin", "main"],
            cwd=BASE_DIR,
            check=True,
        )
        print(
            "\n============================================================\n"
            "[OK] PUBLICADO EN GITHUB PAGES!\n"
            "En ~25 segundos estara visible en:\n"
            "  https://rafachavero.github.io/ch-igualada-inf-fem-a/\n"
            "(Recuerda pulsar Ctrl + F5 en el navegador para refrescar)\n"
            "============================================================"
        )
    except Exception as exc:
        print(f"[WARN] Los datos locales se actualizaron, pero fallo git push: {exc}")


async def main() -> None:
    if not DATA_JSON.exists():
        raise FileNotFoundError(f"No existe {DATA_JSON}. Ejecuta primero build_initial_data.py.")

    dataset = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    scraped_scores, scorers_live = await scrape_phase2_live()
    print(f"[iSquad Sync] Filas de calendario leídas: {len(scraped_scores)} | Goleadoras 2ªF: {len(scorers_live)}")
    apply_phase2_updates(dataset, scraped_scores, scorers_live)
    publish_to_github_if_local()


if __name__ == "__main__":
    asyncio.run(main())
