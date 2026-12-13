"""Isometric voxel renderer with sub-block geometry (slabs, stairs, fences, panes).

Only PIL is required. Designed for pretty, readable "hero shots" of schematics.
"""
from __future__ import annotations

import math
import zlib
from typing import Iterable

from PIL import Image, ImageDraw, ImageFilter

from . import blocks as _b
from .voxel import Build

# face brightness (light comes from the left / bottom-left)
FACE_TOP = 1.06
FACE_LEFT = 0.84   # +z face
FACE_RIGHT = 0.64  # +x face

FLAT_BLOCKS = {
    "short_grass", "fern", "large_fern", "pink_petals", "dandelion", "poppy", "oxeye_daisy",
    "azure_bluet", "torchflower", "lily_of_the_valley", "wither_rose", "red_mushroom",
    "brown_mushroom", "crimson_roots", "warped_roots", "lily_pad", "moss_carpet", "red_carpet",
    "brown_carpet", "white_carpet", "wheat", "beetroots", "carrots", "potatoes", "dead_bush",
    "sweet_berry_bush",
}

# blocks drawn as thin posts / plates, mapped to an approximate sub-box
POST_BLOCKS = {"fence", "fence_gate", "wall", "pane", "bars", "chain", "end_rod"}


def _shade(rgb, k):
    return tuple(max(0, min(255, int(c * k))) for c in rgb)


def _hash01(*args) -> float:
    return (zlib.crc32(repr(args).encode()) & 0xFFFF) / 65535.0


def _project(x, y, z, s):
    return ((x - z) * s, (x + z) * s * 0.5 - y * s)


def _bid(state) -> str:
    return _b.base_id(state)


def _is_opaque(state) -> bool:
    if not state:
        return False
    b = _bid(state)
    if b in _b.TRANSLUCENT_BLOCKS or b in FLAT_BLOCKS:
        return False
    if b.endswith("_slab") or b.endswith("_stairs"):
        return False
    return True


def _is_full_cube(state) -> bool:
    if state is None:
        return False
    b = _bid(state)
    if b.endswith("_rail") or b in ("rail", "powered_rail", "detector_rail", "activator_rail"):
        return False
    if b in ("rail", "minecart", "light_gray_concrete"):
        return False
    if b in FLAT_BLOCKS or b in _b.TRANSLUCENT_BLOCKS or b == "glass_pane":
        return False
    if b.endswith("_slab") or b.endswith("_stairs") or b.endswith("_fence") or b.endswith("_wall"):
        return False
    if b.endswith("_pane") or b in ("iron_bars", "chain"):
        return False
    if b.endswith("_door") or b.endswith("_trapdoor") or b in ("torch", "lantern", "soul_lantern"):
        return False
    if b in ("redstone_wire", "repeater", "comparator", "lever", "stone_button"):
        return False
    return True


# --------------------------------------------------------------------------- sub-geometry
def _subboxes(state) -> list[tuple[float, float, float, float, float, float]]:
    """Return a list of unit-cube sub-boxes (x0,y0,z0,x1,y1,z1) to draw for this state."""
    b = _bid(state)
    props = dict(state.properties())

    if b.endswith("_rail") or b in ("rail", "powered_rail", "detector_rail", "activator_rail"):
        shape = props.get("shape", "north_south")
        along_x = shape.startswith("east_west")
        # sleepers (thin) + two metal rails
        if along_x:
            return [
                (0.0, 0.03, 0.10, 1.0, 0.13, 0.30),   # sleeper 1
                (0.0, 0.03, 0.70, 1.0, 0.13, 0.90),   # sleeper 2
                (0.0, 0.13, 0.13, 1.0, 0.18, 0.27),   # rail A
                (0.0, 0.13, 0.73, 1.0, 0.18, 0.87),   # rail B
            ]
        if shape.startswith("ascending"):
            # ramp: put the whole rail assembly a touch higher toward the rise
            y0, y1 = (0.18, 0.62) if shape.endswith("_east") or shape.endswith("_north") else (0.0, 0.44)
            return [
                (0.10, y0 + 0.03, 0.0, 0.30, y0 + 0.13, 1.0),
                (0.70, y0 + 0.03, 0.0, 0.90, y0 + 0.13, 1.0),
                (0.13, y0 + 0.13, 0.0, 0.27, y0 + 0.18, 1.0),
                (0.73, y0 + 0.13, 0.0, 0.87, y0 + 0.18, 1.0),
            ]
        return [
            (0.10, 0.03, 0.0, 0.30, 0.13, 1.0),
            (0.70, 0.03, 0.0, 0.90, 0.13, 1.0),
            (0.13, 0.13, 0.0, 0.27, 0.18, 1.0),
            (0.73, 0.13, 0.0, 0.87, 0.18, 1.0),
        ]

    if b.endswith("_slab"):
        t = props.get("type", "bottom")
        if t == "top":
            return [(0, 0.5, 0, 1, 1, 1)]
        if t == "double":
            return [(0, 0, 0, 1, 1, 1)]
        return [(0, 0, 0, 1, 0.5, 1)]

    if b.endswith("_stairs"):
        facing = props.get("facing", "north")
        half = props.get("half", "bottom")
        if half == "top":
            # inverted stairs: slab on top + step hanging down on the facing side
            base = [(0, 0.5, 0, 1, 1, 1)]
            step = _step_box(facing, y0=0.0, y1=0.5)
            return [base[0], step]
        base = (0, 0, 0, 1, 0.5, 1)
        step = _step_box(facing, y0=0.5, y1=1.0)
        return [base, step]

    if b.endswith("_fence") or b.endswith("_wall") or b.endswith("_pane") or b in ("iron_bars", "chain"):
        if b.endswith("_pane") or b in ("iron_bars",):
            thin_x = props.get("north") == "true" or props.get("south") == "true"
            thin_z = props.get("east") == "true" or props.get("west") == "true"
            if thin_x and not thin_z:
                return [(0.45, 0, 0, 0.55, 1, 1)]
            if thin_z and not thin_x:
                return [(0, 0, 0.45, 1, 1, 0.55)]
            return [(0.45, 0, 0, 0.55, 1, 1)]
        if b == "chain":
            return [(0.45, 0, 0.45, 0.55, 1, 0.55)]
        if b.endswith("_wall"):
            return [(0.25, 0, 0.25, 0.75, 0.85, 0.75), (0.2, 0.85, 0.2, 0.8, 1.0, 0.8)]
        return [(0.375, 0, 0.375, 0.625, 1, 0.625), (0.5, 0.6, 0.5, 1.0, 0.85, 0.6)]

    if b.endswith("_door"):
        facing = props.get("facing", "north")
        half = props.get("half", "lower")
        y0, y1 = (0.0, 0.56) if half == "lower" else (0.56, 1.0)
        if facing in ("north", "south"):
            zz = 0.0 if facing == "north" else 0.9
            return [(0.0, y0, zz, 1.0, y1, zz + 0.1)]
        xx = 0.0 if facing == "west" else 0.9
        return [(xx, y0, 0.0, xx + 0.1, y1, 1.0)]

    if b.endswith("_trapdoor"):
        facing = props.get("facing", "north")
        half = props.get("half", "bottom")
        y0, y1 = (0.0, 0.5) if half == "bottom" else (0.5, 1.0)
        if facing in ("north", "south"):
            zz = 0.0 if facing == "north" else 0.88
            return [(0.0, y0, zz, 1.0, y1, zz + 0.12)]
        xx = 0.0 if facing == "west" else 0.88
        return [(xx, y0, 0.0, xx + 0.12, y1, 1.0)]


    if b == "redstone_wire":
        return [(0.02, 0.0, 0.02, 0.98, 0.06, 0.98)]
    if b in ("repeater", "comparator"):
        return [(0.0, 0.0, 0.0, 1.0, 0.14, 1.0)]
    if b == "redstone_lamp":
        return [(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)]
    if b == "piston":
        return [(0.0, 0.0, 0.0, 1.0, 1.0, 1.0), (0.1, 0.15, 1.0, 0.9, 0.85, 1.15)]
    if b == "sticky_piston":
        return [(0.0, 0.0, 0.0, 1.0, 1.0, 1.0), (0.1, 0.15, 1.0, 0.9, 0.85, 1.15)]
    if b == "lever":
        return [(0.35, 0.0, 0.35, 0.65, 0.2, 0.65), (0.42, 0.2, 0.42, 0.58, 0.85, 0.58)]
    if b == "note_block":
        return [(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)]
    if b in ("stone_button",):
        return [(0.35, 0.3, 0.0, 0.65, 0.7, 0.12)]

    if b in ("lantern", "soul_lantern"):
        hanging = props.get("hanging") == "true"
        if hanging:
            return [(0.3, 0.55, 0.3, 0.7, 1.0, 0.7), (0.45, 0.95, 0.45, 0.55, 1.0, 0.55)]
        return [(0.3, 0.0, 0.3, 0.7, 0.45, 0.7)]

    if b == "torch":
        return [(0.4, 0.0, 0.4, 0.6, 0.65, 0.6)]

    if b in ("campfire", "soul_campfire"):
        return [(0.05, 0.0, 0.05, 0.95, 0.35, 0.95)]

    if b == "water":
        return [(0, 0, 0, 1, 0.88, 1)]

    if b in ("flower_pot", "potted_fern", "potted_poppy", "potted_red_mushroom", "potted_flowering_azalea_bush"):
        return [(0.3, 0.0, 0.3, 0.7, 0.45, 0.7)]

    return [(0, 0, 0, 1, 1, 1)]


def _step_box(facing: str, y0: float, y1: float):
    """The raised half of a stair.

    In Minecraft ``facing`` points at the stair's *full-block* side, i.e. the tall
    side, so the extra half-step sits at that edge of the cell.
    """
    facing = facing.lower()
    if facing == "east":
        return (0.5, y0, 0.0, 1.0, y1, 1.0)
    if facing == "west":
        return (0.0, y0, 0.0, 0.5, y1, 1.0)
    if facing == "north":
        return (0.0, y0, 0.0, 1.0, y1, 0.5)
    # south
    return (0.0, y0, 0.5, 1.0, y1, 1.0)


# --------------------------------------------------------------------------- main entry
def render_iso(build: Build, out_path: str, scale: float = 14.0, ss: int = 2,
               background: str = "moonlit", skyline: bool = True, transparent: bool = False) -> tuple[int, int]:
    s = scale * ss
    cells = build.cells
    if not cells:
        raise ValueError("empty build")

    xs = [p[0] for p in cells]
    ys = [p[1] for p in cells]
    zs = [p[2] for p in cells]
    minx, maxx, miny, maxy, minz, maxz = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

    corners = [_project(x, y, z, s) for x in (minx, maxx + 1) for y in (miny, maxy + 1) for z in (minz, maxz + 1)]
    sx0, sx1 = min(c[0] for c in corners), max(c[0] for c in corners)
    sy0, sy1 = min(c[1] for c in corners), max(c[1] for c in corners)

    margin = int(max(3.0 * s, 0.10 * (sx1 - sx0)))
    w = int(math.ceil(sx1 - sx0)) + margin * 2
    h = int(math.ceil(sy1 - sy0)) + margin * 2 + int(1.6 * s)
    cap = 6000
    if max(w, h) > cap:
        k = cap / max(w, h)
        s *= k
        w, h, margin = int(w * k), int(h * k), int(margin * k)
        sx0 *= k
        sy0 *= k

    ox = -sx0 + margin
    oy = -sy0 + margin

    def proj(x, y, z):
        px, py = _project(x, y, z, s)
        return px + ox, py + oy

    img = _background(w, h, background, s, skyline=skyline)
    draw = ImageDraw.Draw(img, "RGBA")

    order = sorted(cells.items(), key=lambda kv: (kv[0][0] + kv[0][1] + kv[0][2], kv[0][1], kv[0][0]))

    warm_field = _warm_light(cells)

    # ------------------------------------------------------------------ glow under
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for (x, y, z), state in cells.items():
        spec = _b.LIGHT_BLOCKS.get(_bid(state))
        if not spec:
            continue
        tone, strength = spec
        rgb = _b.hex_to_rgb(tone)
        px, py = proj(x + 0.5, y + 0.55, z + 0.5)
        r = s * 3.2 * strength
        gd.ellipse([px - r, py - r, px + r, py + r], fill=(*rgb, 34))
        r2 = s * 1.5 * strength
        gd.ellipse([px - r2, py - r2, px + r2, py + r2], fill=(*rgb, 64))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=s * 0.8))
    img.alpha_composite(glow)

    # ------------------------------------------------------------------ drop shadow
    if not transparent:
        shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        cx = ((minx + maxx + 1) / 2 - (minz + maxz + 1) / 2) * s + ox
        cy = (minx + maxx + 1 + minz + maxz + 1) / 2 * s * 0.5 - miny * s + oy
        rx = (maxx - minx + maxz - minz + 2) / 2 * s * 0.80
        ry = rx * 0.38
        sd.ellipse([cx - rx, cy - ry + s * 0.7, cx + rx, cy + ry + s * 0.7], fill=(2, 4, 9, 125))
        shadow = shadow.filter(ImageFilter.GaussianBlur(radius=s * 1.5))
        img.alpha_composite(shadow)

    # ------------------------------------------------------------------ blocks
    def opaque_at(p):
        return _is_opaque(cells.get(p))

    for (x, y, z), state in order:
        bid = _bid(state)

        if bid in FLAT_BLOCKS:
            _draw_flat(draw, proj, x, y, z, s, _b.color_of(state))
            continue

        # cull completely hidden cubes
        if _is_full_cube(state):
            if all(opaque_at((x + dx, y + dy, z + dz)) for dx, dy, dz in
                   ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                continue

        if bid == "glass_pane":
            _draw_window(draw, cells, proj, x, y, z, s)
            continue

        rgba = _b.color_of(state)
        jitter = 1.0
        if bid in _b.LEAVES or bid in ("moss_block", "grass_block", "dark_oak_planks", "spruce_planks",
                                       "deepslate_bricks", "deepslate_tiles", "cobbled_deepslate", "farmland"):
            jitter = 0.93 + _hash01(x, y, z, bid) * 0.13

        leaf_offset = (0.0, 0.0)
        if bid in _b.LEAVES:
            leaf_offset = ((_hash01(x, z, "lx") - 0.5) * 0.14, (_hash01(x, z, "ly") - 0.5) * 0.14)

        warm = warm_field.get((x, y, z), 1.0)
        for (fx0, fy0, fz0, fx1, fy1, fz1) in _subboxes(state):
            _draw_box(draw, cells, proj, x, y, z, s, (fx0, fy0, fz0, fx1, fy1, fz1), rgba, jitter,
                      leaf_offset, translucent=bid in _b.TRANSLUCENT_BLOCKS, warm=warm)

    # ------------------------------------------------------------------ glow over (bloom)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=s * 1.3)))

    if not transparent:
        img.alpha_composite(_vignette(w, h))

    if background != "paper" and not transparent:
        img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=2))

    img = img.resize((max(1, w // ss), max(1, h // ss)), Image.LANCZOS)
    img.save(out_path)
    return img.size


def _warm_light(cells, radius: float = 6.0) -> dict[tuple[int, int, int], float]:
    """Cheap local lighting: lanterns / windows warm up the blocks around them."""
    sources: list[tuple[int, int, int, float]] = []
    for pos, state in cells.items():
        bid = _bid(state)
        spec = _b.LIGHT_BLOCKS.get(bid)
        if bid == "glass_pane":
            sources.append((*pos, 0.55))
            continue
        if spec:
            sources.append((*pos, 0.9 * spec[1] if bid != "shroomlight" else 0.55))
    if not sources:
        return {}
    field: dict[tuple[int, int, int], float] = {}
    r2 = radius * radius
    for (sx, sy, sz, power) in sources:
        r = int(radius)
        for x in range(sx - r, sx + r + 1):
            for y in range(sy - r, sy + r + 1):
                for z in range(sz - r, sz + r + 1):
                    d2 = (x - sx) ** 2 + (y - sy) ** 2 + (z - sz) ** 2
                    if d2 > r2:
                        continue
                    k = power * (1.0 - math.sqrt(d2) / radius) ** 1.6
                    if k <= 0.01:
                        continue
                    key = (x, y, z)
                    field[key] = field.get(key, 0.0) + k
    return {k: 1.0 + min(0.55, v) for k, v in field.items()}


def _draw_box(draw, cells, proj, x, y, z, s, box, rgba, jitter=1.0, offset=(0.0, 0.0),
              translucent=False, warm=1.0):
    r, g, b, a = rgba
    # warm lantern light bleeds a little orange onto nearby surfaces
    if warm > 1.0:
        k = warm - 1.0
        r = min(255, int(r * (1.0 + k * 1.15)))
        g = min(255, int(g * (1.0 + k * 0.55)))
        b = min(255, int(b * (1.0 - k * 0.25)))
    r = min(255, int(r * jitter))
    g = min(255, int(g * jitter))
    b = min(255, int(b * jitter))

    fx0, fy0, fz0, fx1, fy1, fz1 = box
    ox, oy = offset

    def P(fx, fy, fz):
        px, py = proj(x + fx, y + fy, z + fz)
        return px + ox * s, py + oy * s

    # ambient occlusion: darken if covered above
    above = cells.get((x, y + 1, z))
    ao = 0.82 if _is_full_cube(above) else 1.0

    p = {c: P(*c) for c in (
        (fx0, fy0, fz0), (fx1, fy0, fz0), (fx0, fy0, fz1), (fx1, fy0, fz1),
        (fx0, fy1, fz0), (fx1, fy1, fz0), (fx0, fy1, fz1), (fx1, fy1, fz1),
    )}

    # +z face (left)
    if fz1 >= 0.999 and not _is_opaque(cells.get((x, y, z + 1))):
        poly = [p[(fx0, fy0, fz1)], p[(fx1, fy0, fz1)], p[(fx1, fy1, fz1)], p[(fx0, fy1, fz1)]]
        draw.polygon(poly, fill=(*_shade((r, g, b), FACE_LEFT * ao), a))
    elif fz1 < 0.999:
        poly = [p[(fx0, fy0, fz1)], p[(fx1, fy0, fz1)], p[(fx1, fy1, fz1)], p[(fx0, fy1, fz1)]]
        draw.polygon(poly, fill=(*_shade((r, g, b), FACE_LEFT * ao), a))

    # +x face (right)
    if fx1 >= 0.999 and not _is_opaque(cells.get((x + 1, y, z))):
        poly = [p[(fx1, fy0, fz0)], p[(fx1, fy0, fz1)], p[(fx1, fy1, fz1)], p[(fx1, fy1, fz0)]]
        draw.polygon(poly, fill=(*_shade((r, g, b), FACE_RIGHT * ao), a))
    elif fx1 < 0.999:
        poly = [p[(fx1, fy0, fz0)], p[(fx1, fy0, fz1)], p[(fx1, fy1, fz1)], p[(fx1, fy1, fz0)]]
        draw.polygon(poly, fill=(*_shade((r, g, b), FACE_RIGHT * ao), a))

    # top
    if not _is_opaque(cells.get((x, y + 1, z))):
        poly = [p[(fx0, fy1, fz0)], p[(fx1, fy1, fz0)], p[(fx1, fy1, fz1)], p[(fx0, fy1, fz1)]]
        draw.polygon(poly, fill=(*_shade((r, g, b), FACE_TOP), a))
        if not translucent and a > 225 and (fx1 - fx0) > 0.9 and (fz1 - fz0) > 0.9:
            edge = _shade((r, g, b), 1.16)
            wdt = max(1, int(s * 0.045))
            draw.line([p[(fx0, fy1, fz0)], p[(fx1, fy1, fz0)], p[(fx1, fy1, fz1)]], fill=(*edge, 52), width=wdt)


def _pane_axis(cells, x, y, z) -> str:
    """Which axis a glass pane inside a wall is thin along."""
    def solid(px, py, pz):
        st = cells.get((px, py, pz))
        return _is_full_cube(st) or (st is not None and _bid(st).endswith(("_slab", "_stairs", "_planks")))

    x_open = not solid(x - 1, y, z) and not solid(x + 1, y, z)
    z_open = not solid(x, y, z - 1) and not solid(x, y, z + 1)
    if x_open and not z_open:
        return "x"
    if z_open and not x_open:
        return "z"
    # corner case: fall back to whichever axis has an air neighbour
    air_x = cells.get((x + 1, y, z)) is None or cells.get((x - 1, y, z)) is None
    return "x" if air_x else "z"


def _draw_window(draw, cells, proj, x, y, z, s):
    """A warm glowing pane set flush in a wall, with a dark wooden frame."""
    axis = _pane_axis(cells, x, y, z)
    inset = 0.12
    d = 0.5  # pane plane offset inside the cell

    def P(fx, fy, fz):
        return proj(x + fx, y + fy, z + fz)

    if axis == "z":
        fz = d
        quad = [P(inset, inset, fz), P(1 - inset, inset, fz), P(1 - inset, 1 - inset, fz), P(inset, 1 - inset, fz)]
        frame = [P(0.0, 0.0, fz), P(1.0, 0.0, fz), P(1.0, 1.0, fz), P(0.0, 1.0, fz)]
    else:
        fx = d
        quad = [P(fx, inset, inset), P(fx, inset, 1 - inset), P(fx, 1 - inset, 1 - inset), P(fx, 1 - inset, inset)]
        frame = [P(fx, 0.0, 0.0), P(fx, 0.0, 1.0), P(fx, 1.0, 1.0), P(fx, 1.0, 0.0)]

    # dark wooden frame
    draw.polygon(frame, fill=(74, 50, 30, 255))
    # warm glass, two tones for a subtle gradient
    draw.polygon(quad, fill=(255, 205, 122, 246))
    glow_quad = [quad[0], quad[1],
                 [quad[1][0] + (quad[2][0] - quad[1][0]) * 0.55, quad[1][1] + (quad[2][1] - quad[1][1]) * 0.55],
                 [quad[0][0] + (quad[3][0] - quad[0][0]) * 0.55, quad[0][1] + (quad[3][1] - quad[0][1]) * 0.55]]
    draw.polygon(glow_quad, fill=(255, 238, 190, 246))

    # cross mullions
    w = max(1, int(s * 0.055))
    a, b_, c_, d_ = quad
    mid_top = ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2)
    mid_bot = ((c_[0] + d_[0]) / 2, (c_[1] + d_[1]) / 2)
    mid_l = ((a[0] + d_[0]) / 2, (a[1] + d_[1]) / 2)
    mid_r = ((b_[0] + c_[0]) / 2, (b_[1] + c_[1]) / 2)
    draw.line([mid_top, mid_bot], fill=(74, 50, 30, 255), width=w)
    draw.line([mid_l, mid_r], fill=(74, 50, 30, 255), width=w)


def _draw_flat(draw, proj, x, y, z, s, rgba):
    r, g, b, a = rgba
    cx, cy = proj(x + 0.5, y + 1, z + 0.5)
    k = 0.55
    lift = s * 0.12
    pts = [(cx, cy - s * 0.5 * k - lift), (cx + s * k, cy - lift), (cx, cy + s * 0.5 * k - lift), (cx - s * k, cy - lift)]
    draw.polygon(pts, fill=(*_shade((r, g, b), 0.98), min(a, 235)))
    stem = _shade((r, g, b), 1.25)
    draw.line([(cx, cy - lift), (cx, cy + s * 0.22)], fill=(*stem, min(a, 190)), width=max(1, int(s * 0.06)))


# --------------------------------------------------------------------------- background
def _background(w: int, h: int, style: str, s: float, skyline: bool = True) -> Image.Image:
    if style == "paper":
        stops = [(0.0, (247, 243, 235)), (0.65, (238, 230, 216)), (1.0, (221, 210, 193))]
    elif style == "moonlit":
        stops = [(0.0, (7, 10, 22)), (0.34, (13, 20, 41)), (0.58, (24, 38, 66)),
                 (0.76, (47, 62, 88)), (0.90, (86, 88, 104)), (1.0, (128, 112, 106))]
    elif style == "dusk":
        stops = [(0.0, (18, 15, 30)), (0.45, (56, 42, 66)), (0.72, (128, 82, 82)),
                 (0.88, (196, 126, 92)), (1.0, (226, 166, 116))]
    else:  # night
        stops = [(0.0, (5, 7, 14)), (1.0, (24, 28, 48))]

    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    band = max(1, h // 420)
    for yy in range(0, h, band):
        t = yy / max(1, h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                k = (t - t0) / max(1e-6, t1 - t0)
                col = tuple(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3))
                break
        else:
            col = stops[-1][1]
        draw.rectangle([0, yy, w, yy + band], fill=(*col, 255))

    if style not in ("paper",):
        # stars
        stars = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stars)
        n = max(70, w * h // 22000)
        for i in range(n):
            sx = _hash01(i, "sx") * w
            sy = (0.68 * _hash01(i, "sy") ** 1.35) * h
            rr = (0.35 + _hash01(i, "sr") ** 2 * 1.9) * (s / 16)
            alpha = int(20 + _hash01(i, "sa") * 85 * (1 - sy / (h * 0.7)))
            if alpha <= 6:
                continue
            sd.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=(226, 234, 255, max(8, alpha)))
        img.alpha_composite(stars)

        # moon with halo
        halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        mx, my = w * 0.80, h * 0.17
        rr = max(s * 1.7, min(w, h) * 0.032)
        for k, al in ((7.0, 10), (4.2, 16), (2.4, 34), (1.5, 78)):
            hd.ellipse([mx - rr * k, my - rr * k, mx + rr * k, my + rr * k], fill=(188, 214, 255, al))
        hd.ellipse([mx - rr, my - rr, mx + rr, my + rr], fill=(240, 246, 255, 235))
        halo = halo.filter(ImageFilter.GaussianBlur(radius=rr * 0.30))
        img.alpha_composite(halo)

        if skyline:
            _draw_hills(img, w, h, style)

    return img


def _draw_hills(img: Image.Image, w: int, h: int, style: str):
    layers = [
        (0.735, 0.052, (30, 38, 58, 190), 3.0, 1.9),
        (0.800, 0.040, (22, 28, 45, 225), 2.0, 3.7),
        (0.870, 0.030, (13, 17, 29, 245), 1.0, 5.9),
    ]
    for base, amp, col, blur, freq in layers:
        hills = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hills)
        pts = [(0, h)]
        step = max(3, w // 220)
        for i in range(0, w + step, step):
            t = i / w
            yy = (base - amp * (0.55 + 0.45 * math.sin(t * freq * 3.1 + 1.1)
                                + 0.30 * math.sin(t * freq * 7.7 + 2.4)
                                + 0.18 * math.sin(t * freq * 15.3 + 0.7))) * h
            pts.append((i, yy))
        pts.append((w, h))
        hd.polygon(pts, fill=col)
        hills = hills.filter(ImageFilter.GaussianBlur(radius=max(0.5, blur)))
        img.alpha_composite(hills)


def _vignette(w: int, h: int) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([-w * 0.24, -h * 0.24, w * 1.24, h * 1.24], fill=232)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=min(w, h) * 0.14))
    vig = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    vig.putalpha(mask.point(lambda v: 255 - v))
    return vig


def montage(paths: Iterable[str], out_path: str, cols: int = 2, pad: int = 24, bg: str = "#0b0e18") -> None:
    imgs = [Image.open(p).convert("RGBA") for p in paths]
    if not imgs:
        return
    rows = math.ceil(len(imgs) / cols)
    cw = max(i.width for i in imgs)
    ch = max(i.height for i in imgs)
    W = cols * cw + (cols + 1) * pad
    H = rows * ch + (rows + 1) * pad
    canvas = Image.new("RGBA", (W, H), bg)
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        canvas.alpha_composite(im, (pad + c * (cw + pad), pad + r * (ch + pad)))
    canvas.save(out_path)
