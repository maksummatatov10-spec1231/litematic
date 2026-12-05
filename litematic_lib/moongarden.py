"""Moonlit Shrine Garden — a small arcane shrine on a floating stone platform.

A showcase piece: concentric stone terraces, four lantern obelisks, an arched
gate, a sakura-like azalea tree dropping pink petals, and a central beacon.
"""
from __future__ import annotations

import math
import random

from . import blocks as _b
from .blocks import B
from .procedural import flower_bed, lantern_post, tree
from .voxel import Build

SIZE = 46
CX = CZ = SIZE / 2
RAD = 19


def build_moongarden(seed: int = 7) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 22, SIZE)
    b.name = "Moonlit Shrine Garden"
    b.description = (
        "A floating shrine garden: concentric deepslate & quartz terraces, four lantern "
        "obelisks, a tall arched gate, a flowering azalea tree and a glowing beacon in the "
        "middle. Great as a portal hub or a sky island centrepiece. Minecraft 1.21."
    )

    _platform(b, rng)
    _terraces(b)
    _gate(b)
    _obelisks(b)
    _shrine(b, rng)
    _tree_and_beds(b, rng)
    return b


def _inside(x: int, z: int, r: float) -> bool:
    return (x - CX) ** 2 + (z - CZ) ** 2 <= r * r


def _platform(b: Build, rng: random.Random) -> None:
    """A thick floating disc with a rocky underside."""
    for x in range(SIZE):
        for z in range(SIZE):
            if not _inside(x, z, RAD):
                continue
            b.set(x, 0, z, B(rng.choice(["polished_deepslate", "deepslate_tiles", "deepslate_tiles"])))
            # underside tapers to a point
            depth = int(2 + 3 * (1 - math.hypot(x - CX, z - CZ) / RAD))
            for d in range(1, depth + 1):
                if rng.random() < 0.85:
                    b.set(x, -d, z, B(rng.choice(["deepslate", "cobbled_deepslate", "tuff"])))
    # stone rim
    for x in range(SIZE):
        for z in range(SIZE):
            d = math.hypot(x - CX, z - CZ)
            if RAD - 1.2 < d <= RAD:
                b.set(x, 1, z, B(rng.choice(["deepslate_bricks", "polished_deepslate"])))


def _terraces(b: Build) -> None:
    """Two raised circular terraces around the centre."""
    for x in range(SIZE):
        for z in range(SIZE):
            d = math.hypot(x - CX, z - CZ)
            if d <= 11.5:
                b.set(x, 1, z, B("calcite") if int(d) % 2 else B("smooth_quartz"))
            elif d <= 12.4:
                b.set(x, 1, z, B("polished_deepslate_slab", type="bottom"))
            if d <= 5.6:
                b.set(x, 2, z, B("smooth_quartz"))
            elif d <= 6.3:
                b.set(x, 2, z, B("deepslate_tile_slab", type="top"))
                b.set(x, 1, z, B("deepslate_tiles"))


def _gate(b: Build) -> None:
    """A tall torii-like gate on the west edge, facing the centre."""
    gx = 7
    gz0, gz1 = 19, 27
    for gz in (gz0, gz1):
        for y in range(2, 13):
            b.set(gx, y, gz, B("stripped_dark_oak_log", axis="y"))
        # base
        for dx in (0, 1):
            for dz in (-1, 1):
                b.set(gx + dx, 2, gz + dz, B("deepslate_bricks"))
    # lintels
    for gz in range(gz0 - 1, gz1 + 2):
        for dx in (0, 1):
            b.set(gx + dx, 13, gz, B("dark_oak_log", axis="z"))
            b.set(gx + dx, 10, gz, B("dark_oak_slab", type="bottom"))
    for gz in range(gz0 - 2, gz1 + 3):
        b.set(gx, 15, gz, B("deepslate_tile_slab", type="bottom"))
        b.set(gx + 1, 15, gz, B("deepslate_tile_slab", type="bottom"))
    # hanging lanterns
    for gz in (gz0 + 1, gz1 - 1):
        b.set(gx, 12, gz, B("lantern", hanging="true"))


def _obelisks(b: Build) -> None:
    """Four small lantern obelisks on the outer ring."""
    for (dx, dz) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        ox = int(CX + dx * 15)
        oz = int(CZ + dz * 15)
        for y in range(1, 4):
            b.set(ox, y, oz, B("deepslate_bricks"))
            b.set(ox + 1, y, oz, B("deepslate_bricks"))
            b.set(ox, y, oz + 1, B("deepslate_bricks"))
            b.set(ox + 1, y, oz + 1, B("deepslate_bricks"))
        for (x, z) in ((ox, oz), (ox + 1, oz), (ox, oz + 1), (ox + 1, oz + 1)):
            b.set(x, 4, z, B("deepslate_tile_slab", type="bottom"))
        b.set(ox, 5, oz, B("sea_lantern"))
        b.set(ox + 1, 5, oz, B("sea_lantern"))
        b.set(ox, 5, oz + 1, B("sea_lantern"))
        b.set(ox + 1, 5, oz + 1, B("sea_lantern"))
        b.set(ox, 6, oz, B("deepslate_tile_slab", type="top"))


def _shrine(b: Build, rng: random.Random) -> None:
    """The central shrine: a small quartz pavilion with a beacon of light."""
    for x in range(int(CX) - 3, int(CX) + 4):
        for z in range(int(CZ) - 3, int(CZ) + 4):
            b.set(x, 3, z, B("smooth_quartz"))
    for (dx, dz) in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        for y in range(4, 8):
            b.set(int(CX) + dx, y, int(CZ) + dz, B("stripped_dark_oak_log", axis="y"))
    for x in range(int(CX) - 3, int(CX) + 4):
        for z in range(int(CZ) - 3, int(CZ) + 4):
            if abs(x - CX) < 3 and abs(z - CZ) < 3:
                b.set(x, 8, z, B("deepslate_tile_stairs", facing="north" if z < CZ else "south", half="bottom"))
    # altar + beacon
    b.set(int(CX), 4, int(CZ), B("glowstone"))
    b.set(int(CX), 5, int(CZ), B("lantern", hanging="false"))
    b.set(int(CX) + 1, 4, int(CZ) - 1, B("potted_flowering_azalea_bush"))
    b.set(int(CX) - 1, 4, int(CZ) + 1, B("potted_fern"))


def _tree_and_beds(b: Build, rng: random.Random) -> None:
    tree(b, int(CX) + 12, 2, int(CZ) - 10, rng, height=6,
         leaf="flowering_azalea_leaves", trunk="dark_oak_log", big=False)
    for (x, z) in ((int(CX) - 12, int(CZ) + 12), (int(CX) + 14, int(CZ) + 10),
                   (int(CX) - 14, int(CZ) - 10)):
        flower_bed(b, x, z, rng, radius=2)

    # 26.3 cushions around the shrine terrace — a nice sit-down spot
    for (dx, dz, colour) in ((-3, 4, "cyan_cushion"), (4, 3, "pink_cushion"), (0, -5, "yellow_cushion")):
        cx_, cz_ = int(CX) + dx, int(CZ) + dz
        if b.get(cx_, 2, cz_) is None:
            b.set(cx_, 2, cz_, B(colour))
    for (x, z) in ((int(CX) - 9, int(CZ) - 15), (int(CX) + 10, int(CZ) + 15)):
        lantern_post(b, x, 1, z)
