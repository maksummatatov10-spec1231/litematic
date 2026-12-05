/* LiteMatic Gallery — WebGL2 voxel engine with orbit camera and a Minecraft-style
   first-person mode (gravity, collision, jumping, flying). No dependencies. */
"use strict";

// --------------------------------------------------------------------------- utils
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

function hash3(x, y, z) {
  let h = (x * 374761393 + y * 668265263 + z * 1442695041) | 0;
  h = (h ^ (h >>> 13)) * 1274126177;
  return ((h ^ (h >>> 16)) & 0xffff) / 65535;
}

// --------------------------------------------------------------------------- GL
export function createEngine(canvas) {
  const gl = canvas.getContext("webgl2", {
    antialias: true, alpha: false, powerPreference: "high-performance",
  });
  if (!gl) throw new Error("WebGL2 недоступен в этом браузере");

  const VS = `#version 300 es
  layout(location=0) in vec3 aPos;
  layout(location=1) in vec3 aNormal;
  layout(location=2) in vec3 aColor;
  layout(location=3) in float aEmit;
  uniform mat4 uViewProj;
  out vec3 vNormal; out vec3 vColor; out float vEmit; out vec3 vWorld;
  void main() {
    vNormal = aNormal; vColor = aColor; vEmit = aEmit; vWorld = aPos;
    gl_Position = uViewProj * vec4(aPos, 1.0);
  }`;

  const FS = `#version 300 es
  precision highp float;
  in vec3 vNormal; in vec3 vColor; in float vEmit; in vec3 vWorld;
  uniform vec3 uLightDir; uniform vec3 uCam;
  uniform vec3 uSkyTop; uniform vec3 uSkyBottom;
  uniform float uUnderwater;
  uniform float uCutY;
  out vec4 frag;
  void main() {
    if (uCutY > -0.5 && vWorld.y > uCutY) discard;
    vec3 n = normalize(vNormal);
    float key = max(dot(n, normalize(uLightDir)), 0.0);
    float fill = max(dot(n, normalize(vec3(-0.5, 0.35, -0.8))), 0.0) * 0.30;
    float amb = 0.46 + 0.20 * n.y;
    vec3 col = vColor * (amb + key * 0.62 + fill);
    col = mix(col, vColor * 1.35 + vec3(0.25, 0.16, 0.05), clamp(vEmit, 0.0, 1.0));
    float rim = pow(1.0 - abs(dot(n, normalize(uCam - vWorld))), 3.0);
    col += rim * 0.09 * vec3(0.6, 0.78, 1.0);
    float d = length(uCam - vWorld);
    float fog = smoothstep(90.0, 320.0, d);
    vec3 fogCol = mix(uSkyBottom, uSkyTop, clamp(vWorld.y * 0.01 + 0.35, 0.0, 1.0));
    col = mix(col, fogCol, fog * 0.92);
    if (uUnderwater > 0.5) col = mix(col, vec3(0.11, 0.28, 0.52), 0.55);
    frag = vec4(col, 1.0);
  }`;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      throw new Error("shader: " + gl.getShaderInfoLog(sh));
    }
    return sh;
  }
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    throw new Error("link: " + gl.getProgramInfoLog(prog));
  }
  gl.useProgram(prog);
  const U = {
    viewProj: gl.getUniformLocation(prog, "uViewProj"),
    lightDir: gl.getUniformLocation(prog, "uLightDir"),
    cam: gl.getUniformLocation(prog, "uCam"),
    skyTop: gl.getUniformLocation(prog, "uSkyTop"),
    skyBottom: gl.getUniformLocation(prog, "uSkyBottom"),
    underwater: gl.getUniformLocation(prog, "uUnderwater"),
    cutY: gl.getUniformLocation(prog, "uCutY"),
  };

  // ---------------------------------------------------------------- maths
  const M = {
    perspective(fovy, aspect, near, far) {
      const f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far);
      return new Float32Array([
        f / aspect, 0, 0, 0, 0, f, 0, 0,
        0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0,
      ]);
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

  // ---------------------------------------------------------------- geometry
  const FACES = [
    { n: [0, 1, 0], v: [[0, 1, 0], [0, 1, 1], [1, 1, 1], [1, 1, 0]], shade: 1.00 },
    { n: [0, -1, 0], v: [[0, 0, 1], [0, 0, 0], [1, 0, 0], [1, 0, 1]], shade: 0.52 },
    { n: [0, 0, 1], v: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], shade: 0.88 },
    { n: [0, 0, -1], v: [[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0]], shade: 0.64 },
    { n: [1, 0, 0], v: [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]], shade: 0.76 },
    { n: [-1, 0, 0], v: [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]], shade: 0.60 },
  ];

  class MeshBuilder {
    constructor() { this.data = []; this.count = 0; }
    box(x0, y0, z0, x1, y1, z1, c, emit, jit) {
      const r = c[0] / 255 * jit, g = c[1] / 255 * jit, b = c[2] / 255 * jit;
      for (const f of FACES) {
        const sh = f.shade;
        for (const i of [0, 1, 2, 0, 2, 3]) {
          const v = f.v[i];
          this.data.push(
            x0 + v[0] * (x1 - x0), y0 + v[1] * (y1 - y0), z0 + v[2] * (z1 - z0),
            f.n[0], f.n[1], f.n[2],
            r * sh, g * sh, b * sh, emit);
          this.count++;
        }
      }
    }
    quad(px, py, pz, nx, ny, nz, quadV, r, g, b, emit) {
      for (const i of [0, 1, 2, 0, 2, 3]) {
        const v = quadV[i];
        this.data.push(px + v[0], py + v[1], pz + v[2], nx, ny, nz, r, g, b, emit);
        this.count++;
      }
    }
    verts() { return new Float32Array(this.data); }
  }

  // ---------------------------------------------------------------- world
  class World {
    constructor(payload) {
      this.name = payload.name;
      this.description = payload.description || "";
      this.W = payload.size[0];
      this.H = payload.size[1];
      this.D = payload.size[2];
      this.colors = payload.colors;
      this.kinds = payload.kinds;
      this.shapes = payload.shapes;
      this.count = payload.count;
      this.paletteSize = payload.palette_size;
      this.blockTypes = payload.block_types || [];

      const n = this.W * this.H * this.D;
      this.grid = new Int16Array(n).fill(-1);
      const runs = payload.runs;
      for (let i = 0; i < runs.length; i += 5) {
        const x = runs[i], y0 = runs[i + 1], z = runs[i + 2], len = runs[i + 3], idx = runs[i + 4];
        const base = x + this.W * (z * this.H);
        for (let k = 0; k < len; k++) this.grid[base + (y0 + k) * this.W] = idx;
      }
      this._buildChunks();
    }

    idx(x, y, z) {
      if (x < 0 || y < 0 || z < 0 || x >= this.W || y >= this.H || z >= this.D) return -1;
      return this.grid[x + this.W * (z * this.H + y)];
    }

    kindAt(x, y, z) {
      const i = this.idx(x, y, z);
      return i < 0 ? -1 : this.kinds[i];
    }

    /** Solid for collision / standing on. */
    solidAt(x, y, z) {
      const i = this.idx(x, y, z);
      if (i < 0) return false;
      const k = this.kinds[i];
      const s = this.shapes[i][0];
      if (k === 3) return false;             // plants
      if (s === 7) return false;             // torch / lantern
      return true;
    }

    /** Blocking for face culling (fully opaque cubes). */
    _opaque(x, y, z) {
      const i = this.idx(x, y, z);
      if (i < 0) return false;
      const k = this.kinds[i];
      return k === 0 && this.shapes[i][0] === 0;
    }

    _buildChunks() {
      const CH = 32;
      const chunks = [];
      for (let cz = 0; cz < this.D; cz += CH) {
        for (let cx = 0; cx < this.W; cx += CH) {
          const mb = new MeshBuilder();
          const x1 = Math.min(cx + CH, this.W), z1 = Math.min(cz + CH, this.D);
          for (let z = cz; z < z1; z++) {
            for (let x = cx; x < x1; x++) {
              const base = x + this.W * (z * this.H);
              for (let y = 0; y < this.H; y++) {
                const pi = this.grid[base + y * this.W];
                if (pi < 0) continue;
                this._emitBlock(mb, x, y, z, pi);
              }
            }
          }
          if (mb.count) chunks.push({ verts: mb.verts(), count: mb.count, box: [cx, cz, x1, z1] });
        }
      }
      this.chunks = chunks;
      this.totalVerts = chunks.reduce((a, c) => a + c.count, 0);
    }

    _emitBlock(mb, x, y, z, pi) {
      const col = this.colors[pi];
      const kind = this.kinds[pi];
      const [shape, meta] = this.shapes[pi];
      const emit = kind === 4 ? 1 : (kind === 5 ? 0.5 : 0);
      const jit = (kind === 2 || kind === 1) ? 0.9 + hash3(x, y, z) * 0.2 : 1;
      const c = [col[0], col[1], col[2]];

      if (kind === 3) { mb.box(x + .25, y + .05, z + .25, x + .75, y + .13, z + .75, c, emit * .4, jit); return; }
      if (kind === 2) { mb.box(x - .04, y - .04, z - .04, x + 1.04, y + 1.04, z + 1.04, c, 0, jit); return; }
      if (shape === 1) { mb.box(x, y, z, x + 1, y + .5, z + 1, c, emit, jit); return; }
      if (shape === 2) { mb.box(x, y + .5, z, x + 1, y + 1, z + 1, c, emit, jit); return; }
      if (shape === 3) {
        const top = (meta & 4) !== 0;
        const face = meta & 3;
        const yb = top ? y + .5 : y, yt = top ? y + 1 : y + .5;
        mb.box(x, yb, z, x + 1, yt, z + 1, c, emit, jit);
        const y0 = top ? y : y + .5, y1 = top ? y + .5 : y + 1;
        if (face === 0) mb.box(x, y0, z, x + 1, y1, z + .5, c, emit * .5, jit);
        else if (face === 1) mb.box(x, y0, z + .5, x + 1, y1, z + 1, c, emit * .5, jit);
        else if (face === 2) mb.box(x + .5, y0, z, x + 1, y1, z + 1, c, emit * .5, jit);
        else mb.box(x, y0, z, x + .5, y1, z + 1, c, emit * .5, jit);
        return;
      }
      if (shape === 4) {
        // fence / wall: post + rails toward neighbours
        mb.box(x + .375, y, z + .375, x + .625, y + 1, z + .625, c, emit, jit);
        const rail = (a, b, cc, d) => mb.box(a, y + .35, b, cc, y + .55, d, c, emit * .6, jit);
        if (this.idx(x + 1, y, z) >= 0) rail(x + .625, z + .44, x + 1, z + .56);
        if (this.idx(x - 1, y, z) >= 0) rail(x, z + .44, x + .375, z + .56);
        if (this.idx(x, y, z + 1) >= 0) rail(x + .44, z + .625, x + .56, z + 1);
        if (this.idx(x, y, z - 1) >= 0) rail(x + .44, z, x + .56, z + .375);
        return;
      }
      if (shape === 5) {
        if (meta === 1) mb.box(x + .43, y, z + .02, x + .57, y + 1, z + .98, c, emit, jit);
        else mb.box(x + .02, y, z + .43, x + .98, y + 1, z + .57, c, emit, jit);
        return;
      }
      if (shape === 6) { mb.box(x + .05, y, z + .05, x + .95, y + 1, z + .95, c, emit, jit); return; }
      if (shape === 7) { mb.box(x + .32, y, z + .32, x + .68, y + .55, z + .68, c, 1, jit); return; }

      // full cube with hidden-face removal
      const faces = [];
      if (!this._opaque(x, y + 1, z)) faces.push(FACES[0]);
      if (!this._opaque(x, y - 1, z)) faces.push(FACES[1]);
      if (!this._opaque(x, y, z + 1)) faces.push(FACES[2]);
      if (!this._opaque(x, y, z - 1)) faces.push(FACES[3]);
      if (!this._opaque(x + 1, y, z)) faces.push(FACES[4]);
      if (!this._opaque(x - 1, y, z)) faces.push(FACES[5]);
      for (const f of faces) {
        const sh = f.shade;
        const r = c[0] / 255 * jit * sh, g = c[1] / 255 * jit * sh, b = c[2] / 255 * jit * sh;
        mb.quad(x, y, z, f.n[0], f.n[1], f.n[2], f.v, r, g, b, emit);
      }
    }

    onGroundAt(x, y, z) { return this.solidAt(x, y, z); }

    /** Highest solid block at column (x,z), or 0 when empty. */
    topY(x, z) {
      if (x < 0 || z < 0 || x >= this.W || z >= this.D) return 0;
      for (let y = this.H - 1; y >= 0; y--) if (this.solidAt(x, y, z)) return y;
      return -1;
    }

    /** True when the AABB overlaps any solid voxel. */
    boxHits(minX, minY, minZ, maxX, maxY, maxZ) {
      const x0 = Math.floor(minX), x1 = Math.floor(maxX - 1e-6);
      const y0 = Math.floor(minY), y1 = Math.floor(maxY - 1e-6);
      const z0 = Math.floor(minZ), z1 = Math.floor(maxZ - 1e-6);
      for (let y = y0; y <= y1; y++) {
        for (let z = z0; z <= z1; z++) {
          for (let x = x0; x <= x1; x++) {
            if (this.solidAt(x, y, z)) return true;
          }
        }
      }
      return false;
    }
  }

  // ---------------------------------------------------------------- GPU upload
  function uploadWorld(world) {
    const chunks = [];
    for (const ch of world.chunks) {
      const vao = gl.createVertexArray();
      const buf = gl.createBuffer();
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, ch.verts, gl.STATIC_DRAW);
      const S = 40;
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, S, 0);
      gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, S, 12);
      gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, S, 24);
      gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, S, 36);
      gl.bindVertexArray(null);
      chunks.push({ vao, count: ch.count, box: ch.box });
    }
    return chunks;
  }

  // ---------------------------------------------------------------- camera
  const cam = {
    mode: "orbit",              // "orbit" | "walk"
    az: Math.PI * 0.25, el: 0.6, dist: 90,
    target: [0, 0, 0], center: [0, 0, 0],
    fov: 0.72,
  };

  const player = {
    pos: [0, 0, 0],             // feet centre
    vel: [0, 0, 0],
    yaw: -Math.PI * 0.25, pitch: -0.15,
    onGround: false, fly: false,
    height: 1.8, radius: 0.3, eye: 1.62,
  };

  const keys = new Set();
  let cutY = -1;              // > 0: hide everything above this Y (dollhouse view)
  const sky = { top: [0.055, 0.075, 0.145], bottom: [0.14, 0.17, 0.28] };

  function frameWorld(world) {
    const cx = world.W / 2, cy = world.H / 2, cz = world.D / 2;
    cam.target = [cx, cy, cz];
    cam.center = [cx, cy, cz];
    const size = Math.max(world.W, world.H, world.D) + 2;
    cam.dist = size * 1.75;
    cam.az = Math.PI * 0.25;
    cam.el = 0.62;
    // spawn: centre column, standing on the highest block
    const sx = Math.floor(world.W / 2), sz = Math.floor(world.D / 2);
    const ty = world.topY(sx, sz);
    player.pos = [sx + 0.5, ty + 1.001, sz + 0.5];
    player.vel = [0, 0, 0];
    player.yaw = -Math.PI * 0.25;
    player.pitch = -0.10;
    player.fly = false;
  }

  function setWalkMode(on) {
    cam.mode = on ? "walk" : "orbit";
  }

  // ---------------------------------------------------------------- physics
  function updatePlayer(dt, world) {
    if (cam.mode !== "walk" || !world) return;

    const speed = player.fly ? 22 : (keys.has("shiftleft") || keys.has("shiftright") ? 9.2 : 5.4);
    const forward = [
      Math.sin(player.yaw) * Math.cos(player.pitch),
      Math.sin(player.pitch),
      Math.cos(player.yaw) * Math.cos(player.pitch),
    ];
    const flat = [Math.sin(player.yaw), 0, Math.cos(player.yaw)];
    const right = [Math.cos(player.yaw), 0, -Math.sin(player.yaw)];

    let wish = [0, 0, 0];
    const add = (v, s) => { wish[0] += v[0] * s; wish[1] += v[1] * s; wish[2] += v[2] * s; };
    if (keys.has("keyw") || keys.has("arrowup")) add(player.fly ? forward : flat, 1);
    if (keys.has("keys") || keys.has("arrowdown")) add(player.fly ? forward : flat, -1);
    if (keys.has("keya") || keys.has("arrowleft")) add(right, -1);
    if (keys.has("keyd") || keys.has("arrowright")) add(right, 1);
    const wl = Math.hypot(wish[0], wish[1], wish[2]);
    if (wl > 0) { wish[0] /= wl; wish[1] /= wl; wish[2] /= wl; }

    if (player.fly) {
      player.vel[0] = wish[0] * speed;
      player.vel[1] = wish[1] * speed;
      player.vel[2] = wish[2] * speed;
      if (keys.has("space")) player.vel[1] = speed;
      if (keys.has("controlleft") || keys.has("shiftleft")) player.vel[1] -= speed * 0.4;
    } else {
      const accel = player.onGround ? 42 : 16;
      player.vel[0] += (wish[0] * speed - player.vel[0]) * Math.min(1, accel * dt);
      player.vel[2] += (wish[2] * speed - player.vel[2]) * Math.min(1, accel * dt);
      player.vel[1] -= 26 * dt;
      if (keys.has("space") && player.onGround) { player.vel[1] = 8.3; player.onGround = false; }
    }

    const R = player.radius, H = player.height;
    // ---- move on X
    let nx = player.pos[0] + player.vel[0] * dt;
    if (world.boxHits(nx - R, player.pos[1] + 0.02, player.pos[2] - R,
                      nx + R, player.pos[1] + H, player.pos[2] + R)) {
      nx = player.pos[0]; player.vel[0] = 0;
    }
    player.pos[0] = nx;
    // ---- move on Z
    let nz = player.pos[2] + player.vel[2] * dt;
    if (world.boxHits(player.pos[0] - R, player.pos[1] + 0.02, nz - R,
                      player.pos[0] + R, player.pos[1] + H, nz + R)) {
      nz = player.pos[2]; player.vel[2] = 0;
    }
    player.pos[2] = nz;
    // ---- move on Y
    let ny = player.pos[1] + player.vel[1] * dt;
    player.onGround = false;
    if (player.vel[1] <= 0) {
      const groundY = Math.floor(ny);
      if (world.boxHits(player.pos[0] - R, ny, player.pos[2] - R,
                        player.pos[0] + R, player.pos[1] + 0.02, player.pos[2] + R)) {
        ny = groundY + 1; player.vel[1] = 0; player.onGround = true;
      }
    } else if (world.boxHits(player.pos[0] - R, ny + H - 0.02, player.pos[2] - R,
                             player.pos[0] + R, ny + H + 0.4, player.pos[2] + R)) {
      ny = Math.floor(ny + H) - H - 0.01; player.vel[1] = 0;
    }
    player.pos[1] = ny;

    // keep the player inside the schematic volume (plus a little headroom)
    if (world) {
      const pad = 6;
      player.pos[0] = clamp(player.pos[0], -pad + 0.5, world.W + pad - 0.5);
      player.pos[2] = clamp(player.pos[2], -pad + 0.5, world.D + pad - 0.5);
      if (player.pos[1] > world.H + pad) { player.pos[1] = world.H + pad; player.vel[1] = 0; }
      if (player.pos[1] < -pad) player.pos[1] = -pad;
    }

    // safety: never fall out of the world
    if (player.pos[1] < -8) {
      const sx = Math.floor(world.W / 2), sz = Math.floor(world.D / 2);
      player.pos = [sx + 0.5, world.topY(sx, sz) + 1.01, sz + 0.5];
      player.vel = [0, 0, 0];
    }
  }

  function eyePosition() {
    if (cam.mode === "walk") {
      return [player.pos[0], player.pos[1] + player.eye, player.pos[2]];
    }
    const ce = Math.cos(cam.el), se = Math.sin(cam.el);
    return [
      cam.target[0] + Math.sin(cam.az) * ce * cam.dist,
      cam.target[1] + se * cam.dist,
      cam.target[2] + Math.cos(cam.az) * ce * cam.dist,
    ];
  }

  function viewMatrix() {
    const eye = eyePosition();
    if (cam.mode === "walk") {
      const dir = [
        Math.sin(player.yaw) * Math.cos(player.pitch),
        Math.sin(player.pitch),
        Math.cos(player.yaw) * Math.cos(player.pitch),
      ];
      return M.lookAt(eye, [eye[0] + dir[0], eye[1] + dir[1], eye[2] + dir[2]], [0, 1, 0]);
    }
    return M.lookAt(eye, cam.target, [0, 1, 0]);
  }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth || window.innerWidth;
    const h = canvas.clientHeight || window.innerHeight;
    if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
    }
    gl.viewport(0, 0, canvas.width, canvas.height);
  }

  let chunks = [];
  let world = null;

  function setWorld(w) {
    world = w;
    for (const c of chunks) { gl.deleteVertexArray(c.vao); }
    chunks = uploadWorld(w);
    frameWorld(w);
  }

  function matmul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
      o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] +
                     a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    }
    return o;
  }

  function draw() {
    resize();
    const aspect = canvas.width / canvas.height;
    const proj = M.perspective(cam.fov, aspect, 0.06, 900);
    const view = viewMatrix();
    const vp = matmul(proj, view);

    gl.clearColor(sky.top[0], sky.top[1], sky.top[2], 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);

    const eye = eyePosition();
    gl.useProgram(prog);
    gl.uniformMatrix4fv(U.viewProj, false, vp);
    gl.uniform3f(U.lightDir, -0.42, 0.82, 0.38);
    gl.uniform3fv(U.cam, eye);
    gl.uniform3fv(U.skyTop, sky.top);
    gl.uniform3fv(U.skyBottom, sky.bottom);
    gl.uniform1f(U.underwater, 0);
    gl.uniform1f(U.cutY, cutY);

    for (const c of chunks) {
      gl.bindVertexArray(c.vao);
      gl.drawArrays(gl.TRIANGLES, 0, c.count);
    }
    gl.bindVertexArray(null);
  }

  // ---------------------------------------------------------------- input wiring
  function bindInput(onResize) {
    window.addEventListener("resize", () => { resize(); onResize && onResize(); });
    window.addEventListener("keydown", (e) => {
      keys.add(e.code.toLowerCase());
      if (["space", "arrowup", "arrowdown", "arrowleft", "arrowright"].includes(e.code.toLowerCase())) e.preventDefault();
    });
    window.addEventListener("keyup", (e) => keys.delete(e.code.toLowerCase()));
    window.addEventListener("blur", () => keys.clear());
  }

  return {
    gl, M, World, MeshBuilder, cam, player, keys, sky,
    get cutY() { return cutY; },
    setCutY(v) { cutY = (v === null || v === undefined || v < 0) ? -1 : v; },
    setWorld, draw, bindInput, resize, frameWorld, setWalkMode, updatePlayer,
    get world() { return world; },
    get chunks() { return chunks; },
  };
}
