/* LiteMatic gallery — hand-rolled WebGL2 voxel viewer (no libraries). */
(() => {
  "use strict";

  const canvas = document.getElementById("gl");
  const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });
  if (!gl) {
    document.body.innerHTML = "<p style='color:#fff;font:16px sans-serif;padding:40px'>WebGL2 недоступен в этом браузере 😢</p>";
    return;
  }

  const bgThemes = [
    { top: [0.05, 0.07, 0.14], bottom: [0.10, 0.13, 0.23] },
    { top: [0.03, 0.05, 0.11], bottom: [0.22, 0.13, 0.20] },
    { top: [0.90, 0.90, 0.88], bottom: [0.75, 0.74, 0.70] },
  ];
  let bgIndex = 0;

  // ---------------------------------------------------------------- shaders
  const VS = `#version 300 es
  layout(location=0) in vec3 aPos;
  layout(location=1) in vec3 aNormal;
  layout(location=2) in vec3 aColor;
  layout(location=3) in float aEmit;
  uniform mat4 uViewProj;
  out vec3 vNormal; out vec3 vColor; out float vEmit; out vec3 vWorld;
  void main() {
    vNormal = aNormal; vColor = aColor; vEmit = aEmit;
    vWorld = aPos;
    gl_Position = uViewProj * vec4(aPos, 1.0);
  }`;

  const FS = `#version 300 es
  precision highp float;
  in vec3 vNormal; in vec3 vColor; in float vEmit; in vec3 vWorld;
  uniform vec3 uLightDir;
  uniform vec3 uCam;
  uniform vec3 uFogTop;
  uniform vec3 uFogBottom;
  out vec4 frag;
  void main() {
    vec3 n = normalize(vNormal);
    float key = max(dot(n, normalize(uLightDir)), 0.0);
    float fill = max(dot(n, normalize(vec3(0.6, 0.35, 0.9))), 0.0) * 0.35;
    float amb = 0.52 + 0.22 * n.y;
    float lum = amb + key * 0.58 + fill;
    vec3 col = vColor * lum;
    // warm emission for lanterns / windows
    col = mix(col, vColor * 1.18 + vec3(0.22, 0.13, 0.03), clamp(vEmit, 0.0, 1.0));
    // rim light along silhouette
    float rim = pow(1.0 - abs(dot(n, normalize(uCam - vWorld))), 3.0);
    col += rim * 0.10 * vec3(0.55, 0.72, 1.0);
    // distance haze
    float d = length(uCam - vWorld);
    float fog = smoothstep(52.0, 165.0, d);
    vec3 fogCol = mix(uFogBottom, uFogTop, clamp(vWorld.y * 0.02 + 0.4, 0.0, 1.0));
    col = mix(col, fogCol, fog * 0.85);
    frag = vec4(col, 1.0);
  }`;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    return sh;
  }
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);

  const U = {
    viewProj: gl.getUniformLocation(prog, "uViewProj"),
    lightDir: gl.getUniformLocation(prog, "uLightDir"),
    cam: gl.getUniformLocation(prog, "uCam"),
    fogTop: gl.getUniformLocation(prog, "uFogTop"),
    fogBottom: gl.getUniformLocation(prog, "uFogBottom"),
  };

  // ---------------------------------------------------------------- maths
  const M = {
    ident: () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]),
    mul(a, b) {
      const o = new Float32Array(16);
      for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
        o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
      }
      return o;
    },
    perspective(fovy, aspect, near, far) {
      const f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far);
      return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]);
    },
    lookAt(eye, center, up) {
      let z0 = eye[0] - center[0], z1 = eye[1] - center[1], z2 = eye[2] - center[2];
      let len = Math.hypot(z0, z1, z2) || 1; z0 /= len; z1 /= len; z2 /= len;
      let x0 = up[1] * z2 - up[2] * z1, x1 = up[2] * z0 - up[0] * z2, x2 = up[0] * z1 - up[1] * z0;
      len = Math.hypot(x0, x1, x2) || 1; x0 /= len; x1 /= len; x2 /= len;
      const y0 = z1 * x2 - z2 * x1, y1 = z2 * x0 - z0 * x2, y2 = z0 * x1 - z1 * x0;
      return new Float32Array([
        x0, y0, z0, 0, x1, y1, z1, 0, x2, y2, z2, 0,
        -(x0 * eye[0] + x1 * eye[1] + x2 * eye[2]),
        -(y0 * eye[0] + y1 * eye[1] + y2 * eye[2]),
        -(z0 * eye[0] + z1 * eye[1] + z2 * eye[2]), 1,
      ]);
    },
  };

  // ---------------------------------------------------------------- geometry builder
  const CUBE_FACES = [
    { n: [0, 1, 0], v: [[0, 1, 0], [0, 1, 1], [1, 1, 1], [1, 1, 0]], shade: 1.00 },
    { n: [0, -1, 0], v: [[0, 0, 1], [0, 0, 0], [1, 0, 0], [1, 0, 1]], shade: 0.55 },
    { n: [0, 0, 1], v: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], shade: 0.90 },
    { n: [0, 0, -1], v: [[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0]], shade: 0.66 },
    { n: [1, 0, 0], v: [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]], shade: 0.78 },
    { n: [-1, 0, 0], v: [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]], shade: 0.62 },
  ];

  function pushBox(out, x0, y0, z0, x1, y1, z1, col, emit, jitter) {
    const r = col[0] / 255 * jitter, g = col[1] / 255 * jitter, b = col[2] / 255 * jitter;
    for (const f of CUBE_FACES) {
      const sh = f.shade;
      const idx = [0, 1, 2, 0, 2, 3];
      for (const i of idx) {
        const v = f.v[i];
        out.push(
          x0 + v[0] * (x1 - x0), y0 + v[1] * (y1 - y0), z0 + v[2] * (z1 - z0),
          f.n[0], f.n[1], f.n[2],
          r * sh, g * sh, b * sh,
          emit,
        );
      }
    }
  }

  function hash(x, y, z) {
    let h = x * 374761393 + y * 668265263 + z * 2147483647;
    h = (h ^ (h >> 13)) * 1274126177;
    return ((h ^ (h >> 16)) & 0xffff) / 65535;
  }

  const FLAT = new Set(["short_grass", "fern", "large_fern", "pink_petals", "dandelion", "poppy",
    "oxeye_daisy", "azure_bluet", "torchflower", "lily_of_the_valley", "wither_rose", "red_mushroom",
    "brown_mushroom", "crimson_roots", "warped_roots", "lily_pad", "moss_carpet", "red_carpet",
    "brown_carpet", "white_carpet", "wheat", "beetroots", "carrots", "potatoes", "dead_bush",
    "potted_fern", "potted_poppy", "potted_red_mushroom", "potted_flowering_azalea_bush", "flower_pot"]);

  function buildMesh(data) {
    const { colors, voxels, bounds } = data;
    const W = bounds[3] + 1, H = bounds[4] + 1, D = bounds[5] + 1;
    // occupancy grid: -1 empty, 1 = opaque cube, 2 = transparent-ish
    const occ = new Int8Array(W * H * D).fill(-1);
    const at = (x, y, z) => (x < 0 || y < 0 || z < 0 || x >= W || y >= H || z >= D) ? -1 : occ[x + W * (y + H * z)];

    const OPAQUE_SKIP = new Set([1, 2, 5, 3]);  // kinds that don't hide neighbours
    for (const v of voxels) {
      const [x, y, z, ci, kind, shape] = v;
      if (shape === 0 && kind === 0) occ[x + W * (y + H * z)] = 1;
      else if (kind === 1) occ[x + W * (y + H * z)] = 2;
    }

    const out = [];
    for (const v of voxels) {
      const [x, y, z, ci, kind, shape, meta] = v;
      const col = colors[ci];
      const emit = kind === 4 ? 1 : (kind === 5 ? 0.6 : 0);
      const jit = (kind === 2 || kind === 1) ? 0.9 + hash(x, y, z) * 0.2 : 1;
      const c = [col[0], col[1], col[2]];

      if (kind === 3) { // flat plants
        pushBox(out, x + 0.25, y + 0.05, z + 0.25, x + 0.75, y + 0.11, z + 0.75, c, emit * 0.5, jit);
        continue;
      }
      if (kind === 2) { // leaves
        const j = 0.05;
        pushBox(out, x - j, y - j, z - j, x + 1 + j, y + 1 + j, z + 1 + j, c, 0, jit);
        continue;
      }
      if (shape === 1) { pushBox(out, x, y, z, x + 1, y + 0.5, z + 1, c, emit, jit); continue; }
      if (shape === 2) { pushBox(out, x, y + 0.5, z, x + 1, y + 1, z + 1, c, emit, jit); continue; }
      if (shape === 3) { // stairs with real facing
        const top = (meta & 4) !== 0;
        const facing = ["north", "south", "east", "west"][meta & 3];
        const yb = top ? y + 0.5 : y, yt = top ? y + 1 : y + 0.5;
        pushBox(out, x, yb, z, x + 1, yt, z + 1, c, emit, jit);  // full half
        const y0 = top ? y : y + 0.5, y1 = top ? y + 0.5 : y + 1;
        if (facing === "north") pushBox(out, x, y0, z, x + 1, y1, z + 0.5, c, emit * 0.5, jit);
        else if (facing === "south") pushBox(out, x, y0, z + 0.5, x + 1, y1, z + 1, c, emit * 0.5, jit);
        else if (facing === "east") pushBox(out, x + 0.5, y0, z, x + 1, y1, z + 1, c, emit * 0.5, jit);
        else pushBox(out, x, y0, z, x + 0.5, y1, z + 1, c, emit * 0.5, jit);
        continue;
      }
      if (shape === 4) { pushBox(out, x + 0.36, y, z + 0.36, x + 0.64, y + 1, z + 0.64, c, emit, jit); continue; }
      if (shape === 5) { // panes: glassy glowing plane
        if (meta === 1) pushBox(out, x + 0.43, y, z + 0.04, x + 0.57, y + 1, z + 0.96, c, 1, jit);
        else pushBox(out, x + 0.04, y, z + 0.43, x + 0.96, y + 1, z + 0.57, c, 1, jit);
        continue;
      }
      if (shape === 6) { pushBox(out, x + 0.05, y, z + 0.05, x + 0.95, y + 1, z + 0.95, c, emit, jit); continue; }
      if (shape === 7) { pushBox(out, x + 0.3, y, z + 0.3, x + 0.7, y + 0.5, z + 0.7, c, 1, jit); continue; }

      // full cube: skip fully hidden faces
      const faces = [];
      if (at(x, y + 1, z) !== 1) faces.push([0, 1, 0, [[0,1,0],[0,1,1],[1,1,1],[1,1,0]], 1.00]);
      if (at(x, y - 1, z) !== 1) faces.push([0,-1, 0, [[0,0,1],[0,0,0],[1,0,0],[1,0,1]], 0.55]);
      if (at(x, y, z + 1) !== 1) faces.push([0, 0, 1, [[0,0,1],[1,0,1],[1,1,1],[0,1,1]], 0.90]);
      if (at(x, y, z - 1) !== 1) faces.push([0, 0,-1, [[1,0,0],[0,0,0],[0,1,0],[1,1,0]], 0.66]);
      if (at(x + 1, y, z) !== 1) faces.push([1, 0, 0, [[1,0,1],[1,0,0],[1,1,0],[1,1,1]], 0.78]);
      if (at(x - 1, y, z) !== 1) faces.push([-1,0, 0, [[0,0,0],[0,0,1],[0,1,1],[0,1,0]], 0.62]);
      for (const [nx, ny, nz, quad, shade] of faces) {
        const r = c[0] / 255 * jit * shade, g = c[1] / 255 * jit * shade, b = c[2] / 255 * jit * shade;
        for (const i of [0, 1, 2, 0, 2, 3]) {
          const vtx = quad[i];
          out.push(x + vtx[0], y + vtx[1], z + vtx[2], nx, ny, nz, r, g, b, emit);
        }
      }
    }
    return new Float32Array(out);
  }

  const STRIDE = 10 * 4;
  let mesh = null;
  let meshVao = null;
  let vertCount = 0;

  function uploadMesh(data) {
    const verts = buildMesh(data);
    vertCount = verts.length / 10;
    if (!meshVao) meshVao = gl.createVertexArray();
    gl.bindVertexArray(meshVao);
    if (!mesh) mesh = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh);
    gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
    const S = STRIDE;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, S, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, S, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, S, 24);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, S, 36);
    gl.bindVertexArray(null);
    return data.bounds;
  }

  // ---------------------------------------------------------------- camera state
  const cam = { az: Math.PI * 0.25, el: 0.62, dist: 90, target: [0, 0, 0], center: [0, 0, 0] };
  let autoSpin = false;
  let bounds = [0, 0, 0, 1, 1, 1];

  function frameBounds(b) {
    bounds = b;
    cam.target = [(b[0] + b[3] + 1) / 2, (b[1] + b[4] + 1) / 2, (b[2] + b[5] + 1) / 2];
    cam.center = cam.target.slice();
    const size = Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) + 2;
    cam.dist = size * 1.85;
  }

  // ---------------------------------------------------------------- input
  let dragging = false, panning = false, lastX = 0, lastY = 0;
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => {
    dragging = true; panning = e.button === 2;
    lastX = e.clientX; lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointerup", (e) => {
    dragging = false; panning = false;
    try { canvas.releasePointerCapture(e.pointerId); } catch (_) { /* ignore */ }
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    lastX = e.clientX; lastY = e.clientY;
    if (panning) {
      const sinA = Math.sin(cam.az), cosA = Math.cos(cam.az);
      cam.target[0] -= (dx * cosA + dy * sinA) * cam.dist * 0.0016;
      cam.target[2] -= (-dx * sinA + dy * cosA) * cam.dist * 0.0016;
    } else {
      cam.az -= dx * 0.0075;
      cam.el = Math.min(1.45, Math.max(0.06, cam.el + dy * 0.006));
    }
  });
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    cam.dist = Math.min(420, Math.max(8, cam.dist * (1 + Math.sign(e.deltaY) * 0.09)));
  }, { passive: false });

  let lastPinch = 0;
  canvas.addEventListener("touchmove", (e) => {
    if (e.touches.length === 2) {
      const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
      if (lastPinch) cam.dist = Math.min(420, Math.max(8, cam.dist * (lastPinch / d)));
      lastPinch = d;
    }
  }, { passive: true });
  canvas.addEventListener("touchend", () => { lastPinch = 0; });

  window.addEventListener("keydown", (e) => {
    if (e.key === "r" || e.key === "R" || e.key === "к" || e.key === "К") frameBounds(bounds);
  });

  // ---------------------------------------------------------------- render loop
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.floor(innerWidth * dpr);
    canvas.height = Math.floor(innerHeight * dpr);
    gl.viewport(0, 0, canvas.width, canvas.height);
  }
  addEventListener("resize", resize);
  resize();

  const theme = bgThemes[0];
  let time = 0;
  let last = performance.now();

  function draw(now) {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (autoSpin) cam.az += dt * 0.28;

    const aspect = canvas.width / canvas.height;
    const proj = M.perspective(0.72, aspect, 0.5, 900);
    const ce = Math.cos(cam.el), se = Math.sin(cam.el);
    const eye = [
      cam.target[0] + Math.sin(cam.az) * ce * cam.dist,
      cam.target[1] + se * cam.dist,
      cam.target[2] + Math.cos(cam.az) * ce * cam.dist,
    ];
    const view = M.lookAt(eye, cam.target, [0, 1, 0]);
    const vp = M.mul(proj, view);

    gl.clearColor(theme.top[0], theme.top[1], theme.top[2], 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);

    if (meshVao && vertCount > 0) {
      gl.useProgram(prog);
      gl.uniformMatrix4fv(U.viewProj, false, vp);
      gl.uniform3f(U.lightDir, -0.55, 0.78, 0.42);
      gl.uniform3fv(U.cam, eye);
      gl.uniform3fv(U.fogTop, theme.top);
      gl.uniform3fv(U.fogBottom, theme.bottom);
      gl.bindVertexArray(meshVao);
      gl.drawArrays(gl.TRIANGLES, 0, vertCount);
      gl.bindVertexArray(null);
    }
    requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);

  // ---------------------------------------------------------------- UI
  const list = document.getElementById("list");
  const titleEl = document.getElementById("title");
  const descEl = document.getElementById("desc");
  const statsEl = document.getElementById("stats");
  const dlEl = document.getElementById("download");
  const dlLegacy = document.getElementById("download-legacy");
  const loader = document.getElementById("loader");
  const spinBtn = document.getElementById("spin");
  const bgBtn = document.getElementById("bg");

  let structures = [];

  function fmt(n) { return n.toLocaleString("ru-RU"); }

  function select(i) {
    const s = structures[i];
    if (!s) return;
    [...list.children].forEach((el, k) => el.classList.toggle("active", k === i));
    titleEl.textContent = s.name;
    descEl.textContent = s.description;

    const b = s.bounds;
    const size = [b[3] - b[0] + 1, b[4] - b[1] + 1, b[5] - b[2] + 1];
    let lights = 0, leaves = 0;
    for (const v of s.voxels) { if (v[4] === 4) lights++; if (v[4] === 2) leaves++; }
    statsEl.innerHTML = `
      <dt>Блоков</dt><dd>${fmt(s.voxels.length)}</dd>
      <dt>Размер</dt><dd>${size.join(" × ")}</dd>
      <dt>Палитра</dt><dd>${s.palette_size} видов</dd>
      <dt>Источники света</dt><dd>${fmt(lights)}</dd>
      <dt>Листва</dt><dd>${fmt(leaves)}</dd>
      <dt>Версия MC</dt><dd>${s.minecraft || "26.3"}</dd>`;
    dlEl.href = `structures/${s.file}`;
    dlEl.setAttribute("download", s.file);
    const legacyFile = s.file.replace(".litematic", "-mc1.20.4.litematic");
    dlLegacy.href = `structures/${legacyFile}`;
    dlLegacy.setAttribute("download", legacyFile);

    loader.classList.remove("hide");
    requestAnimationFrame(() => {
      const bb = uploadMesh(s);
      frameBounds(bb);
      setTimeout(() => loader.classList.add("hide"), 90);
    });
  }

  spinBtn.addEventListener("click", () => {
    autoSpin = !autoSpin;
    spinBtn.classList.toggle("on", autoSpin);
  });
  bgBtn.addEventListener("click", () => {
    bgIndex = (bgIndex + 1) % bgThemes.length;
    const t = bgThemes[bgIndex];
    Object.assign(theme, t);
  });

  fetch("structures.json")
    .then((r) => r.json())
    .then((data) => {
      structures = data;
      data.forEach((s, i) => {
        const btn = document.createElement("button");
        btn.className = "entry";
        btn.innerHTML = `<span class="dot"></span><span class="meta"><strong>${s.name}</strong>
          <span>${fmt(s.voxels.length)} блоков · ${s.palette_size} цветов</span></span>`;
        btn.onclick = () => select(i);
        list.appendChild(btn);
      });
      select(0);
    })
    .catch((err) => {
      loader.innerHTML = `<span>Не удалось загрузить structures.json: ${err.message}</span>`;
    });
})();
