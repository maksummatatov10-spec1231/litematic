"""Orbital Launch Complex — a decorated rocket, gantry tower and launch pad.

Layout (top view, x → east, z → south):

      z=8   gantry tower (ferrous lattice, 30 blocks tall)
      z=20  launch table with flame trench
      z=28  --- back of the compound ---
      z=44  --- blast wall / gate (camera-facing) ---

The rocket stands between the tower and the pad's south edge so the default
isometric camera sees the nose cone, the tower and the pad apron at once.
"""
from __future__ import annotations

import math
import random

from . import blocks as _b
from .blocks import B
from .voxel import Build

SIZE = 62
PAD_Y = 0

# rocket sit
RX, RZ = 30, 24
BODY_R = 4.4        # body radius
ENGINE_Y = 2        # bottom of the nozzles
BODY_Y0 = 6         # first body ring
BODY_Y1 = 46        # top of the main stage
FAIRING_Y = 48
NOSE_Y = 60


def build_rocket(seed: int = 11) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 68, SIZE)
    b.name = "Orbital Launch Complex"
    b.description = (
        "A decorated (non-redstone) orbital launch site: a 44-block rocket with a copper engine "
        "section and a white fairing, a 30-block gantry tower with umbilical arms, a steel launch "
        "table with a flame trench, blast walls, fuel tanks, flood lights and a mission-control "
        "shack. Built for Minecraft 26.3 (data version 5023)."
    )

    _ground(b, rng)
    _launch_table(b, rng)
    _rocket(b)
    _gantry(b)
    _perimeter(b, rng)
    _props(b, rng)
    return b


# --------------------------------------------------------------------------- ground
def _ground(b: Build, rng: random.Random) -> None:
    for x in range(SIZE):
        for z in range(SIZE):
            d = math.hypot(x - SIZE / 2, z - SIZE / 2)
            h = 0 if d < 27 else int(round(min(4, (d - 27) * 0.30)))
            b.fill(x, h - 4, z, x, h - 1, z, B(rng.choice(["stone", "deepslate", "tuff"])))
            b.set(x, h, z, B(rng.choices(["grass_block", "coarse_dirt", "podzol"], weights=[78, 14, 8])[0]))

    # concrete apron
    for x in range(10, 52):
        for z in range(6, 52):
            if max(abs(x - 31), abs(z - 29)) <= 20:
                b.set(x, 0, z, B(rng.choices(
                    ["light_gray_concrete", "smooth_stone", "gray_concrete", "white_concrete"],
                    weights=[45, 25, 18, 12])[0]))

    # blast scorch under the engines
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            if dx * dx + dz * dz <= 49:
                x, z = RX + dx, RZ + dz
                if rng.random() < 0.45:
                    b.set(x, 0, z, B(rng.choice(["gray_concrete", "black_concrete", "cracked_stone_bricks"])))

    # hazard chevrons around the pad edge
    for x in range(12, 51):
        for z in range(8, 51):
            edge = max(abs(x - 31), abs(z - 29))
            if 19 <= edge <= 20 and (x + z) % 4 < 2:
                b.set(x, 0, z, B("yellow_concrete") if (x + z) % 8 < 4 else B("black_concrete"))


# --------------------------------------------------------------------------- launch table
def _launch_table(b: Build, rng: random.Random) -> None:
    # steel table with four legs and a central flame hole
    for x in range(RX - 7, RX + 8):
        for z in range(RZ - 7, RZ + 8):
            if (x - RX) ** 2 + (z - RZ) ** 2 <= 49:
                b.set(x, 3, z, B(rng.choice(["polished_andesite", "smooth_stone", "gray_concrete"])))
    for (dx, dz) in ((-6, -6), (6, -6), (-6, 6), (6, 6), (-6, 0), (6, 0), (0, -6), (0, 6)):
        for y in (1, 2):
            b.set(RX + dx, y, RZ + dz, B("smooth_stone"))
    # flame trench / exhaust pit
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            if dx * dx + dz * dz <= 16:
                inner = dx * dx + dz * dz < 9
                b.set(RX + dx, 0, RZ + dz, B(rng.choice(["black_concrete", "magma_block"]) if inner else "gray_concrete"))
                b.carve(RX + dx, 1, RZ + dz, RX + dx, 2, RZ + dz)

    # hold-down clamps
    for (dx, dz) in ((-4, 0), (4, 0), (0, -4), (0, 4)):
        for y in (4, 5):
            b.set(RX + dx, y, RZ + dz, B("polished_blackstone"))

    # flame deflector wedge on the south side of the table
    for i, w in enumerate(range(0, 5)):
        y = 4 + i
        for x in range(RX - 3 + i, RX + 4 - i):
            b.set(x, y, RZ + 6 + i, B("smooth_stone"))


# --------------------------------------------------------------------------- rocket
def _rocket(b: Build) -> None:
    """A tall two-stage rocket with fins, a copper engine section and a nose cone."""
    def ring(y: int, r: float, block, inner_cut: bool = False) -> None:
        ri = int(math.ceil(r)) + 1
        for dx in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                dist = math.hypot(dx, dz)
                if dist > r + 0.55:
                    continue
                if inner_cut and dist < r - 1.5:
                    b.carve(RX + dx, y, RZ + dz, RX + dx, y, RZ + dz)
                    continue
                b.set(RX + dx, y, RZ + dz, B(block))

    # --- engines: 4 bells + a big nozzle base
    for (dx, dz) in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        for y in range(ENGINE_Y, BODY_Y0):
            b.set(RX + dx, y, RZ + dz, B("gray_concrete" if y > ENGINE_Y else "black_concrete"))
    for (dx, dz) in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        for y in range(ENGINE_Y, BODY_Y0 - 2):
            b.set(RX + dx, y, RZ + dz, B("iron_block"))
    ring(ENGINE_Y + 1, BODY_R - 1.2, "gray_concrete", inner_cut=True)
    ring(ENGINE_Y + 2, BODY_R - 1.2, "gray_concrete", inner_cut=True)

    # --- engine section (copper)
    for y in range(BODY_Y0, BODY_Y0 + 5):
        ring(y, BODY_R, "copper_block")
    for y in (BODY_Y0 + 1, BODY_Y0 + 3):
        ring(y, BODY_R + 0.4, "cut_copper_slab")

    # --- main stage (white with black banding)
    for y in range(BODY_Y0 + 5, BODY_Y1 + 1):
        band = (y - BODY_Y0) % 7
        block = "white_concrete"
        if band in (0, 6):
            block = "black_concrete"
        elif band == 3 and y > BODY_Y0 + 14:
            block = "light_gray_concrete"
        ring(y, BODY_R, block, inner_cut=True)

    # --- company stripe (orange) + portholes
    for y in (BODY_Y0 + 17, BODY_Y0 + 18):
        ring(y, BODY_R + 0.35, "orange_concrete", inner_cut=True)
    for y in (BODY_Y0 + 8, BODY_Y0 + 13, BODY_Y0 + 23, BODY_Y0 + 28):
        b.set(RX + int(BODY_R), y, RZ, B("gray_stained_glass"))
        b.set(RX - int(BODY_R), y, RZ, B("gray_stained_glass"))
        b.set(RX, y, RZ + int(BODY_R), B("gray_stained_glass"))
        b.set(RX, y, RZ - int(BODY_R), B("gray_stained_glass"))

    # --- interstage ring
    ring(BODY_Y1 + 1, BODY_R + 0.4, "light_gray_concrete")
    ring(BODY_Y1 + 2, BODY_R - 0.4, "gray_concrete")

    # --- payload fairing: a long, smooth cone from the body radius to the tip
    y = FAIRING_Y
    radius = BODY_R
    while radius > 0.8:
        ring(y, radius, "white_concrete")
        y += 1
        radius -= 0.38
    for tip in range(2):
        b.set(RX, y + tip, RZ, B("white_concrete"))
    b.set(RX, y + 2, RZ, B("iron_block"))
    b.set(RX, y + 3, RZ, B("lightning_rod"))
    self_tip = y + 3

    # --- fins (4, swept)
    for (sx, sz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for i in range(5):
            yy = BODY_Y0 + 1 + i
            reach = 6 - i
            for t in range(1, reach):
                x = RX + sx * int(BODY_R - 1 + t)
                z = RZ + sz * int(BODY_R - 1 + t)
                b.set(x, yy, z, B("red_concrete" if i < 2 else "black_concrete"))

    # --- tower umbilical arms hugging the rocket (decor)
    for y in (BODY_Y0 + 12, BODY_Y0 + 20, BODY_Y0 + 27):
        for t in range(2, 6):
            b.set(RX - int(BODY_R) - t, y, RZ, B("gray_concrete"))
            if t in (3, 5):
                b.set(RX - int(BODY_R) - t, y + 1, RZ, B("iron_bars"))

    return self_tip


# --------------------------------------------------------------------------- gantry
def _gantry(b: Build) -> None:
    """A 30-block ferrous lattice tower west of the rocket."""
    gx0, gx1 = RX - 15, RX - 9
    gz0, gz1 = RZ - 4, RZ + 4
    top = 30

    # four corner legs (2x2 caged)
    for (lx, lz) in ((gx0, gz0), (gx1, gz0), (gx0, gz1), (gx1, gz1)):
        for y in range(1, top + 1):
            b.set(lx, y, lz, B("iron_block") if y % 10 == 0 else B("gray_concrete"))
    # cross braces every 4 blocks
    for y in range(3, top, 4):
        for x in range(gx0, gx1 + 1):
            b.set(x, y, gz0, B("gray_concrete"))
            b.set(x, y, gz1, B("gray_concrete"))
        for z in range(gz0, gz1 + 1):
            b.set(gx0, y, z, B("gray_concrete"))
            b.set(gx1, y, z, B("gray_concrete"))
        # X-bracing (two diagonals), steel only
        for i in range(min(gx1 - gx0, gz1 - gz0) + 1):
            b.set(gx0 + i, y + 1, gz0, B("light_gray_concrete"))
            b.set(gx1 - i, y + 1, gz0, B("light_gray_concrete"))
            b.set(gx0 + i, y + 1, gz1, B("light_gray_concrete"))
            b.set(gx1 - i, y + 1, gz1, B("light_gray_concrete"))

    # decks
    for y in (10, 20, top):
        for x in range(gx0, gx1 + 1):
            for z in range(gz0, gz1 + 1):
                b.set(x, y, z, B("smooth_stone_slab", type="bottom"))
    # top cabin + antenna
    for x in range(gx0 + 1, gx1):
        for z in range(gz0 + 1, gz1):
            for y in range(top + 1, top + 4):
                on_wall = x in (gx0 + 1, gx1 - 1) or z in (gz0 + 1, gz1 - 1)
                if on_wall:
                    block = "gray_stained_glass" if y == top + 2 else "light_gray_concrete"
                    b.set(x, y, z, B(block))
    for x in range(gx0 + 1, gx1):
        b.set(x, top + 4, gz0 + 1, B("light_gray_concrete"))
        b.set(x, top + 4, gz1 - 1, B("light_gray_concrete"))
    for z in range(gz0 + 1, gz1):
        b.set(gx0 + 1, top + 4, z, B("light_gray_concrete"))
        b.set(gx1 - 1, top + 4, z, B("light_gray_concrete"))
    b.set(RX - 12, top + 5, RZ, B("lightning_rod"))
    b.set(RX - 12, top + 6, RZ, B("lightning_rod"))

    # service arms reaching to the rocket
    for y in (BODY_Y0 + 12, BODY_Y0 + 20, BODY_Y0 + 27):
        for x in range(gx1 + 1, int(RX - BODY_R)):
            b.set(x, y, RZ, B("gray_concrete"))
            if x % 3 == 0:
                b.set(x, y, RZ - 1, B("iron_bars"))
                b.set(x, y, RZ + 1, B("iron_bars"))

    # flood lights on the tower
    for y in (12, 22, top):
        b.set(gx1, y, gz0, B("sea_lantern"))
        b.set(gx1, y, gz1, B("sea_lantern"))


# --------------------------------------------------------------------------- compound
def _perimeter(b: Build, rng: random.Random) -> None:
    # blast wall across the south side with a gate gap
    for x in range(12, 51):
        if 28 <= x <= 33:
            continue  # gate
        for y in (1, 2):
            b.set(x, y, 50, B("light_gray_concrete") if (x // 3) % 2 else B("gray_concrete"))
        b.set(x, 3, 50, B("smooth_stone_slab", type="bottom"))
        if x % 6 == 0:
            for y in (1, 2):
                b.set(x, y, 50, B("yellow_concrete"))

    # gate posts + sign
    for x in (27, 34):
        for y in (1, 2, 3):
            b.set(x, y, 50, B("black_concrete"))
        b.set(x, 4, 50, B("yellow_concrete"))
    for x in range(28, 34):
        b.set(x, 4, 50, B("light_gray_concrete"))
    b.set(30, 2, 50, B("red_stained_glass"))
    b.set(31, 2, 50, B("yellow_stained_glass"))

    # fuel tanks: two white painted spheres with copper banding
    for (cx, cz, r) in ((48, 16, 4), (48, 26, 4)):
        for dx in range(-r, r + 1):
            for dy in range(0, 2 * r + 1):
                for dz in range(-r, r + 1):
                    dist = math.sqrt(dx * dx + (dy - r) ** 2 + dz * dz)
                    if r - 0.6 <= dist <= r + 0.3:
                        band = dy % 5 == 2
                        b.set(cx + dx, 1 + dy, cz + dz,
                              B("white_concrete" if band else "copper_block"))
        # supports + valve
        for (sx, sz) in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            b.set(cx + sx, 1, cz + sz, B("iron_block"))
        b.set(cx, 1 + 2 * r + 1, cz, B("lightning_rod"))
    # pipe run from tanks to the pad
    for z in range(20, 27):
        for x in range(44, 49):
            b.set(x, 1, z, B("exposed_copper"))
            if x % 2 == 0:
                b.set(x, 2, z, B("iron_bars"))

    # mission-control shack in the north-west
    sx0, sx1, sz0, sz1 = 13, 22, 10, 18
    for x in range(sx0, sx1 + 1):
        for z in range(sz0, sz1 + 1):
            b.set(x, 0, z, B("smooth_stone"))
            for y in range(1, 5):
                wall = x in (sx0, sx1) or z in (sz0, sz1)
                if not wall:
                    continue
                if y in (2, 3) and (x + z) % 4 < 2:
                    b.set(x, y, z, B("cyan_stained_glass") if y == 2 else B("light_gray_stained_glass"))
                else:
                    b.set(x, y, z, B("white_concrete") if y < 4 else B("gray_concrete"))
            if not (x in (sx0, sx1) or z in (sz0, sz1)):
                b.carve(x, 1, z, x, 4, z)
    for x in range(sx0, sx1 + 1):
        for z in range(sz0, sz1 + 1):
            b.set(x, 5, z, B("light_gray_concrete"))
    # dish on the roof
    for i in range(4):
        b.set(17, 6 + i, 13, B("iron_bars"))
    for dx in (-2, -1, 0, 1, 2):
        for dz in (-1, 0, 1):
            if abs(dx) + abs(dz) <= 3:
                b.set(17 + dx, 9, 13 + dz, B("light_gray_concrete"))
    b.set(17, 10, 13, B("end_rod"))

    # flood-light towers at the corners
    for (x, z) in ((14, 44), (48, 44), (14, 8), (48, 46)):
        for y in range(1, 9):
            b.set(x, y, z, B("iron_bars") if y % 2 else B("gray_concrete"))
        for dx in (-1, 0, 1):
            b.set(x + dx, 9, z, B("sea_lantern"))
            b.set(x + dx, 10, z, B("light_gray_concrete"))

    # communication dishes along the north wall
    for (x, z) in ((36, 11), (42, 11)):
        for y in range(1, 4):
            b.set(x, y, z, B("iron_bars"))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if abs(dx) + abs(dz) <= 2:
                    b.set(x + dx, 4, z + dz, B("light_gray_concrete"))
        b.set(x, 5, z, B("end_rod"))


def _props(b: Build, rng: random.Random) -> None:
    # crates and barrels near the gantry
    for (x, z) in ((17, 30), (23, 38), (40, 40), (44, 34), (25, 12)):
        b.set(x, 1, z, B("barrel", facing="up", open="false"))
        if rng.random() < 0.6:
            b.set(x + 1, 1, z, B("iron_block"))
        if rng.random() < 0.4:
            b.set(x, 2, z, B("barrel", facing="up", open="closed" if False else "false"))
    # propellant mast on the east side of the pad
    mx, mz = RX + 11, RZ
    for y in range(1, 14):
        b.set(mx, y, mz, B("iron_block") if y % 6 == 0 else B("gray_concrete"))
    for y in (13, 14):
        for t in range(4):
            b.set(mx - t, y, mz, B("iron_bars"))
    b.set(mx, 15, mz, B("red_stained_glass"))
    b.set(mx, 16, mz, B("lightning_rod"))
    # hoses from the mast to the rocket's copper section
    for t in range(1, 6):
        b.set(mx - t, 9 - t // 3, mz, B("exposed_copper"))
    for t in range(4, int(BODY_R) + 1):
        b.set(RX + t, 8, RZ, B("exposed_copper"))

    # warning lights on the pad rim
    for ang in range(0, 360, 45):
        x = int(RX + math.cos(math.radians(ang)) * 10)
        z = int(RZ + math.sin(math.radians(ang)) * 10)
        b.set(x, 1, z, B("red_stained_glass"))
    # scorched soil / scorched props
    for _ in range(40):
        x = rng.randint(12, 50)
        z = rng.randint(10, 48)
        if b.get(x, 1, z) is None and b.get(x, 0, z) is not None:
            if rng.random() < 0.25:
                b.set(x, 0, z, B(rng.choice(["coarse_dirt", "gravel", "black_concrete"])))
