/* LiteMatic Gallery — UI glue: catalogue, loading, camera modes, minimap. */
import { createEngine } from "./engine.js";

const canvas = document.getElementById("gl");
const $ = (id) => document.getElementById(id);

const els = {
  list: $("list"), search: $("search"), title: $("title"), desc: $("desc"),
  stats: $("stats"), dlMain: $("dlMain"), dlLegacy: $("dlLegacy"),
  download: $("btnDownload"), loader: $("loader"), loaderTxt: $("loaderTxt"),
  spin: $("btnSpin"), sky: $("btnSky"), modeOrbit: $("modeOrbit"),
  modeWalk: $("modeWalk"), panel: $("panel"), panelToggle: $("panelToggle"),
  hudState: $("hudState"), help: $("btnHelp"), helpDialog: $("help"),
  cut: $("cut"), cutVal: $("cutVal"),
  toast: $("toast"), minimap: $("minimap"),
};

let engine;
try {
  engine = createEngine(canvas);
} catch (err) {
  els.loaderTxt.textContent = err.message;
  throw err;
}

const SKIES = [
  { top: [0.055, 0.075, 0.145], bottom: [0.14, 0.17, 0.28], name: "ночь" },
  { top: [0.075, 0.11, 0.22], bottom: [0.28, 0.20, 0.34], name: "сумерки" },
  { top: [0.62, 0.76, 0.95], bottom: [0.86, 0.9, 0.94], name: "день" },
  { top: [0.03, 0.05, 0.1], bottom: [0.1, 0.05, 0.12], name: "полночь" },
];
let skyIndex = 0;

const state = {
  catalogue: [],
  current: null,
  spinning: false,
  dragging: false,
  panning: false,
  lastX: 0,
  lastY: 0,
  pointerLocked: false,
};

// ------------------------------------------------------------------ formatting
const fmt = (n) => n.toLocaleString("ru-RU");

function toast(msg) {
  els.toast.textContent = msg;
  els.toast.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => els.toast.classList.remove("show"), 2200);
}

function applySky(i) {
  const s = SKIES[i % SKIES.length];
  engine.sky.top = s.top;
  engine.sky.bottom = s.bottom;
  return s.name;
}

// ------------------------------------------------------------------ catalogue
async function loadCatalogue() {
  const res = await fetch("structures.json", { cache: "no-cache" });
  if (!res.ok) throw new Error("structures.json: HTTP " + res.status);
  const data = await res.json();
  state.catalogue = data.structures || [];
  renderList(state.catalogue);
  if (state.catalogue.length) {
    const wanted = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
    const entry = state.catalogue.find((s) => s.id === wanted) || state.catalogue[0];
    await select(entry.id);
  }
}

function renderList(items) {
  els.list.innerHTML = "";
  for (const s of items) {
    const btn = document.createElement("button");
    btn.className = "entry";
    btn.dataset.id = s.id;
    btn.innerHTML = `
      <img src="${s.thumb}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">
      <span class="meta"><strong>${s.name}</strong>
      <span>${fmt(s.count)} блоков · ${s.size[0]}×${s.size[1]}×${s.size[2]}</span></span>`;
    btn.addEventListener("click", () => select(s.id));
    els.list.appendChild(btn);
  }
}

// ------------------------------------------------------------------ selection
async function select(id) {
  const entry = state.catalogue.find((s) => s.id === id);
  if (!entry) return;
  state.current = entry;
  history.replaceState(null, "", "#/" + id);

  [...els.list.children].forEach((el) => el.classList.toggle("active", el.dataset.id === id));
  els.title.textContent = entry.name;
  els.desc.textContent = entry.description;
  els.stats.innerHTML = `
    <dt>Блоков</dt><dd>${fmt(entry.count)}</dd>
    <dt>Размер</dt><dd>${entry.size.join(" × ")}</dd>
    <dt>Палитра</dt><dd>${entry.palette_size} видов</dd>
    <dt>Minecraft</dt><dd>${entry.minecraft}</dd>`;
  els.dlMain.href = "structures/" + entry.file;
  els.dlMain.setAttribute("download", entry.file);
  els.dlMain.textContent = "⬇ " + entry.minecraft;
  const legacy = entry.file.replace(".litematic", "-mc1.20.4.litematic");
  els.dlLegacy.href = "structures/" + legacy;
  els.dlLegacy.setAttribute("download", legacy);
  els.download.href = "structures/" + entry.file;
  els.download.setAttribute("download", entry.file);

  els.loader.classList.remove("hide");
  els.loaderTxt.textContent = "собираю воксели…";
  await new Promise((r) => setTimeout(r, 30));

  try {
    const res = await fetch(entry.json, { cache: "no-cache" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const payload = await res.json();
    const world = new engine.World(payload);
    engine.setWorld(world);
    drawMinimap(world);
    els.loader.classList.add("hide");
    applyCut();
    if (engine.cam.mode === "walk") engine.setWalkMode(true);
  } catch (err) {
    els.loaderTxt.textContent = "не удалось загрузить постройку: " + err.message;
  }
}

// ------------------------------------------------------------------ minimap
const mm = els.minimap.getContext("2d");
let mmBase = null;
function drawMinimap(world) {
  const size = els.minimap.width;
  mm.clearRect(0, 0, size, size);
  const sx = size / world.W, sz = size / world.D;
  // ground layer: highest solid block per column
  for (let z = 0; z < world.D; z++) {
    for (let x = 0; x < world.W; x++) {
      const y = world.topY(x, z);
      if (y < 0) continue;
      const pi = world.idx(x, y, z);
      if (pi < 0) continue;
      const c = world.colors[pi];
      // fake height shading
      const shade = 0.5 + 0.5 * (y / Math.max(1, world.H));
      mm.fillStyle = `rgb(${c[0] * shade | 0},${c[1] * shade | 0},${c[2] * shade | 0})`;
      mm.fillRect(x * sx, z * sz, Math.ceil(sx), Math.ceil(sz));
    }
  }
  mm.strokeStyle = "#6ea8ff88";
  mm.lineWidth = 1;
  mm.strokeRect(0.5, 0.5, size - 1, size - 1);
  mmBase = mm.getImageData(0, 0, size, size);
}

// ------------------------------------------------------------------ camera input
canvas.addEventListener("contextmenu", (e) => e.preventDefault());

canvas.addEventListener("pointerdown", (e) => {
  if (engine.cam.mode === "walk") {
    // first click grabs the mouse; after that mousemove drives the look
    if (!state.pointerLocked) canvas.requestPointerLock?.();
    return;
  }
  state.dragging = true;
  state.panning = e.button === 2;
  state.lastX = e.clientX;
  state.lastY = e.clientY;
  canvas.setPointerCapture(e.pointerId);
});

canvas.addEventListener("pointerup", (e) => {
  state.dragging = false;
  state.panning = false;
  try { canvas.releasePointerCapture(e.pointerId); } catch (_) { /* noop */ }
});

canvas.addEventListener("pointermove", (e) => {
  if (engine.cam.mode === "walk") {
    if (!state.pointerLocked) return;
    const cam = engine.cam, pl = engine.player;
    pl.yaw -= e.movementX * 0.0024;
    pl.pitch = clamp(pl.pitch - e.movementY * 0.0024, -1.52, 1.52);
    return;
  }
  if (!state.dragging) return;
  const cam = engine.cam;
  const dx = e.clientX - state.lastX, dy = e.clientY - state.lastY;
  state.lastX = e.clientX;
  state.lastY = e.clientY;
  if (state.panning) {
    const sinA = Math.sin(cam.az), cosA = Math.cos(cam.az);
    cam.target[0] -= (dx * cosA + dy * sinA) * cam.dist * 0.0016;
    cam.target[2] -= (-dx * sinA + dy * cosA) * cam.dist * 0.0016;
  } else {
    cam.az -= dx * 0.0075;
    cam.el = clamp(cam.el + dy * 0.006, 0.05, 1.45);
  }
});

canvas.addEventListener("wheel", (e) => {
  if (engine.cam.mode !== "orbit") return;
  e.preventDefault();
  engine.cam.dist = clamp(engine.cam.dist * (1 + Math.sign(e.deltaY) * 0.09), 6, 600);
}, { passive: false });

document.addEventListener("pointerlockchange", () => {
  state.pointerLocked = document.pointerLockElement === canvas;
});

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

window.addEventListener("keydown", (e) => {
  const k = e.key.toLowerCase();
  if (k === "r" && engine.cam.mode === "orbit" && engine.world) {
    engine.frameWorld(engine.world);
  }
  if (k === "f" && engine.cam.mode === "walk") {
    engine.player.fly = !engine.player.fly;
    toast(engine.player.fly ? "Полёт включён ✈" : "Полёт выключен");
  }
  if (k === "escape") exitWalk();
  if (k === "e") togglePanel();
});

// ------------------------------------------------------------------ modes
function enterWalk() {
  if (!engine.world) return;
  document.body.classList.add("walk");
  engine.setWalkMode(true);
  els.modeWalk.classList.add("on");
  els.modeOrbit.classList.remove("on");
  // spawn on top of the build's centre column
  const w = engine.world;
  const sx = Math.floor(w.W / 2), sz = Math.floor(w.D / 2);
  const y = Math.max(w.topY(sx, sz), 0);
  engine.player.pos = [sx + 0.5, y + 1.001, sz + 0.5];
  engine.player.vel = [0, 0, 0];
  engine.player.yaw = -Math.PI * 0.25;
  engine.player.pitch = -0.08;
  canvas.requestPointerLock?.();
  toast("Режим игрока: WASD, Space, F — полёт");
}

function exitWalk() {
  document.body.classList.remove("walk");
  engine.setWalkMode(false);
  els.modeWalk.classList.remove("on");
  els.modeOrbit.classList.add("on");
  if (document.pointerLockElement) document.exitPointerLock();
}

els.modeOrbit.addEventListener("click", exitWalk);
els.modeWalk.addEventListener("click", enterWalk);

// ------------------------------------------------------------------ panel
function togglePanel() {
  els.panel.classList.toggle("collapsed");
}
els.panelToggle.addEventListener("click", togglePanel);

els.search.addEventListener("input", () => {
  const q = els.search.value.trim().toLowerCase();
  const items = q
    ? state.catalogue.filter((s) => (s.name + " " + s.description).toLowerCase().includes(q))
    : state.catalogue;
  renderList(items);
  [...els.list.children].forEach((el) =>
    el.classList.toggle("active", state.current && el.dataset.id === state.current.id));
});

els.spin.addEventListener("click", () => {
  state.spinning = !state.spinning;
  els.spin.classList.toggle("on", state.spinning);
});
els.sky.addEventListener("click", () => {
  skyIndex = (skyIndex + 1) % SKIES.length;
  toast("Фон: " + applySky(skyIndex));
});
els.help.addEventListener("click", () => els.helpDialog.showModal());

function applyCut() {
  const w = engine.world;
  if (!w) return;
  const v = Number(els.cut.value);
  if (v >= 100) {
    engine.setCutY(null);
    els.cutVal.textContent = "выкл";
    return;
  }
  const y = Math.round((v / 100) * (w.H - 1)) + 0.02;
  engine.setCutY(y);
  els.cutVal.textContent = "Y ≤ " + Math.round(y);
}
els.cut.addEventListener("input", applyCut);

// ------------------------------------------------------------------ HUD
let lastHud = 0;
function updateHud(now) {
  if (now - lastHud < 120) return;
  lastHud = now;
  if (engine.cam.mode !== "walk") { els.hudState.textContent = ""; return; }
  const p = engine.player.pos;
  els.hudState.textContent =
    `x ${p[0].toFixed(1)}  y ${p[1].toFixed(1)}  z ${p[2].toFixed(1)}` +
    (engine.player.fly ? "  ·  полёт" : (engine.player.onGround ? "  ·  на земле" : "  ·  в воздухе"));
  drawPlayerOnMinimap();
}

const mmSize = els.minimap.width;
function drawPlayerOnMinimap() {
  if (!engine.world) return;
  const w = engine.world;
  const p = engine.player.pos;
  const px = (p[0] / w.W) * mmSize, pz = (p[2] / w.D) * mmSize;
  if (mmBase) mm.putImageData(mmBase, 0, 0);
  mm.save();
  mm.beginPath();
  mm.arc(px, pz, 4, 0, Math.PI * 2);
  mm.fillStyle = "#ffd166";
  mm.fill();
  mm.strokeStyle = "#101722";
  mm.lineWidth = 1.5;
  mm.stroke();
  mm.restore();
}

// ------------------------------------------------------------------ loop
let last = performance.now();
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  if (state.spinning && engine.cam.mode === "orbit") engine.cam.az += dt * 0.26;
  if (engine.cam.mode === "walk") engine.updatePlayer(dt, engine.world);
  engine.draw();
  updateHud(now);
  requestAnimationFrame(frame);
}

// ------------------------------------------------------------------ start
(async function start() {
  applySky(skyIndex);
  engine.bindInput();
  try {
    await loadCatalogue();
    els.loader.classList.add("hide");
  } catch (err) {
    els.loaderTxt.innerHTML =
      `Не удалось загрузить галерею.<br><small>${err.message}</small><br>` +
      `<small>Сайт нужно открывать через START.bat (локальный сервер), а не двойным кликом по index.html.</small>`;
    return;
  }
  requestAnimationFrame(frame);
})();

// expose a tiny API for debugging / tests
window.gallery = { engine, state, select };
