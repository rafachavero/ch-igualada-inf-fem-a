(function () {
  "use strict";

  const charts = {};
  let DATA = null;
  let overviewMode = "raw"; // 'raw' | 'a1'
  let quadrantMode = "raw"; // 'raw' | 'a1'
  let selectedScoutingTeam = null;
  let simScores = {}; // idx -> { hg, ag }

  function fmtNum(n, dec = 2) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    return Number(n).toFixed(dec).replace(".", ",");
  }

  function fmtSign(n, dec = 2) {
    const val = Number(n);
    const s = val > 0 ? "+" : "";
    return s + fmtNum(val, dec);
  }

  function renderFormPills(str) {
    if (!str || str === "—") return '<span class="muted">—</span>';
    return str
      .split("")
      .map((ch) => `<span class="form-pill form-${ch}">${ch}</span>`)
      .join("");
  }

  function getThemeColors() {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    return {
      text: isLight ? "#0f172a" : "#e2e8f0",
      muted: isLight ? "#475569" : "#94a3b8",
      grid: isLight ? "rgba(148, 163, 184, 0.28)" : "rgba(148, 163, 184, 0.14)",
      avgLine: isLight ? "rgba(15, 23, 42, 0.55)" : "rgba(248, 250, 252, 0.45)",
    };
  }

  async function loadData() {
    try {
      const resp = await fetch("data/dashboard_data.json", { cache: "no-store" });
      if (resp.ok) {
        return await resp.json();
      }
    } catch (_) {
      // Fallback offline file:// mode via data/dashboard_data.js
    }
    if (window.DASHBOARD_DATA) return window.DASHBOARD_DATA;
    throw new Error("No se pudo cargar data/dashboard_data.json");
  }

  function initTabs() {
    const btns = document.querySelectorAll(".tab-btn");
    const panels = document.querySelectorAll(".tab-panel");
    btns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-tab");
        btns.forEach((b) => b.classList.toggle("active", b === btn));
        panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));
        // Resize charts smoothly on tab switch
        Object.values(charts).forEach((ch) => ch && ch.resize());
      });
    });
  }

  function initThemeAndPrint() {
    const saved = localStorage.getItem("chi_theme");
    if (saved === "light" || saved === "dark") {
      document.documentElement.setAttribute("data-theme", saved);
    }
    document.getElementById("theme-toggle").addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", cur);
      localStorage.setItem("chi_theme", cur);
      renderAllCharts();
    });
    document.getElementById("print-btn").addEventListener("click", () => window.print());
  }

  function getTeamObj(teamName) {
    return DATA.teams.find((t) => t.team === teamName);
  }

  /* ================= TAB 1: OVERVIEW & NEXT RIVAL ================= */
  function renderHeroKPIs() {
    const ig = getTeamObj(DATA.metadata.our_team);
    const p1 = ig.phase1;
    const proj = ig.projection;
    const avg = DATA.group_averages_phase1;

    const kpis = [
      {
        label: "Capacidad Ofensiva (1ª Fase)",
        value: `${fmtNum(p1.gf_avg)} GF`,
        delta: `${fmtSign(p1.gf_avg - avg.gf_avg)} vs media grupo · 2º de 8 (${fmtNum(p1.a1_gf_avg)} vs A1)`,
        cls: "delta-pos",
      },
      {
        label: "Solidez Defensiva · Foco Crítico",
        value: `${fmtNum(p1.gc_avg)} GC`,
        delta: `Local: ${fmtNum(p1.home_gc_avg)} GC · Visitante: ${fmtNum(p1.away_gc_avg)} GC (6º de 8)`,
        cls: "delta-neg",
      },
      {
        label: "Ritmo e Intercambio",
        value: `${fmtNum(p1.pace_avg, 1)} gol/PJ`,
        delta: `1º en ritmo (+${fmtNum(p1.pace_avg - avg.pace_avg, 1)} vs media) · Dif ${fmtSign(p1.dif_avg)}/PJ`,
        cls: "delta-warn",
      },
      {
        label: "Pronóstico 2ª Fase (14 PJ)",
        value: `${fmtNum(proj.exp_pts, 1)} pts`,
        delta: `Top-4: ${fmtNum(proj.prob_top4, 1)}% · Top-2: ${fmtNum(proj.prob_top2, 1)}% · 1º: ${fmtNum(proj.prob_1st, 1)}%`,
        cls: "delta-pos",
      },
    ];

    document.getElementById("hero-kpis").innerHTML = kpis
      .map(
        (k) => `
        <div class="kpi-card">
          <div class="kpi-label">${k.label}</div>
          <div class="kpi-value">${k.value}</div>
          <div class="kpi-delta ${k.cls}">${k.delta}</div>
        </div>`
      )
      .join("");
  }

  function initJornadaPrepSelector() {
    const sel = document.getElementById("jornada-prep-select");
    const igSched = DATA.phase2.igualada_schedule;
    const nextJ = DATA.phase2.next_match ? DATA.phase2.next_match.jornada : 1;

    sel.innerHTML = igSched
      .map((m) => {
        const locTxt = m.ig_is_home ? "Local" : "Visit.";
        const statusTxt = m.played ? `Final: ${m.home_goals}-${m.away_goals}` : m.date;
        const selected = m.jornada === nextJ ? "selected" : "";
        return `<option value="${m.jornada}" ${selected}>J${m.jornada} (${locTxt}) vs ${m.ig_opponent_short} · ${statusTxt}</option>`;
      })
      .join("");

    sel.addEventListener("change", () => renderMatchPrep(Number(sel.value)));
    renderMatchPrep(nextJ);
  }

  function renderMatchPrep(jornadaNum) {
    const m = DATA.phase2.igualada_schedule.find((x) => x.jornada === jornadaNum) || DATA.phase2.igualada_schedule[0];
    const ig = getTeamObj(DATA.metadata.our_team);
    const opp = getTeamObj(m.ig_opponent);
    const isNext = DATA.phase2.next_match && DATA.phase2.next_match.jornada === m.jornada && !m.played;

    document.getElementById("prep-badge").textContent = m.played
      ? `PARTIDO DISPUTADO · JORNADA ${m.jornada}`
      : isNext
      ? `PRÓXIMO PARTIDO OFICIAL · JORNADA ${m.jornada}`
      : `PREVIA TÁCTICA · JORNADA ${m.jornada}`;

    document.getElementById("prep-title").textContent = `${m.home_short} vs ${m.away_short} · ${m.date} (${m.venue})`;

    const badgeCls =
      m.competitiveness_level === "favorable"
        ? "badge-green"
        : m.competitiveness_level === "moderate-fav"
        ? "badge-blue"
        : m.competitiveness_level === "tossup"
        ? "badge-amber"
        : "badge-red";

    const scoreCenter = m.played
      ? `<div class="vs-score-num">${m.home_goals} – ${m.away_goals}</div><div class="vs-score-sub">Resultado Oficial</div>`
      : `<div class="vs-score-num">${fmtNum(m.exp_home_goals, 0)} – ${fmtNum(m.exp_away_goals, 0)}</div><div class="vs-score-sub">Marcador Proyectado (${fmtNum(m.exp_home_goals, 1)}-${fmtNum(m.exp_away_goals, 1)})</div>`;

    const hTeam = getTeamObj(m.home);
    const aTeam = getTeamObj(m.away);
    const oppVideosCount = DATA.videoteca ? DATA.videoteca.videos.filter((v) => v.team === opp.team).length : 0;
    const videoJumpBtn =
      oppVideosCount > 0
        ? `<button type="button" class="btn btn-sm btn-primary jump-video-btn" data-vteam="${opp.team}">🎥 Ver ${oppVideosCount} Partido(s) de ${opp.short_name}</button>`
        : "";

    document.getElementById("matchup-scoreboard").innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <span class="badge ${badgeCls}">${m.competitiveness_tag}</span>
        <div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">
          <span class="muted small">${m.ig_is_home ? "🏠 Jugamos en Les Comes" : "🚌 Desplazamiento Visitante"}</span>
          ${videoJumpBtn}
        </div>
      </div>
      <div class="versus-row">
        <div>
          <div class="vs-team-name">${hTeam.short_name}</div>
          <div class="vs-team-meta">1ªF: ${hTeam.phase1.pos}º ${hTeam.phase1.group_name.replace("LC ", "")} (${fmtNum(hTeam.phase1.gf_avg)} GF / ${fmtNum(hTeam.phase1.gc_avg)} GC)</div>
          <div class="vs-team-meta">En casa: ${fmtNum(hTeam.phase1.home_gf_avg)} GF - ${fmtNum(hTeam.phase1.home_gc_avg)} GC</div>
        </div>
        <div class="vs-score-box">${scoreCenter}</div>
        <div>
          <div class="vs-team-name">${aTeam.short_name}</div>
          <div class="vs-team-meta">1ªF: ${aTeam.phase1.pos}º ${aTeam.phase1.group_name.replace("LC ", "")} (${fmtNum(aTeam.phase1.gf_avg)} GF / ${fmtNum(aTeam.phase1.gc_avg)} GC)</div>
          <div class="vs-team-meta">Fuera: ${fmtNum(aTeam.phase1.away_gf_avg)} GF - ${fmtNum(aTeam.phase1.away_gc_avg)} GC</div>
        </div>
      </div>
      <div class="prob-bar-wrap">
        <div class="prob-bar">
          <div class="prob-seg-w" style="width:${m.ig_win_prob}%"></div>
          <div class="prob-seg-d" style="width:${m.ig_draw_prob}%"></div>
          <div class="prob-seg-l" style="width:${m.ig_loss_prob}%"></div>
        </div>
        <div class="prob-labels">
          <span class="delta-pos">Victoria CH Igualada: ${fmtNum(m.ig_win_prob, 1)}%</span>
          <span class="delta-warn">Empate: ${fmtNum(m.ig_draw_prob, 1)}%</span>
          <span class="delta-neg">Victoria ${opp.short_name}: ${fmtNum(m.ig_loss_prob, 1)}%</span>
        </div>
      </div>
    `;

    const topWatch = opp.profile.roster_top
      .slice(0, 4)
      .map((p) => `<li><strong>${p.name}</strong> (#${p.dorsal}, ${p.role}) — <code>${p.cum_goals}</code> goles acum. plantilla</li>`)
      .join("");

    document.getElementById("coach-plan-boxes").innerHTML = `
      <div class="plan-box">
        <h4>⚔️ Cómo Atacar a ${opp.short_name}</h4>
        <ul>
          ${opp.profile.coach_keys_attack.map((x) => `<li>${x}</li>`).join("")}
          <li><strong>Ritmo rival:</strong> ${fmtNum(opp.phase1.pace_avg, 1)} goles/PJ (Rango encajado: ${opp.phase1.gc_min}–${opp.phase1.gc_max} GC).</li>
        </ul>
      </div>
      <div class="plan-box">
        <h4>🛡️ Plan Defensivo & Finales Apretados</h4>
        <ul>
          ${opp.profile.coach_keys_defense.map((x) => `<li>${x}</li>`).join("")}
          <li><strong>Balance rival en finales ≤3g:</strong> <code>${opp.phase1.close_g}G-${opp.phase1.close_e}E-${opp.phase1.close_p}P</code>.</li>
        </ul>
      </div>
      <div class="plan-box">
        <h4>🎯 Focos Individuales (${opp.short_name})</h4>
        <ul>${topWatch}</ul>
      </div>
    `;

    renderRadarMatchup(ig, opp);
  }

  function normScore(val, min, max, invert = false) {
    const clamped = Math.max(min, Math.min(max, val));
    const ratio = (clamped - min) / (max - min);
    return Math.round((invert ? 1 - ratio : ratio) * 100);
  }

  function renderRadarMatchup(ig, opp) {
    const ctx = document.getElementById("radarMatchupChart");
    if (!ctx) return;
    if (charts.radar) charts.radar.destroy();
    const tc = getThemeColors();

    const calcVec = (t) => {
      const p1 = t.phase1;
      const closeTot = p1.close_g + p1.close_e + p1.close_p;
      const clutchPct = closeTot > 0 ? ((p1.close_g + 0.5 * p1.close_e) / closeTot) * 100 : 50;
      return [
        normScore(p1.gf_avg, 20, 34, false),
        normScore(p1.gc_avg, 20, 32, true),
        normScore(p1.pace_avg, 44, 61, false),
        normScore(p1.home_pts / Math.max(1, 2 * p1.home_pj) * 100, 0, 100, false),
        normScore(p1.away_pts / Math.max(1, 2 * p1.away_pj) * 100, 0, 100, false),
        Math.round(clutchPct),
      ];
    };

    charts.radar = new Chart(ctx, {
      type: "radar",
      data: {
        labels: ["Ataque (GF)", "Solidez Def.", "Ritmo Alto", "Fuerza Local", "Fiab. Visitante", "Cierres ≤3g"],
        datasets: [
          {
            label: ig.short_name,
            data: calcVec(ig),
            borderColor: "#3b82f6",
            backgroundColor: "rgba(59, 130, 246, 0.24)",
            borderWidth: 2.5,
            pointRadius: 3,
          },
          {
            label: opp.short_name,
            data: calcVec(opp),
            borderColor: opp.profile.color || "#ef4444",
            backgroundColor: "rgba(239, 68, 68, 0.18)",
            borderWidth: 2.5,
            pointRadius: 3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            min: 0,
            max: 100,
            ticks: { display: false, stepSize: 25 },
            grid: { color: tc.grid },
            angleLines: { color: tc.grid },
            pointLabels: { color: tc.text, font: { size: 11, weight: "600" } },
          },
        },
        plugins: {
          legend: { labels: { color: tc.text, boxWidth: 12 } },
        },
      },
    });
  }

  function renderComparativeTable() {
    const tbl = document.getElementById("comparative-table");
    const rows = [...DATA.teams].sort((a, b) => {
      const da = overviewMode === "a1" ? a.phase1.a1_dif_avg : a.phase1.dif_avg;
      const db = overviewMode === "a1" ? b.phase1.a1_dif_avg : b.phase1.dif_avg;
      return db - da;
    });
    const avg = DATA.group_averages_phase1;

    const header = `
      <thead>
        <tr>
          <th>Equipo</th>
          <th>Origen (Pos.)</th>
          <th class="num-col">${overviewMode === "a1" ? "PJ A1" : "PJ (G-E-P)"}</th>
          <th class="num-col">GF/PJ</th>
          <th class="num-col">GC/PJ</th>
          <th class="num-col">Dif/PJ</th>
          <th class="num-col">Ritmo</th>
        </tr>
      </thead>`;

    const body = rows
      .map((t) => {
        const p1 = t.phase1;
        const gf = overviewMode === "a1" ? p1.a1_gf_avg : p1.gf_avg;
        const gc = overviewMode === "a1" ? p1.a1_gc_avg : p1.gc_avg;
        const dif = overviewMode === "a1" ? p1.a1_dif_avg : p1.dif_avg;
        const bal =
          overviewMode === "a1"
            ? `${p1.a1_pj} (${fmtNum(p1.a1_pts_pct, 0)}%)`
            : `${p1.pj} (${p1.pg}-${p1.pe}-${p1.pp})`;
        const difCls = dif > 0 ? "delta-pos" : dif < 0 ? "delta-neg" : "";
        return `
          <tr class="${t.is_our_team ? "our-team-row" : ""}">
            <td>${t.short_name}</td>
            <td><span class="muted small">${p1.group_name.replace("LC Primera Fase - ", "LC ").replace("LC Drets Esportius - Grup Únic", "Drets Esp.")} (${p1.pos}º/${p1.n_teams})</span></td>
            <td class="num-col">${bal}</td>
            <td class="num-col">${fmtNum(gf)}</td>
            <td class="num-col">${fmtNum(gc)}</td>
            <td class="num-col ${difCls}">${fmtSign(dif)}</td>
            <td class="num-col">${fmtNum(p1.pace_avg, 1)}</td>
          </tr>`;
      })
      .join("");

    const footerAvg = `
      <tr class="avg-row">
        <td colspan="3">Media de los 8 equipos (1ª Fase Global)</td>
        <td class="num-col">${fmtNum(avg.gf_avg)}</td>
        <td class="num-col">${fmtNum(avg.gc_avg)}</td>
        <td class="num-col">${fmtSign(avg.dif_avg)}</td>
        <td class="num-col">${fmtNum(avg.pace_avg, 1)}</td>
      </tr>`;

    tbl.innerHTML = `${header}<tbody>${body}${footerAvg}</tbody>`;
  }

  function renderP2LiveTable() {
    const p2 = DATA.phase2;
    document.getElementById("isquad-p2-link").href = DATA.metadata.urls.phase2_grup_b;
    document.getElementById("p2-live-status").textContent =
      p2.played_matches === 0
        ? `Inicio oficial: 13/12/2026 · 0 de ${p2.total_matches} partidos jugados`
        : `${p2.played_matches} de ${p2.total_matches} partidos oficiales disputados`;

    const tbl = document.getElementById("p2-live-table");
    const rows = p2.standings;
    tbl.innerHTML = `
      <thead>
        <tr>
          <th>#</th>
          <th>Equipo</th>
          <th class="num-col">PTS</th>
          <th class="num-col">PJ</th>
          <th class="num-col">G-E-P</th>
          <th class="num-col">GF</th>
          <th class="num-col">GC</th>
          <th class="num-col">DIF</th>
        </tr>
      </thead>
      <tbody>
        ${rows
          .map(
            (r, idx) => `
          <tr class="${r.team === DATA.metadata.our_team ? "our-team-row" : ""}">
            <td>${r.pj > 0 ? r.pos : idx + 1}</td>
            <td>${r.short_name || r.team}</td>
            <td class="num-col"><strong>${r.pts}</strong></td>
            <td class="num-col">${r.pj}</td>
            <td class="num-col">${r.pg}-${r.pe}-${r.pp}</td>
            <td class="num-col">${r.gf}</td>
            <td class="num-col">${r.gc}</td>
            <td class="num-col">${r.dif > 0 ? "+" + r.dif : r.dif}</td>
          </tr>`
          )
          .join("")}
      </tbody>`;

    const digestEl = document.getElementById("p2-jornada-digest");
    if (digestEl) {
      const playedJ = [...new Set(p2.schedule.filter((m) => m.played).map((m) => m.jornada))].sort((a, b) => a - b);
      const unplayedJ = [...new Set(p2.schedule.filter((m) => !m.played).map((m) => m.jornada))].sort((a, b) => a - b);
      const lastJ = playedJ.length ? playedJ[playedJ.length - 1] : null;
      const nextJ = unplayedJ.length ? unplayedJ[0] : null;
      let html = "";

      if (lastJ !== null) {
        const lastMatches = p2.schedule.filter((m) => m.jornada === lastJ);
        html += `
          <div class="plan-box">
            <h4>✅ Resultados Oficiales · Jornada ${lastJ}</h4>
            <div style="display:grid;gap:0.35rem;margin-top:0.4rem;">
              ${lastMatches
                .map((m) => {
                  const isOur = m.home === DATA.metadata.our_team || m.away === DATA.metadata.our_team;
                  return `<div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;font-size:0.84rem;padding:0.28rem 0.45rem;border-radius:6px;${isOur ? "background:rgba(59,130,246,0.14);font-weight:700;" : ""}">
                    <span>${m.home_short} <strong>${m.home_goals} – ${m.away_goals}</strong> ${m.away_short}</span>
                    <span class="muted small">${m.date}</span>
                  </div>`;
                })
                .join("")}
            </div>
          </div>`;
      }

      if (nextJ !== null) {
        const nextMatches = p2.schedule.filter((m) => m.jornada === nextJ);
        html += `
          <div class="plan-box">
            <h4>⏭️ Próxima Jornada · Jornada ${nextJ}</h4>
            <div style="display:grid;gap:0.35rem;margin-top:0.4rem;">
              ${nextMatches
                .map((m) => {
                  const isOur = m.home === DATA.metadata.our_team || m.away === DATA.metadata.our_team;
                  return `<div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;font-size:0.84rem;padding:0.28rem 0.45rem;border-radius:6px;${isOur ? "background:rgba(59,130,246,0.14);font-weight:700;" : ""}">
                    <span>${m.home_short} <span class="muted">vs</span> ${m.away_short}</span>
                    <span class="muted small">${m.date}${m.venue ? " · " + m.venue : ""}</span>
                  </div>`;
                })
                .join("")}
            </div>
          </div>`;
      }

      digestEl.innerHTML = html;
    }
  }

  /* ================= TAB 2: CHARTS & GOALS ================= */
  function renderQuadrantChart() {
    const ctx = document.getElementById("scatterQuadrantChart");
    if (!ctx) return;
    if (charts.quadrant) charts.quadrant.destroy();
    const tc = getThemeColors();
    const avg = DATA.group_averages_phase1;

    const pts = DATA.teams.map((t) => {
      const p1 = t.phase1;
      const x = quadrantMode === "a1" ? p1.a1_gf_avg : p1.gf_avg;
      const y = quadrantMode === "a1" ? p1.a1_gc_avg : p1.gc_avg;
      return {
        x,
        y,
        label: t.short_name,
        color: t.is_our_team ? "#3b82f6" : t.profile.color,
        isOur: t.is_our_team,
      };
    });

    const quadrantLinesPlugin = {
      id: "quadrantLines",
      beforeDraw(chart) {
        const { ctx: c, chartArea, scales } = chart;
        if (!chartArea) return;
        const xAvg = scales.x.getPixelForValue(avg.gf_avg);
        const yAvg = scales.y.getPixelForValue(avg.gc_avg);
        c.save();
        c.setLineDash([6, 5]);
        c.strokeStyle = tc.avgLine;
        c.lineWidth = 1.3;
        c.beginPath();
        c.moveTo(xAvg, chartArea.top);
        c.lineTo(xAvg, chartArea.bottom);
        c.moveTo(chartArea.left, yAvg);
        c.lineTo(chartArea.right, yAvg);
        c.stroke();
        c.restore();
      },
      afterDatasetsDraw(chart) {
        const { ctx: c } = chart;
        c.save();
        c.font = "600 11px Inter, sans-serif";
        c.fillStyle = tc.text;
        chart.data.datasets.forEach((ds, i) => {
          const meta = chart.getDatasetMeta(i);
          meta.data.forEach((el, idx) => {
            const item = ds.data[idx];
            c.fillText(item.label, el.x + 9, el.y - 6);
          });
        });
        c.restore();
      },
    };

    charts.quadrant = new Chart(ctx, {
      type: "scatter",
      data: {
        datasets: [
          {
            label: "Equipos Sèrie A1 - Grup B",
            data: pts,
            pointBackgroundColor: pts.map((p) => p.color),
            pointBorderColor: "#ffffff",
            pointBorderWidth: pts.map((p) => (p.isOur ? 3 : 1.5)),
            pointRadius: pts.map((p) => (p.isOur ? 10 : 7.5)),
            pointHoverRadius: 12,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            min: 19.5,
            max: 35,
            title: { display: true, text: "Goles Anotados por Partido (GF/PJ) → Más Ataque", color: tc.muted },
            ticks: { color: tc.muted },
            grid: { color: tc.grid },
          },
          y: {
            reverse: true,
            min: 19.5,
            max: 34,
            title: { display: true, text: "↑ Mejor Defensa (Menos Goles Encajados GC/PJ)", color: tc.muted },
            ticks: { color: tc.muted },
            grid: { color: tc.grid },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (context) => {
                const raw = context.raw;
                return `${raw.label}: ${fmtNum(raw.x)} GF/PJ | ${fmtNum(raw.y)} GC/PJ (Dif ${fmtSign(raw.x - raw.y)})`;
              },
            },
          },
        },
      },
      plugins: [quadrantLinesPlugin],
    });
  }

  function initEvolutionSelector() {
    const sel = document.getElementById("evolution-team-select");
    sel.innerHTML = DATA.teams
      .map(
        (t) =>
          `<option value="${t.team}" ${t.is_our_team ? "selected" : ""}>${t.short_name} (${t.phase1.group_name.replace("LC Primera Fase - ", "LC ")})</option>`
      )
      .join("");
    sel.addEventListener("change", () => renderEvolutionChart(sel.value));
  }

  function renderEvolutionChart(teamName) {
    const ctx = document.getElementById("teamEvolutionChart");
    if (!ctx) return;
    if (charts.evolution) charts.evolution.destroy();
    const tc = getThemeColors();
    const t = getTeamObj(teamName || DATA.metadata.our_team);

    const p1Matches = t.phase1.matches.map((m) => ({
      label: `1ªF J${m.jornada} (${m.loc === "Local" ? "L" : "V"} vs ${m.opponent_short})`,
      gf: m.gf,
      gc: m.gc,
    }));

    const p2Played = DATA.phase2.schedule
      .filter((m) => m.played && (m.home === t.team || m.away === t.team))
      .map((m) => {
        const isH = m.home === t.team;
        return {
          label: `2ªF J${m.jornada} (${isH ? "L" : "V"})`,
          gf: isH ? m.home_goals : m.away_goals,
          gc: isH ? m.away_goals : m.home_goals,
        };
      });

    const series = [...p1Matches, ...p2Played];

    charts.evolution = new Chart(ctx, {
      type: "line",
      data: {
        labels: series.map((s) => s.label.split(" vs ")[0]),
        datasets: [
          {
            label: "Goles a Favor (GF)",
            data: series.map((s) => s.gf),
            borderColor: "#22c55e",
            backgroundColor: "rgba(34, 197, 94, 0.16)",
            tension: 0.25,
            fill: false,
            borderWidth: 2.5,
            pointRadius: 4,
          },
          {
            label: "Goles en Contra (GC)",
            data: series.map((s) => s.gc),
            borderColor: "#ef4444",
            backgroundColor: "rgba(239, 68, 68, 0.16)",
            tension: 0.25,
            fill: false,
            borderWidth: 2.5,
            pointRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { ticks: { color: tc.muted, font: { size: 10 } }, grid: { color: tc.grid } },
          y: { min: 10, max: 52, ticks: { color: tc.muted }, grid: { color: tc.grid } },
        },
        plugins: {
          legend: { labels: { color: tc.text } },
          tooltip: {
            callbacks: {
              title: (items) => series[items[0].dataIndex].label,
            },
          },
        },
      },
    });
  }

  function renderHomeAwayChart() {
    const ctx = document.getElementById("homeAwayChart");
    if (!ctx) return;
    if (charts.homeAway) charts.homeAway.destroy();
    const tc = getThemeColors();

    const ordered = [...DATA.teams];
    charts.homeAway = new Chart(ctx, {
      type: "bar",
      data: {
        labels: ordered.map((t) => t.short_name),
        datasets: [
          {
            label: "GC/PJ en Casa",
            data: ordered.map((t) => t.phase1.home_gc_avg),
            backgroundColor: "rgba(59, 130, 246, 0.78)",
            borderRadius: 5,
          },
          {
            label: "GC/PJ Visitante",
            data: ordered.map((t) => t.phase1.away_gc_avg),
            backgroundColor: "rgba(239, 68, 68, 0.78)",
            borderRadius: 5,
          },
          {
            label: "GF/PJ Global",
            data: ordered.map((t) => t.phase1.gf_avg),
            backgroundColor: "rgba(34, 197, 94, 0.72)",
            borderRadius: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { ticks: { color: tc.muted, font: { size: 10 } }, grid: { display: false } },
          y: { min: 15, ticks: { color: tc.muted }, grid: { color: tc.grid } },
        },
        plugins: {
          legend: { labels: { color: tc.text } },
        },
      },
    });
  }

  function renderPaceChart() {
    const ctx = document.getElementById("paceChart");
    if (!ctx) return;
    if (charts.pace) charts.pace.destroy();
    const tc = getThemeColors();

    const ordered = [...DATA.teams].sort((a, b) => b.phase1.pace_avg - a.phase1.pace_avg);
    charts.pace = new Chart(ctx, {
      type: "bar",
      data: {
        labels: ordered.map((t) => t.short_name),
        datasets: [
          {
            label: "Ritmo (Goles Totales / Partido)",
            data: ordered.map((t) => t.phase1.pace_avg),
            backgroundColor: ordered.map((t) => (t.is_our_team ? "#3b82f6" : "rgba(148, 163, 184, 0.55)")),
            borderRadius: 6,
          },
          {
            label: "Techo Ofensivo Máx. (GF)",
            data: ordered.map((t) => t.phase1.gf_max),
            backgroundColor: "rgba(245, 158, 11, 0.75)",
            borderRadius: 6,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { min: 25, ticks: { color: tc.muted }, grid: { color: tc.grid } },
          y: { ticks: { color: tc.text, font: { weight: "600" } }, grid: { display: false } },
        },
        plugins: { legend: { labels: { color: tc.text } } },
      },
    });
  }

  function renderH2HCards() {
    const grid = document.getElementById("h2h-grid");
    grid.innerHTML = DATA.h2h_phase1
      .map(
        (h) => `
        <div class="h2h-card">
          <div class="h2h-card-top">
            <span class="badge badge-blue">${h.group_name.replace("LC Primera Fase - ", "LC ").replace("LC Drets Esportius - Grup Únic", "Drets Esportius")}</span>
            <span class="badge badge-green">Domina: ${h.winner}</span>
          </div>
          <div class="h2h-title">${h.team_a_short} vs ${h.team_b_short}</div>
          <div class="muted small">${h.games.join(" &nbsp;|&nbsp; ")}</div>
          <div style="margin-top:0.45rem;font-weight:700;font-size:0.8rem;">Balance global: <code>${h.summary}</code></div>
        </div>`
      )
      .join("");
  }

  /* ================= TAB 3: EXHAUSTIVE SCOUTING ================= */
  function initScoutingTab() {
    selectedScoutingTeam = DATA.teams[0].team;
    const filterSel = document.getElementById("scouting-group-filter");
    filterSel.addEventListener("change", () => renderTeamStrip(filterSel.value));
    renderTeamStrip("ALL");
  }

  function renderTeamStrip(groupFilter) {
    const strip = document.getElementById("team-selector-strip");
    const filtered = DATA.teams.filter((t) => groupFilter === "ALL" || t.phase1.group_name === groupFilter);
    if (!filtered.some((t) => t.team === selectedScoutingTeam)) {
      selectedScoutingTeam = filtered[0].team;
    }

    strip.innerHTML = filtered
      .map((t) => {
        const p1 = t.phase1;
        return `
        <button type="button" class="team-pill-btn ${t.team === selectedScoutingTeam ? "active" : ""}" data-team="${t.team}">
          <div class="pill-top">
            <span class="pill-badge" style="background:${t.profile.color}">${t.profile.badge}</span>
            <span class="mono muted small">${fmtSign(p1.dif_avg)}/PJ</span>
          </div>
          <span class="pill-name">${t.short_name}</span>
          <span class="pill-sub">${p1.pos}º · ${p1.pg}G-${p1.pe}E-${p1.pp}P</span>
        </button>`;
      })
      .join("");

    strip.querySelectorAll(".team-pill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedScoutingTeam = btn.getAttribute("data-team");
        renderTeamStrip(groupFilter);
      });
    });

    renderScoutingDetail(selectedScoutingTeam);
  }

  function renderScoutingDetail(teamName) {
    const t = getTeamObj(teamName);
    const p1 = t.phase1;
    const pr = t.profile;
    const proj = t.projection;

    const h2hRelated = DATA.h2h_phase1.filter((h) => h.team_a === t.team || h.team_b === t.team);
    const tVideosCount = DATA.videoteca ? DATA.videoteca.videos.filter((v) => v.team === t.team).length : 0;

    document.getElementById("scouting-detail-container").innerHTML = `
      <div class="card">
        <div class="card-header-flex">
          <div>
            <span class="badge badge-blue">${pr.tier}</span>
            <h2 style="margin-top:0.35rem;">${t.team} (${t.short_name})</h2>
            <p class="muted">${pr.style_tag} · Pista: ${pr.venue}</p>
          </div>
          <div style="display:flex;align-items:center;gap:0.65rem;flex-wrap:wrap;">
            ${tVideosCount > 0 ? `<button type="button" class="btn btn-sm btn-primary jump-video-btn" data-vteam="${t.team}">🎥 Ver ${tVideosCount} Vídeo(s)</button>` : ""}
            <div>${renderFormPills(p1.last5)}</div>
          </div>
        </div>

        <div class="stat-mini-grid">
          <div class="stat-mini">
            <div class="stat-mini-label">Ataque (Global / vs A1)</div>
            <div class="stat-mini-val">${fmtNum(p1.gf_avg)} / ${fmtNum(p1.a1_gf_avg)}</div>
          </div>
          <div class="stat-mini">
            <div class="stat-mini-label">Defensa (Global / vs A1)</div>
            <div class="stat-mini-val">${fmtNum(p1.gc_avg)} / ${fmtNum(p1.a1_gc_avg)}</div>
          </div>
          <div class="stat-mini">
            <div class="stat-mini-label">Rango GF | Rango GC</div>
            <div class="stat-mini-val">${p1.gf_min}-${p1.gf_max} | ${p1.gc_min}-${p1.gc_max}</div>
          </div>
          <div class="stat-mini">
            <div class="stat-mini-label">Casa vs Visitante (Pts)</div>
            <div class="stat-mini-val">${p1.home_pts}/${2 * p1.home_pj} | ${p1.away_pts}/${2 * p1.away_pj}</div>
          </div>
          <div class="stat-mini">
            <div class="stat-mini-label">Finales Apretados (≤3g)</div>
            <div class="stat-mini-val">${p1.close_g}G-${p1.close_e}E-${p1.close_p}P</div>
          </div>
          <div class="stat-mini">
            <div class="stat-mini-label">Proyección 2ª Fase</div>
            <div class="stat-mini-val">${fmtNum(proj.exp_pts, 1)} pts (${fmtNum(proj.prob_top4, 0)}% T4)</div>
          </div>
        </div>

        <div class="dossier-grid">
          <div style="display:flex;flex-direction:column;gap:0.9rem;">
            <div class="plan-box">
              <h4>📋 Radiografía Táctica y Fiabilidad</h4>
              <p class="muted small" style="margin-bottom:0.5rem;">${pr.tactical_summary}</p>
              <p class="muted small"><strong>Regularidad:</strong> ${pr.reliability}</p>
            </div>

            <div class="plan-box">
              <h4>🎯 Apuntes para el Entrenador del CH Igualada A</h4>
              <ul>
                ${pr.coach_keys_attack.map((k) => `<li><strong>Ataque:</strong> ${k}</li>`).join("")}
                ${pr.coach_keys_defense.map((k) => `<li><strong>Defensa:</strong> ${k}</li>`).join("")}
              </ul>
            </div>

            <div class="plan-box">
              <h4>⚔️ Cruces Directos ya Jugados en 1ª Fase</h4>
              ${
                h2hRelated.length
                  ? `<ul>${h2hRelated
                      .map((h) => `<li><strong>${h.team_a_short} vs ${h.team_b_short}:</strong> ${h.games.join(" | ")} → <strong>Domina ${h.winner}</strong> (${h.summary})</li>`)
                      .join("")}</ul>`
                  : `<p class="muted small">Sin enfrentamientos previos con rivales de este subgrupo.</p>`
              }
            </div>
          </div>

          <div class="plan-box">
            <h4>📅 Todos sus Partidos Oficiales en 1ª Fase (${p1.pj} PJ)</h4>
            <div class="table-responsive">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>J</th>
                    <th>Cond.</th>
                    <th>Rival (Pos.)</th>
                    <th class="num-col">Marcador</th>
                    <th class="num-col">Dif</th>
                  </tr>
                </thead>
                <tbody>
                  ${p1.matches
                    .map(
                      (m) => `
                    <tr>
                      <td>J${m.jornada}</td>
                      <td>${m.loc === "Local" ? "🏠 Local" : "🚌 Visit."}</td>
                      <td>${m.opponent_short} <span class="muted small">(${m.opp_pos}º/${m.opp_n_teams})</span></td>
                      <td class="num-col"><strong>${m.gf}–${m.gc}</strong></td>
                      <td class="num-col"><span class="form-pill form-${m.result}">${m.result}</span> ${m.diff > 0 ? "+" + m.diff : m.diff}${m.is_close ? " ⚡" : ""}</td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  /* ================= TAB 4: SCORERS & AUDIT ================= */
  function initScorersTab() {
    const sel = document.getElementById("scorer-team-filter");
    sel.innerHTML =
      `<option value="ALL">Top 15 Global de los 8 Equipos (Plantilla FCH)</option>` +
      DATA.teams.map((t) => `<option value="${t.team}">${t.short_name}</option>`).join("");

    sel.addEventListener("change", () => {
      renderScorersChart(sel.value);
      renderScorersAuditCards(sel.value);
    });
    renderScorersChart("ALL");
    renderScorersAuditCards("ALL");
  }

  function renderScorersChart(teamFilter) {
    const ctx = document.getElementById("scorersBarChart");
    if (!ctx) return;
    if (charts.scorers) charts.scorers.destroy();
    const tc = getThemeColors();

    let rows = [];
    DATA.teams.forEach((t) => {
      if (teamFilter !== "ALL" && t.team !== teamFilter) return;
      t.profile.roster_top.forEach((p) => {
        rows.push({
          label: `${p.name} (${t.profile.badge} #${p.dorsal})`,
          goals: p.cum_goals,
          color: t.profile.color,
          role: p.role,
        });
      });
    });
    rows.sort((a, b) => b.goals - a.goals);
    rows = rows.slice(0, 14);

    charts.scorers = new Chart(ctx, {
      type: "bar",
      data: {
        labels: rows.map((r) => r.label),
        datasets: [
          {
            label: "Goles Acumulados en Plantilla Oficial FCH",
            data: rows.map((r) => r.goals),
            backgroundColor: rows.map((r) => r.color),
            borderRadius: 5,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { ticks: { color: tc.muted }, grid: { color: tc.grid } },
          y: { ticks: { color: tc.text, font: { size: 11 } }, grid: { display: false } },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (c) => `${c.raw} goles acumulados (${rows[c.dataIndex].role})`,
            },
          },
        },
      },
    });
  }

  function renderScorersAuditCards(teamFilter) {
    const container = document.getElementById("scorers-audit-cards");
    const list = DATA.teams.filter((t) => teamFilter === "ALL" || t.team === teamFilter);

    container.innerHTML = list
      .map(
        (t) => `
        <div class="audit-team-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.4rem;">
            <strong>${t.short_name}</strong>
            <span class="badge badge-amber">${t.profile.acta_audit_status}</span>
          </div>
          <p class="muted small" style="margin-bottom:0.5rem;">${t.profile.acta_audit_note}</p>
          <div class="muted small">
            <strong>Plantilla FCH (Focos reales):</strong>
            ${t.profile.roster_top
              .slice(0, 5)
              .map((p) => `${p.name} (#${p.dorsal}, <code>${p.cum_goals}g</code>${p.role.includes("Invitada") ? " · Inv." : ""})`)
              .join(" · ")}
          </div>
        </div>`
      )
      .join("");
  }

  /* ================= TAB 5: CALENDAR, PROJECTIONS & SIMULATOR ================= */
  function renderProjectionsAndRoadmap() {
    const projTbl = document.getElementById("projections-table");
    projTbl.innerHTML = `
      <thead>
        <tr>
          <th>#</th>
          <th>Equipo</th>
          <th class="num-col">Pts Esp.</th>
          <th class="num-col">P(1º)</th>
          <th class="num-col">P(Top-2)</th>
          <th class="num-col">P(Top-4)</th>
        </tr>
      </thead>
      <tbody>
        ${DATA.phase2.projections
          .map(
            (p, idx) => `
          <tr class="${p.team === DATA.metadata.our_team ? "our-team-row" : ""}">
            <td>${idx + 1}</td>
            <td>${p.short_name}</td>
            <td class="num-col"><strong>${fmtNum(p.exp_pts, 1)}</strong></td>
            <td class="num-col">${fmtNum(p.prob_1st, 1)}%</td>
            <td class="num-col">${fmtNum(p.prob_top2, 1)}%</td>
            <td class="num-col"><strong>${fmtNum(p.prob_top4, 1)}%</strong></td>
          </tr>`
          )
          .join("")}
      </tbody>`;

    const roadTbl = document.getElementById("igualada-roadmap-table");
    roadTbl.innerHTML = `
      <thead>
        <tr>
          <th>Jorn.</th>
          <th>Fecha</th>
          <th>Pista</th>
          <th>Rival</th>
          <th>Exigencia</th>
          <th class="num-col">Marcador Esp. / Real</th>
          <th class="num-col">Prob. Victoria CHI</th>
        </tr>
      </thead>
      <tbody>
        ${DATA.phase2.igualada_schedule
          .map((m) => {
            const bCls =
              m.competitiveness_level === "favorable"
                ? "badge-green"
                : m.competitiveness_level === "moderate-fav"
                ? "badge-blue"
                : m.competitiveness_level === "tossup"
                ? "badge-amber"
                : "badge-red";
            const scoreTxt = m.played
              ? `<strong>${m.ig_is_home ? m.home_goals : m.away_goals} – ${m.ig_is_home ? m.away_goals : m.home_goals}</strong> (Final)`
              : `${fmtNum(m.ig_exp_gf, 1)} – ${fmtNum(m.ig_exp_gc, 1)}`;
            return `
              <tr>
                <td><strong>J${m.jornada}</strong></td>
                <td>${m.date}</td>
                <td>${m.ig_is_home ? "🏠 Les Comes" : "🚌 Visitante"}</td>
                <td><strong>${m.ig_opponent_short}</strong></td>
                <td><span class="badge ${bCls}">${m.competitiveness_tag}</span></td>
                <td class="num-col">${scoreTxt}</td>
                <td class="num-col"><strong>${fmtNum(m.ig_win_prob, 1)}%</strong></td>
              </tr>`;
          })
          .join("")}
      </tbody>`;

    renderProbStackedChart();
  }

  function renderProbStackedChart() {
    const ctx = document.getElementById("probStackedChart");
    if (!ctx) return;
    if (charts.probStacked) charts.probStacked.destroy();
    const tc = getThemeColors();
    const projs = DATA.phase2.projections;

    charts.probStacked = new Chart(ctx, {
      type: "bar",
      data: {
        labels: projs.map((p) => p.short_name),
        datasets: [
          {
            label: "1º Campeón de Grupo",
            data: projs.map((p) => p.prob_1st),
            backgroundColor: "#22c55e",
          },
          {
            label: "2º Puesto",
            data: projs.map((p) => Math.max(0, +(p.prob_top2 - p.prob_1st).toFixed(1))),
            backgroundColor: "#3b82f6",
          },
          {
            label: "3º–4º Puesto (Zona Noble)",
            data: projs.map((p) => Math.max(0, +(p.prob_top4 - p.prob_top2).toFixed(1))),
            backgroundColor: "#f59e0b",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { stacked: true, ticks: { color: tc.muted, font: { size: 10 } }, grid: { display: false } },
          y: { stacked: true, max: 100, ticks: { color: tc.muted, callback: (v) => v + "%" }, grid: { color: tc.grid } },
        },
        plugins: { legend: { labels: { color: tc.text } } },
      },
    });
  }

  function initSimulator() {
    simScores = {};
    DATA.phase2.schedule.forEach((m, idx) => {
      if (m.played) {
        simScores[idx] = { hg: m.home_goals, ag: m.away_goals };
      }
    });

    const jSel = document.getElementById("sim-jornada-select");
    const jornadas = [...new Set(DATA.phase2.schedule.map((m) => m.jornada))];
    jSel.innerHTML = jornadas.map((j) => `<option value="${j}">Jornada ${j}</option>`).join("");

    const onlyIg = document.getElementById("sim-only-igualada");
    jSel.addEventListener("change", renderSimMatches);
    onlyIg.addEventListener("change", renderSimMatches);

    document.getElementById("sim-fill-ai").addEventListener("click", () => {
      DATA.phase2.schedule.forEach((m, idx) => {
        if (!m.played) {
          simScores[idx] = {
            hg: Math.round(m.exp_home_goals),
            ag: Math.round(m.exp_away_goals),
          };
        }
      });
      renderSimMatches();
      renderSimStandings();
    });

    document.getElementById("sim-reset").addEventListener("click", () => {
      simScores = {};
      DATA.phase2.schedule.forEach((m, idx) => {
        if (m.played) simScores[idx] = { hg: m.home_goals, ag: m.away_goals };
      });
      renderSimMatches();
      renderSimStandings();
    });

    renderSimMatches();
    renderSimStandings();
  }

  function renderSimMatches() {
    const jVal = Number(document.getElementById("sim-jornada-select").value);
    const onlyIg = document.getElementById("sim-only-igualada").checked;
    const listEl = document.getElementById("sim-matches-list");

    const items = DATA.phase2.schedule
      .map((m, idx) => ({ m, idx }))
      .filter(({ m }) => (onlyIg ? m.home === DATA.metadata.our_team || m.away === DATA.metadata.our_team : m.jornada === jVal));

    listEl.innerHTML = items
      .map(({ m, idx }) => {
        const cur = simScores[idx] || { hg: "", ag: "" };
        const isIg = m.home === DATA.metadata.our_team || m.away === DATA.metadata.our_team;
        return `
          <div class="sim-match-row ${isIg ? "ig-highlight" : ""}">
            <span class="mono muted small">J${m.jornada}</span>
            <div style="text-align:right;font-weight:600;">${m.home_short}</div>
            <div class="sim-score-inputs">
              <input type="number" min="0" max="70" class="score-input" data-idx="${idx}" data-side="hg" value="${cur.hg}" placeholder="${Math.round(m.exp_home_goals)}" />
              <span>:</span>
              <input type="number" min="0" max="70" class="score-input" data-idx="${idx}" data-side="ag" value="${cur.ag}" placeholder="${Math.round(m.exp_away_goals)}" />
            </div>
            <div style="font-weight:600;">${m.away_short}</div>
          </div>`;
      })
      .join("");

    listEl.querySelectorAll(".score-input").forEach((inp) => {
      inp.addEventListener("input", () => {
        const idx = Number(inp.getAttribute("data-idx"));
        const side = inp.getAttribute("data-side");
        if (!simScores[idx]) simScores[idx] = { hg: "", ag: "" };
        simScores[idx][side] = inp.value === "" ? "" : Number(inp.value);
        renderSimStandings();
      });
    });
  }

  function renderSimStandings() {
    const tb = {};
    DATA.teams.forEach((t) => {
      tb[t.team] = { team: t.team, short_name: t.short_name, pts: 0, pj: 0, pg: 0, pe: 0, pp: 0, gf: 0, gc: 0 };
    });

    DATA.phase2.schedule.forEach((m, idx) => {
      const sc = simScores[idx];
      if (!sc || sc.hg === "" || sc.ag === "" || Number.isNaN(Number(sc.hg)) || Number.isNaN(Number(sc.ag))) return;
      const hg = Number(sc.hg);
      const ag = Number(sc.ag);
      const h = tb[m.home];
      const a = tb[m.away];
      h.pj++; a.pj++;
      h.gf += hg; h.gc += ag;
      a.gf += ag; a.gc += hg;
      if (hg > ag) { h.pg++; h.pts += 2; a.pp++; }
      else if (ag > hg) { a.pg++; a.pts += 2; h.pp++; }
      else { h.pe++; a.pe++; h.pts += 1; a.pts += 1; }
    });

    const sorted = Object.values(tb).sort((a, b) => b.pts - a.pts || (b.gf - b.gc) - (a.gf - a.gc) || b.gf - a.gf);
    document.getElementById("sim-standings-table").innerHTML = `
      <thead>
        <tr>
          <th>#</th>
          <th>Equipo</th>
          <th class="num-col">PTS</th>
          <th class="num-col">PJ</th>
          <th class="num-col">G-E-P</th>
          <th class="num-col">GF-GC</th>
          <th class="num-col">DIF</th>
        </tr>
      </thead>
      <tbody>
        ${sorted
          .map((r, i) => {
            const dif = r.gf - r.gc;
            return `
            <tr class="${r.team === DATA.metadata.our_team ? "our-team-row" : ""}">
              <td>${i + 1}</td>
              <td>${r.short_name}</td>
              <td class="num-col"><strong>${r.pts}</strong></td>
              <td class="num-col">${r.pj}</td>
              <td class="num-col">${r.pg}-${r.pe}-${r.pp}</td>
              <td class="num-col">${r.gf}-${r.gc}</td>
              <td class="num-col">${dif > 0 ? "+" + dif : dif}</td>
            </tr>`;
          })
          .join("")}
      </tbody>`;
  }

  /* ================= TAB 6: PHASE 1 ARCHIVE ================= */
  function initPhase1Archive() {
    const gSel = document.getElementById("p1-group-select");
    const tSel = document.getElementById("p1-team-filter");

    gSel.innerHTML = DATA.phase1_groups
      .map((g, i) => `<option value="${i}">${g.group_name} (${g.played_matches} partidos)</option>`)
      .join("");

    const refreshGroup = () => {
      const g = DATA.phase1_groups[Number(gSel.value)];
      tSel.innerHTML =
        `<option value="ALL">Todos los equipos (${g.standings.length})</option>` +
        g.standings.map((s) => `<option value="${s.team}">${s.short_name}</option>`).join("");
      renderPhase1Group(g, "ALL");
    };

    gSel.addEventListener("change", refreshGroup);
    tSel.addEventListener("change", () => {
      renderPhase1Group(DATA.phase1_groups[Number(gSel.value)], tSel.value);
    });
    refreshGroup();
  }

  function renderPhase1Group(g, teamFilter) {
    document.getElementById("p1-standings-title").textContent = `${g.group_name} · Clasificación Oficial`;
    const targetSet = new Set(DATA.teams.map((t) => t.team));

    document.getElementById("p1-standings-table").innerHTML = `
      <thead>
        <tr>
          <th>#</th>
          <th>Equipo</th>
          <th class="num-col">PTS</th>
          <th class="num-col">PJ</th>
          <th class="num-col">G-E-P</th>
          <th class="num-col">GF</th>
          <th class="num-col">GC</th>
          <th class="num-col">DIF</th>
        </tr>
      </thead>
      <tbody>
        ${g.standings
          .map(
            (r) => `
          <tr class="${r.team === DATA.metadata.our_team ? "our-team-row" : ""}">
            <td>${r.pos}</td>
            <td>${r.short_name} ${targetSet.has(r.team) ? '<span class="badge badge-blue">A1-B</span>' : ""}</td>
            <td class="num-col"><strong>${r.pts}</strong></td>
            <td class="num-col">${r.pj}</td>
            <td class="num-col">${r.pg}-${r.pe}-${r.pp}</td>
            <td class="num-col">${r.gf}</td>
            <td class="num-col">${r.gc}</td>
            <td class="num-col">${r.dif > 0 ? "+" + r.dif : r.dif}</td>
          </tr>`
          )
          .join("")}
      </tbody>`;

    const matches = g.matches.filter((m) => teamFilter === "ALL" || m.home === teamFilter || m.away === teamFilter);
    document.getElementById("p1-matches-title").textContent = `Resultados Verificados (${matches.length} partidos)`;
    document.getElementById("p1-matches-container").innerHTML = matches
      .map(
        (m) => `
        <div class="p1-match-item">
          <span class="mono muted small">J${m.jornada}</span>
          <div style="text-align:right;font-weight:600;">${m.home}</div>
          <div class="vs-score-box" style="padding:0.2rem 0.55rem;"><strong>${m.home_goals} – ${m.away_goals}</strong></div>
          <div style="font-weight:600;">${m.away}</div>
        </div>`
      )
      .join("");
  }

  /* ================= VIDEOTECA & COACH VIDEO TAGGING ================= */
  let activeVideoId = null;
  let activeClipTag = "⚔️ Ataque Rival";
  const CLIPS_STORAGE_KEY = "chi_video_clips_v1";

  function loadSavedClips() {
    try {
      return JSON.parse(localStorage.getItem(CLIPS_STORAGE_KEY) || "{}");
    } catch (_) {
      return {};
    }
  }

  function saveClipsMap(map) {
    localStorage.setItem(CLIPS_STORAGE_KEY, JSON.stringify(map));
  }

  function parseTimestampToSeconds(str) {
    const clean = String(str || "").trim();
    if (!clean) return 0;
    if (/^\d+$/.test(clean)) return Number(clean) * 60;
    const parts = clean.split(":").map((p) => parseInt(p, 10) || 0);
    if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
    if (parts.length === 2) return parts[0] * 60 + parts[1];
    return 0;
  }

  function activateTabByName(tabName) {
    const btns = document.querySelectorAll(".tab-btn");
    const panels = document.querySelectorAll(".tab-panel");
    btns.forEach((b) => b.classList.toggle("active", b.getAttribute("data-tab") === tabName));
    panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function openVideotecaForTeam(teamName) {
    if (!DATA.videoteca) return;
    const sel = document.getElementById("video-team-filter");
    sel.value = teamName;
    activateTabByName("videos");
    renderVideoPlaylist(teamName, true);
  }

  function initVideotecaTab() {
    if (!DATA.videoteca) return;
    const videos = DATA.videoteca.videos || [];
    const sel = document.getElementById("video-team-filter");

    const teamsWithCount = DATA.teams.map((t) => ({
      team: t.team,
      short: t.short_name,
      count: videos.filter((v) => v.team === t.team).length,
    }));

    sel.innerHTML =
      `<option value="ALL">Todos los partidos verificados (${videos.length})</option>` +
      teamsWithCount
        .map(
          (tc) =>
            `<option value="${tc.team}">${tc.short} (${tc.count > 0 ? tc.count + " vídeos" : "sin vídeo público"})</option>`
        )
        .join("");

    sel.addEventListener("change", () => renderVideoPlaylist(sel.value, true));

    // Tag chips
    document.querySelectorAll("#video-tag-pills .tag-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.querySelectorAll("#video-tag-pills .tag-chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        activeClipTag = chip.getAttribute("data-tag");
      });
    });

    // Add clip form
    document.getElementById("video-clip-form").addEventListener("submit", (ev) => {
      ev.preventDefault();
      if (!activeVideoId) return;
      const tIn = document.getElementById("clip-time-input");
      const nIn = document.getElementById("clip-note-input");
      const timeStr = tIn.value.trim();
      const noteStr = nIn.value.trim();
      if (!timeStr || !noteStr) return;

      const map = loadSavedClips();
      if (!map[activeVideoId]) map[activeVideoId] = [];
      map[activeVideoId].push({
        time: timeStr,
        seconds: parseTimestampToSeconds(timeStr),
        tag: activeClipTag,
        note: noteStr,
      });
      map[activeVideoId].sort((a, b) => a.seconds - b.seconds);
      saveClipsMap(map);
      tIn.value = "";
      nIn.value = "";
      renderActiveVideoClips();
    });

    // WhatsApp copy
    document.getElementById("copy-whatsapp-notes").addEventListener("click", async () => {
      const v = videos.find((x) => x.id === activeVideoId);
      if (!v) return;
      const clips = loadSavedClips()[activeVideoId] || [];
      const lines = [
        `🤾‍♀️ *VÍDEO-SCOUTING CH IGUALADA INF. FEM. A*`,
        `🎥 *Partido:* ${v.title}`,
        `🎯 *Foco:* ${v.analyst_focus}`,
        `🔗 ${v.url}`,
        ``,
      ];
      if (clips.length === 0) {
        lines.push(`_(Sin cortes individuales anotados todavía)_`);
      } else {
        lines.push(`*Cortes tácticos seleccionados:*`);
        clips.forEach((c) => {
          lines.push(`• *[${c.time}]* ${c.tag}: ${c.note} -> https://youtu.be/${v.youtube_id}?t=${c.seconds}`);
        });
      }
      try {
        await navigator.clipboard.writeText(lines.join("\n"));
        const btn = document.getElementById("copy-whatsapp-notes");
        const old = btn.textContent;
        btn.textContent = "✅ ¡Copiado!";
        setTimeout(() => (btn.textContent = old), 2000);
      } catch (_) {}
    });

    // Live channels directory
    document.getElementById("live-channels-list").innerHTML = (DATA.videoteca.live_channels || [])
      .map(
        (ch) => `
        <div class="live-channel-row">
          <div>
            <strong>${ch.platform}</strong>
            <div class="muted small">${ch.note}</div>
          </div>
          <a class="btn btn-sm btn-outline" href="${ch.url}" target="_blank" rel="noopener">Abrir ↗</a>
        </div>`
      )
      .join("");

    // Global delegation for jump-video-btn across all tabs
    document.body.addEventListener("click", (e) => {
      const btn = e.target.closest(".jump-video-btn");
      if (btn) {
        openVideotecaForTeam(btn.getAttribute("data-vteam"));
      }
    });

    renderVideoPlaylist("ALL", true);
  }

  function renderVideoPlaylist(teamFilter, autoSelectFirst) {
    const allVideos = DATA.videoteca.videos || [];
    const list = teamFilter === "ALL" ? allVideos : allVideos.filter((v) => v.team === teamFilter);
    document.getElementById("video-count-label").textContent = `${list.length} partido(s) disponible(s)`;

    const grid = document.getElementById("video-playlist-grid");
    if (list.length === 0) {
      grid.innerHTML = `<div class="muted small" style="padding:0.8rem;">No existen grabaciones públicas de Infantil Femení para este equipo en YouTube ni OTTs. Revisa el directorio de canales en directo a la derecha por si emiten en vivo durante esta 2ª Fase.</div>`;
      return;
    }

    if (autoSelectFirst || !list.some((v) => v.id === activeVideoId)) {
      activeVideoId = list[0].id;
    }

    grid.innerHTML = list
      .map(
        (v) => `
        <button type="button" class="video-thumb-card ${v.id === activeVideoId ? "active" : ""}" data-vid="${v.id}">
          <div class="thumb-img-wrap">
            <img src="https://i.ytimg.com/vi/${v.youtube_id}/mqdefault.jpg" alt="${v.title}" loading="lazy" />
            <span class="thumb-duration">${v.duration}</span>
          </div>
          <div class="thumb-body">
            <span class="badge badge-blue" style="align-self:flex-start;">${v.team_short}</span>
            <div class="thumb-title">${v.title}</div>
            <div class="muted small">${v.date} · ${v.channel}</div>
          </div>
        </button>`
      )
      .join("");

    grid.querySelectorAll(".video-thumb-card").forEach((card) => {
      card.addEventListener("click", () => {
        activeVideoId = card.getAttribute("data-vid");
        renderVideoPlaylist(teamFilter, false);
      });
    });

    loadVideoIntoPlayer(activeVideoId, 0, false);
    renderActiveVideoClips();
  }

  function loadVideoIntoPlayer(videoId, startSeconds = 0, autoplay = false) {
    const v = (DATA.videoteca.videos || []).find((x) => x.id === videoId);
    if (!v) return;
    const startParam = startSeconds > 0 ? `&start=${startSeconds}` : "";
    const autoParam = autoplay ? `&autoplay=1` : "";
    document.getElementById("video-iframe-container").innerHTML = `
      <iframe
        src="https://www.youtube-nocookie.com/embed/${v.youtube_id}?rel=0${startParam}${autoParam}"
        title="${v.title}"
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        referrerpolicy="strict-origin-when-cross-origin"
        allowfullscreen
      ></iframe>`;

    document.getElementById("video-meta-bar").innerHTML = `
      <div>
        <span class="badge badge-green">${v.relevance}</span>
        <h3 style="margin-top:0.35rem;font-size:1.04rem;">${v.title}</h3>
        <p class="muted small">${v.competition} · Emitido: ${v.date} · Canal: ${v.channel} (${v.duration})</p>
      </div>
      <a class="btn btn-outline" href="${v.url}${startSeconds > 0 ? "&t=" + startSeconds + "s" : ""}" target="_blank" rel="noopener">Ver en YouTube ↗</a>
    `;

    document.getElementById("video-analyst-focus").innerHTML = `
      <h4>🔍 Guía de Observación Táctica para el Entrenador</h4>
      <p class="muted small">${v.analyst_focus}</p>
    `;
  }

  function renderActiveVideoClips() {
    const box = document.getElementById("video-clips-list");
    const map = loadSavedClips();
    const clips = map[activeVideoId] || [];

    if (clips.length === 0) {
      box.innerHTML = `<div class="muted small" style="padding:0.65rem 0;">Aún no has guardado cortes en este partido. Añade un minuto arriba (ej. <code>12:40</code>) para crear marcadores clicables de vídeo.</div>`;
      return;
    }

    box.innerHTML = clips
      .map(
        (c, idx) => `
        <div class="clip-item">
          <div>
            <button type="button" class="clip-jump-btn" data-sec="${c.seconds}">▶ ${c.time}</button>
            <strong>${c.tag}:</strong> <span>${c.note}</span>
          </div>
          <button type="button" class="clip-del-btn" data-del="${idx}" title="Eliminar corte">✕</button>
        </div>`
      )
      .join("");

    box.querySelectorAll(".clip-jump-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        loadVideoIntoPlayer(activeVideoId, Number(btn.getAttribute("data-sec")), true);
      });
    });

    box.querySelectorAll(".clip-del-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-del"));
        const curMap = loadSavedClips();
        if (curMap[activeVideoId]) {
          curMap[activeVideoId].splice(idx, 1);
          saveClipsMap(curMap);
          renderActiveVideoClips();
        }
      });
    });
  }

  function renderAllCharts() {
    const curJ = Number(document.getElementById("jornada-prep-select").value || 1);
    renderMatchPrep(curJ);
    renderQuadrantChart();
    renderEvolutionChart(document.getElementById("evolution-team-select").value);
    renderHomeAwayChart();
    renderPaceChart();
    renderScorersChart(document.getElementById("scorer-team-filter").value);
    renderProbStackedChart();
  }

  async function boot() {
    initTabs();
    initThemeAndPrint();
    DATA = await loadData();

    document.getElementById("last-updated-label").textContent = DATA.metadata.last_updated;
    document.getElementById("footer-links").innerHTML = `
      <a href="${DATA.metadata.urls.phase2_grup_b}" target="_blank" rel="noopener">iSquad 2ª Fase (Grup B) ↗</a>
      <a href="${DATA.metadata.urls.phase1_grup_a}" target="_blank" rel="noopener">1ª Fase Grup A ↗</a>
      <a href="${DATA.metadata.urls.phase1_grup_b}" target="_blank" rel="noopener">1ª Fase Grup B ↗</a>
      <a href="${DATA.metadata.urls.phase1_drets}" target="_blank" rel="noopener">1ª Fase Drets Esportius ↗</a>
    `;

    // Overview toggles
    document.querySelectorAll("#overview-metric-mode .seg-btn").forEach((b) => {
      b.addEventListener("click", () => {
        document.querySelectorAll("#overview-metric-mode .seg-btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        overviewMode = b.getAttribute("data-mode");
        renderComparativeTable();
      });
    });

    document.querySelectorAll("#quadrant-mode-toggle .seg-btn").forEach((b) => {
      b.addEventListener("click", () => {
        document.querySelectorAll("#quadrant-mode-toggle .seg-btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        quadrantMode = b.getAttribute("data-qmode");
        renderQuadrantChart();
      });
    });

    renderHeroKPIs();
    initJornadaPrepSelector();
    renderComparativeTable();
    renderP2LiveTable();
    initEvolutionSelector();
    renderQuadrantChart();
    renderEvolutionChart(DATA.metadata.our_team);
    renderHomeAwayChart();
    renderPaceChart();
    renderH2HCards();
    initScoutingTab();
    initVideotecaTab();
    initScorersTab();
    renderProjectionsAndRoadmap();
    initSimulator();
    initPhase1Archive();
  }

  boot().catch((err) => {
    console.error(err);
    document.body.insertAdjacentHTML(
      "afterbegin",
      `<div style="padding:1rem;background:#dc2626;color:#fff;font-weight:700;">Error cargando datos: ${err.message}</div>`
    );
  });
})();
