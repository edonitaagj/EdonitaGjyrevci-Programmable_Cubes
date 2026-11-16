"""Shikues interaktiv 3D që hapet në shfletues.

Përdorimi (nga rrënja e projektit):
    python -m src.visualization.viewer

Mbledh të gjitha rezultatet nga results/<problemi>/<algoritmi>.json, i luan në
simulatorin zyrtar dhe krijon results/viewer.html: një faqe e vetme, pa internet,
ku zgjidhet problemi dhe algoritmi, struktura rrotullohet me mi dhe montimi
shihet hap pas hapi me rrëshqitës.
"""
import glob
import json
import os
import webbrowser

from src.config import PROBLEM_NAMES, RESULTS_DIR, get_setup, results_dir
from src.connectivity import to_cells
from src.data_loader import load_problem
from src.simulator import Simulator


def _replay(init_pos, moves):
    """Për çdo komandë: [kubi, x, y, z] i pozicionit të ri (nga simulatori zyrtar)."""
    sim = Simulator(init_pos)
    steps = []
    for i in range(0, len(moves), 2):
        cube = moves[i]
        if not sim.step(cube, moves[i + 1]):
            raise ValueError("rezultati përmban një komandë të pavlefshme")
        steps.append([cube] + [int(v) for v in sim.pos_of(cube)])
    return steps


def collect():
    """Të dhënat e të gjitha problemeve dhe algoritmeve, gati për t'u futur në faqe."""
    out = {}
    for name in PROBLEM_NAMES:
        data, setup = load_problem(name), get_setup(name)
        algorithms = {}
        for path in sorted(glob.glob(os.path.join(results_dir(name), "*.json"))):
            with open(path) as f:
                r = json.load(f)
            if "moves" not in r:
                continue
            algorithms[r["algorithm"]] = {
                "fitness": r["fitness"], "cmds": r["cmds"],
                "steps": _replay(data["init_pos"], r["moves"]),
            }
        out[name] = {
            "colours": ["black" if c == "k" else c for c in setup["colours"]],
            "max_cmds": setup["max_cmds"],
            "offset": setup["fitness_offset"],
            "init": to_cells(data["init_pos"]),
            "types": [int(t) for t in data["init_types"]],
            "target": to_cells(data["target_pos"]),
            "target_types": [int(t) for t in data["target_types"]],
            "algorithms": algorithms,
        }
    return out


def build(open_browser=True):
    html = PAGE.replace("/*DATA*/null", json.dumps(collect(), separators=(",", ":")))
    out = os.path.join(RESULTS_DIR, "viewer.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    if open_browser:
        webbrowser.open("file://" + os.path.abspath(out))
    return out


PAGE = r"""<!DOCTYPE html>
<html lang="sq">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Programmable Cubes: shikuesi</title>
<style>
  :root { --bg:#f4f5f7; --panel:#ffffff; --ink:#1c2330; --muted:#5d6675; --line:#d5d9e0;
          --accent:#1f5fbf; --accent-ink:#ffffff; --ok:#2e9e5b; --bad:#d1495b; --edge:rgba(0,0,0,.45); }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#12151b; --panel:#1b2029; --ink:#e8ebf0; --muted:#9aa3b2; --line:#303746;
            --accent:#5b9bf0; --accent-ink:#0b1220; --edge:rgba(0,0,0,.6); }
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { background: var(--bg); color: var(--ink); font: 15px/1.4 system-ui, "Segoe UI", sans-serif;
         display: grid; grid-template-columns: 300px 1fr; }
  aside { background: var(--panel); border-right: 1px solid var(--line); padding: 20px 18px;
          overflow-y: auto; display: flex; flex-direction: column; gap: 20px; }
  h1 { font-size: 17px; margin: 0; }
  h2 { font-size: 12px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
       color: var(--muted); margin: 0 0 8px; }
  .row { display: flex; gap: 6px; flex-wrap: wrap; }
  button { font: inherit; color: var(--ink); background: transparent; border: 1px solid var(--line);
           border-radius: 7px; padding: 7px 11px; cursor: pointer; }
  button:hover { border-color: var(--accent); }
  button[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: var(--accent-ink); }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .stats { display: grid; grid-template-columns: 1fr auto; gap: 5px 12px; font-variant-numeric: tabular-nums; }
  .stats dt { color: var(--muted); } .stats dd { margin: 0; text-align: right; font-weight: 600; }
  .legend { display: grid; gap: 5px; color: var(--muted); font-size: 13px; }
  .sw { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 7px;
        vertical-align: -1px; border: 1px solid var(--edge); }
  label.check { display: flex; gap: 8px; align-items: center; cursor: pointer; }
  main { display: grid; grid-template-rows: 1fr auto; min-width: 0; min-height: 0; }
  canvas { width: 100%; height: 100%; display: block; cursor: grab; touch-action: none; }
  canvas:active { cursor: grabbing; }
  .bar { background: var(--panel); border-top: 1px solid var(--line); padding: 12px 18px;
         display: grid; grid-template-columns: auto 1fr auto; gap: 14px; align-items: center; }
  input[type=range] { width: 100%; accent-color: var(--accent); }
  .step { font-variant-numeric: tabular-nums; color: var(--muted); min-width: 150px; text-align: right; }
  .hint { color: var(--muted); font-size: 13px; margin: 0; }
  @media (max-width: 760px) { body { grid-template-columns: 1fr; grid-template-rows: auto 1fr; }
    aside { border-right: 0; border-bottom: 1px solid var(--line); max-height: 45vh; } }
</style>
</head>
<body>
<aside>
  <h1>Programmable Cubes</h1>
  <section><h2>Problemi</h2><div class="row" id="problems"></div></section>
  <section><h2>Algoritmi</h2><div class="row" id="algorithms"></div></section>
  <section><h2>Ngjyrat</h2>
    <div class="row">
      <button id="byType" aria-pressed="true">Tipet</button>
      <button id="byOk" aria-pressed="false">Saktësia</button>
    </div>
    <div class="legend" id="legend" style="margin-top:10px"></div>
  </section>
  <section>
    <label class="check"><input type="checkbox" id="ghost" checked> Shfaq vendet e zbrazëta të targetit</label>
    <label class="check" style="margin-top:8px"><input type="checkbox" id="targetOnly"> Shfaq vetëm targetin</label>
  </section>
  <section><h2>Gjendja në këtë hap</h2>
    <dl class="stats">
      <dt>Kube të sakta</dt><dd id="sCorrect"></dd>
      <dt>Komanda</dt><dd id="sCmds"></dd>
      <dt>Fitness</dt><dd id="sFit"></dd>
      <dt>Fitness përfundimtar</dt><dd id="sFinal"></dd>
    </dl>
  </section>
  <p class="hint">Tërhiq me mi për ta rrotulluar. Rrotulla e miut zmadhon dhe zvogëlon.</p>
</aside>
<main>
  <canvas id="view"></canvas>
  <div class="bar">
    <button id="play">Luaj</button>
    <input type="range" id="slider" min="0" max="0" value="0" aria-label="Hapi i montimit">
    <div class="step" id="stepLabel"></div>
  </div>
</main>
<script>
const DATA = /*DATA*/null;
const $ = id => document.getElementById(id);
const canvas = $("view"), ctx = canvas.getContext("2d");
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const key = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + (z + 512);

const S = { problem: null, algo: null, step: 0, mode: "type", yaw: -0.9, pitch: 0.45, zoom: 1,
            pos: [], atStep: 0, timer: null };

// 6 faqet e një kubi: normalja dhe 4 kulmet (në njësi gjysmë-kubi)
const FACES = [
  [[ 1,0,0], [[1,-1,-1],[1,1,-1],[1,1,1],[1,-1,1]]],
  [[-1,0,0], [[-1,-1,-1],[-1,-1,1],[-1,1,1],[-1,1,-1]]],
  [[0, 1,0], [[-1,1,-1],[-1,1,1],[1,1,1],[1,1,-1]]],
  [[0,-1,0], [[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1]]],
  [[0,0, 1], [[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]]],
  [[0,0,-1], [[-1,-1,-1],[-1,1,-1],[1,1,-1],[1,-1,-1]]],
];

function buttons(host, names, current, onPick) {
  host.innerHTML = "";
  if (!names.length) { host.innerHTML = '<span class="hint">Ende asnjë rezultat. Ekzekuto main.py.</span>'; return; }
  for (const n of names) {
    const b = document.createElement("button");
    b.textContent = n; b.setAttribute("aria-pressed", n === current);
    b.onclick = () => onPick(n);
    host.appendChild(b);
  }
}

function pickProblem(name) {
  S.problem = name;
  const P = DATA[name];
  P.targetMap = new Map(P.target.map((c, i) => [key(...c), P.target_types[i]]));
  const all = P.init.concat(P.target);
  P.centre = [0, 1, 2].map(a => (Math.min(...all.map(c => c[a])) + Math.max(...all.map(c => c[a]))) / 2);
  P.radius = Math.max(...all.map(c => Math.hypot(c[0] - P.centre[0], c[1] - P.centre[1], c[2] - P.centre[2]))) + 1;
  buttons($("problems"), Object.keys(DATA), name, pickProblem);
  const names = Object.keys(P.algorithms);
  pickAlgo(names.includes(S.algo) ? S.algo : (names[0] || null));
}

function pickAlgo(name) {
  stop();
  S.algo = name;
  const P = DATA[S.problem];
  buttons($("algorithms"), Object.keys(P.algorithms), name, pickAlgo);
  const steps = name ? P.algorithms[name].steps : [];
  $("slider").max = steps.length;
  S.pos = P.init.map(c => c.slice()); S.atStep = 0;
  goTo(steps.length);
  legend();
}

function goTo(step) {
  const P = DATA[S.problem], steps = S.algo ? P.algorithms[S.algo].steps : [];
  step = Math.max(0, Math.min(steps.length, step));
  if (step < S.atStep) { S.pos = P.init.map(c => c.slice()); S.atStep = 0; }
  for (; S.atStep < step; S.atStep++) { const s = steps[S.atStep]; S.pos[s[0]] = [s[1], s[2], s[3]]; }
  S.step = step; $("slider").value = step;
  draw();
}

function isCorrect(P, i) { return P.targetMap.get(key(...S.pos[i])) === P.types[i]; }

function legend() {
  const P = DATA[S.problem], L = $("legend");
  if (S.mode === "ok") {
    L.innerHTML = `<div><span class="sw" style="background:${css("--ok")}"></span>Kub në vend të saktë</div>
      <div><span class="sw" style="background:${css("--bad")}"></span>Kub jo në vend</div>`;
  } else {
    L.innerHTML = P.colours.map((c, t) => `<div><span class="sw" style="background:${c}"></span>Tipi ${t}</div>`).join("");
  }
}

function draw() {
  const P = DATA[S.problem]; if (!P) return;
  const dpr = window.devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) { canvas.width = w * dpr; canvas.height = h * dpr; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
  const scale = Math.min(w, h) / (2.2 * P.radius) * S.zoom;
  const cy = Math.cos(S.yaw), sy = Math.sin(S.yaw), cp = Math.cos(S.pitch), sp = Math.sin(S.pitch);
  // boshti z i të dhënave shkon lart në ekran
  const rot = (x, y, z) => { const a = x * cy - y * sy, b = x * sy + y * cy;
                             return [a, b * sp + z * cp, b * cp - z * sp]; };

  const targetOnly = $("targetOnly").checked;
  const cubes = [];                      // [x, y, z, ngjyra, tejdukshmëria]
  let correct = 0;
  if (targetOnly) {
    P.target.forEach((c, i) => cubes.push([c[0], c[1], c[2], P.colours[P.target_types[i]], 1]));
  } else {
    S.pos.forEach((c, i) => {
      const ok = isCorrect(P, i); correct += ok;
      cubes.push([c[0], c[1], c[2], S.mode === "ok" ? css(ok ? "--ok" : "--bad") : P.colours[P.types[i]], 1]);
    });
    if ($("ghost").checked) {
      const filled = new Set(S.pos.map(c => key(...c)));
      for (const c of P.target) if (!filled.has(key(...c))) cubes.push([c[0], c[1], c[2], "#9aa0a6", 0.22]);
    }
  }
  const solid = new Set(cubes.filter(c => c[4] === 1).map(c => key(c[0], c[1], c[2])));

  const faces = [];
  for (const [x, y, z, colour, alpha] of cubes) {
    for (const [n, corners] of FACES) {
      const rn = rot(n[0], n[1], n[2]);
      if (rn[2] >= 0) continue;                                      // faqja shikon larg nga kamera
      if (alpha === 1 && solid.has(key(x + n[0], y + n[1], z + n[2]))) continue;   // e mbuluar nga fqinji
      const pts = corners.map(k => rot(x - P.centre[0] + k[0] / 2, y - P.centre[1] + k[1] / 2, z - P.centre[2] + k[2] / 2));
      const depth = (pts[0][2] + pts[1][2] + pts[2][2] + pts[3][2]) / 4;
      const shade = n[2] === 1 ? 0 : (n[0] !== 0 ? 0.16 : 0.3);      // sipër e ndritshme, anët më të errëta
      faces.push([depth, pts, colour, alpha, shade]);
    }
  }
  faces.sort((a, b) => b[0] - a[0]);                                  // nga më e largëta te më e afërta
  ctx.lineWidth = 0.6; ctx.lineJoin = "round"; ctx.strokeStyle = css("--edge");
  for (const [, pts, colour, alpha, shade] of faces) {
    ctx.beginPath();
    pts.forEach((p, i) => { const X = w / 2 + p[0] * scale, Y = h / 2 - p[1] * scale; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); });
    ctx.closePath();
    ctx.globalAlpha = alpha; ctx.fillStyle = colour; ctx.fill();
    if (alpha === 1) { ctx.fillStyle = `rgba(0,0,0,${shade})`; ctx.fill(); ctx.stroke(); }
  }
  ctx.globalAlpha = 1;

  const A = S.algo ? P.algorithms[S.algo] : null, n = P.init.length;
  const fit = (c, l) => -((0.9 * c / n + 0.1 * (1 - l / P.max_cmds)) - P.offset) / (1 - P.offset);
  $("sCorrect").textContent = targetOnly ? "–" : `${correct} / ${n}`;
  $("sCmds").textContent = targetOnly ? "–" : S.step;
  $("sFit").textContent = targetOnly ? "–" : fit(correct, S.step).toFixed(4);
  $("sFinal").textContent = A ? A.fitness.toFixed(4) : "–";
  $("stepLabel").textContent = A ? `komanda ${S.step} nga ${A.steps.length}` : "pa algoritëm";
}

function stop() { clearInterval(S.timer); S.timer = null; $("play").textContent = "Luaj"; }
$("play").onclick = () => {
  if (S.timer) return stop();
  const total = +$("slider").max; if (!total) return;
  if (S.step >= total) goTo(0);
  const jump = Math.max(1, Math.round(total / 400));               // rreth 15 sekonda për çdo problem
  $("play").textContent = "Ndal";
  S.timer = setInterval(() => { goTo(S.step + jump); if (S.step >= total) stop(); }, 40);
};
$("slider").oninput = e => { stop(); goTo(+e.target.value); };
const setMode = m => { S.mode = m; $("byType").setAttribute("aria-pressed", m === "type");
                       $("byOk").setAttribute("aria-pressed", m === "ok"); legend(); draw(); };
$("byType").onclick = () => setMode("type"); $("byOk").onclick = () => setMode("ok");
$("ghost").onchange = draw; $("targetOnly").onchange = draw;

let drag = null;
canvas.onpointerdown = e => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); };
canvas.onpointermove = e => { if (!drag) return;
  S.yaw += (e.clientX - drag[0]) * 0.008;
  S.pitch = Math.max(-1.5, Math.min(1.5, S.pitch + (e.clientY - drag[1]) * 0.008));
  drag = [e.clientX, e.clientY]; draw(); };
canvas.onpointerup = canvas.onpointercancel = () => { drag = null; };
canvas.addEventListener("wheel", e => { e.preventDefault();
  S.zoom = Math.max(0.3, Math.min(6, S.zoom * (e.deltaY < 0 ? 1.1 : 0.9))); draw(); }, { passive: false });
window.addEventListener("resize", draw);
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { legend(); draw(); });

pickProblem(Object.keys(DATA)[0]);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    print("ruajtur te", os.path.relpath(build()))