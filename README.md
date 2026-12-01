# 🤾‍♀️ CH Igualada Infantil Femení A · Hub de Scouting y Analítica FCH

Aplicación web interactiva de inteligencia deportiva, goles, gráficas y simulación táctica para el cuerpo técnico del **Club Handbol Igualada Infantil Femení A** en la **Lliga Catalana Infantil Femenina · Segunda Fase – Sèrie A1 – Grup B** (`Temporada 2026/2027`, Federació Catalana d'Handbol).

## ✨ Características para el Entrenador
1. **🎯 Pizarra & Ficha Táctica Automática del Próximo Rival:** Detecta automáticamente la siguiente jornada pendiente (con selector de las 14 jornadas), radar comparativo 0–100, claves de ataque/defensa, jugadoras a vigilar y probabilidad de victoria/empate/derrota.
2. **📊 Laboratorio de Gráficas y Goles:**
   - Mapa de cuadrantes **Ataque (`GF/PJ`) vs Solidez Defensiva (`GC/PJ`)** con filtro *Global* vs *Solo Rivales Nivel Sèrie A1*.
   - Curva de **evolución de goles anotados y encajados** jornada a jornada para los 8 equipos.
   - Radiografía **Local vs Visitante** y comparativa de **Ritmo de partido (`goles totales/PJ`)**.
3. **🔍 Scouting Exhaustivo (8 Equipos):** Dossieres completos de `MGC Mútua Handbol Ribes`, `Handbol Sant Quirze Verd`, `Mubak BM La Roca`, `CEH Vendrell`, `Cooperativa Sant Boi A`, `UE Sarrià`, `Handbol Poblenou Blanc` y `CH Igualada A`, con resultados de 1ª Fase y *goal averages* particulares.
4. **🥅 Goleadoras y Auditoría de Actas FCH:** Cruza las actas de grupo (identificando volcados en dorsal único al minuto `1'`) con el acumulado real en la pestaña oficial `Plantilla` de cada equipo e identifica jugadoras *Invitadas*.
5. **🗓️ Calendario 2ª Fase, Pronóstico Monte Carlo (25.000 sims) y Simulador «¿Qué pasa si...?»:** Permite al entrenador teclear marcadores hipotéticos en cualquiera de las 14 jornadas y ver la clasificación resultante en vivo.
6. **🔄 Actualización Automática Cada Lunes (`07:00 CET`):** El flujo `.github/workflows/update-monday.yml` conecta cada lunes por la mañana con iSquad (`id=1041165`) mediante Playwright Chromium, extrae los marcadores del fin de semana y las goleadoras, recalcula las 25.000 simulaciones y redespliega GitHub Pages automáticamente.

---

## 🚀 Cómo Publicar en tu GitHub Pages en 3 Pasos

1. Crea un repositorio nuevo (público) en GitHub, por ejemplo:  
   `https://github.com/rafachavero/ch-igualada-inf-fem-a` *(sin inicializar con README)*.
2. Sube esta carpeta desde PowerShell o terminal:
   ```powershell
   cd ruta\a\esta\carpeta
   git remote add origin https://github.com/rafachavero/ch-igualada-inf-fem-a.git
   git push -u origin main
   ```
3. En tu repositorio de GitHub ve a **Settings → Pages**:
   - En **Build and deployment → Source**, elige **GitHub Actions** *(o bien `Deploy from a branch` → `main` / `/ (root)` — ¡ambas opciones están soportadas automáticamente!)*.
   - Tu web quedará publicada en: `https://rafachavero.github.io/ch-igualada-inf-fem-a/`
   - En la pestaña **Actions**, cada lunes a las **07:00h** se ejecutará sola tras la jornada del fin de semana (y también tienes el botón **Run workflow** por si quieres actualizarla el domingo por la noche).
