"""Procedural helpers: terrain, trees, flowers, roof shapes."""
from __future__ import annotations

import math
import random

from . import blocks as _b
from .blocks import B
from .voxel import Build


def smooth_noise_2d(seed: int, x: float, z: float, octaves: int = 3) -> float:
    """Deterministic smooth value noise in [-1, 1]."""
    rng = random.Random(seed)
    grids = []
    for o in range(octaves):
        freq = 2 ** o
        g = [[rng.uniform(-1, 1) for _ in range(freq + 2)] for _ in range(freq + 2)]
        grids.append(g)
    total = 0.0
    amp = 1.0
    norm = 0.0
    for g in grids:
        n = len(g) - 1
        fx = (x % 1.0) * n
        fz = (z % 1.0) * n
        ix, iz = int(fx), int(fz)
        tx, tz = fx - ix, fz - iz
        tx = tx * tx * (3 - 2 * tx)
        tz = tz * tz * (3 - 2 * tz)
        a = g[iz][ix]
        b = g[iz][ix + 1]
        c = g[iz + 1][ix]
        d = g[iz + 1][ix + 1]
        total += (a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz
        norm += 1
        amp *= 0.5
    return total / norm


def tree(build: Build, x: int, y: int, z: int, rng: random.Random, height: int = 6,
         leaf: str = "dark_oak_leaves", trunk: str = "dark_oak_log", big: bool = False) -> None:
    """A layered blob tree. y is the ground block below the trunk."""
    lean_x = rng.choice([-1, 0, 0, 1]) if big else 0
    lean_z = rng.choice([-1, 0, 0, 1]) if big else 0
    for i in range(height):
        tx = x + (lean_x if i > height // 2 else 0)
        tz = z + (lean_z if i > height // 2 else 0)
        build.set(tx, y + i, tz, B(trunk))
    top = y + height - 1
    tx, tz = x + lean_x, z + lean_z
    radii = [2.8, 3.4, 3.6, 3.2, 2.4] if big else [2.2, 2.8, 2.6, 1.8, 1.2]
    layer_y = top - 2
    for li, rad in enumerate(radii):
        rad_i = int(round(rad))
        yy = layer_y + li
        for dx in range(-rad_i, rad_i + 1):
            for dz in range(-rad_i, rad_i + 1):
                dist = math.hypot(dx, dz)
                if dist > rad + 0.35:
                    continue
                if dist > rad - 0.6 and rng.random() < 0.28:
                    continue
                if build.get(tx + dx, yy, tz + dz) is None:
                    build.set(tx + dx, yy, tz + dz, B(leaf))
    # crown
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if abs(dx) + abs(dz) < 2 and build.get(tx + dx, top + 1, tz + dz) is None:
                build.set(tx + dx, top + 1, tz + dz, B(leaf))
    build.set(tx, top + 2, tz, B(leaf))


def bush(build: Build, x: int, y: int, z: int, rng: random.Random, leaf: str = "azalea_leaves") -> None:
    for dx, dy, dz in ((0, 0, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
        if rng.random() < 0.9 and build.get(x + dx, y + dy, z + dz) is None:
            build.set(x + dx, y + dy, z + dz, B(leaf, persistent="true"))


def flower_cluster(build: Build, x: int, y: int, z: int, rng: random.Random, radius: int = 2) -> None:
    kinds = ["poppy", "oxeye_daisy", "azure_bluet", "dandelion", "lily_of_the_valley", "torchflower", "wither_rose"]
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            if rng.random() < 0.30 and (dx * dx + dz * dz) <= radius * radius + 1:
                on = build.get(x + dx, y, z + dz)
                above = build.get(x + dx, y + 1, z + dz)
                if on is not None and above is None:
                    kind = rng.choices(kinds, weights=[3, 2, 2, 3, 2, 1, 1])[0]
                    build.set(x + dx, y + 1, z + dz, B(kind))


def grass_patch(build: Build, x: int, y: int, z: int, rng: random.Random, radius: int = 3, density: float = 0.3) -> None:
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            if rng.random() < density and (dx * dx + dz * dz) <= radius * radius + 1:
                if build.get(x + dx, y, z + dz) is not None and build.get(x + dx, y + 1, z + dz) is None:
                    build.set(x + dx, y + 1, z + dz, B(rng.choice(["short_grass", "fern"])))


def lantern_post(build: Build, x: int, y: int, z: int) -> None:
    """A 2-high dark oak post with a glowing lantern on top."""
    build.set(x, y + 1, z, B("dark_oak_fence"))
    build.set(x, y + 2, z, B("dark_oak_fence"))
    build.set(x, y + 3, z, B("lantern", hanging="false"))


def pond(build: Build, cx: int, cz: int, rx: int, rz: int, y: int, rng: random.Random) -> None:
    """Carve a shallow pond and outline it with stones."""
    for dx in range(-rx - 2, rx + 3):
        for dz in range(-rz - 2, rz + 3):
            d = (dx / rx) ** 2 + (dz / rz) ** 2
            x, z = cx + dx, cz + dz
            if d <= 1.0:
                build.set(x, y, z, B("water"))
                build.set(x, y - 1, z, B("gravel"))
                build.carve(x, y + 1, z, x, y + 3, z)
            elif d <= 1.55 and rng.random() < 0.7:
                if build.get(x, y + 1, z) is None:
                    build.set(x, y, z, B(rng.choice(["cobbled_deepslate", "mossy_cobblestone", "tuff", "gravel"])))
            elif d <= 2.1 and rng.random() < 0.35:
                if build.get(x, y, z) is not None and build.get(x, y + 1, z) is None:
                    build.set(x, y + 1, z, B(rng.choice(["short_grass", "fern", "lily_of_the_valley"])))


def path(build: Build, points: list[tuple[int, int]], y_fn, rng: random.Random,
         block="cobbled_deepslate") -> None:
    """Draw a winding 2-wide gravel path between waypoints."""
    extra = ["gravel", "tuff", "coarse_dirt", "cobbled_deepslate"]
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        steps = max(abs(bx - ax), abs(bz - az)) or 1
        wobble = 0.0
        for i in range(steps + 1):
            t = i / steps
            wobble = math.sin(t * 9.0) * 1.2
            x = round(ax + (bx - ax) * t + wobble * (bz - az) / max(1, steps))
            z = round(az + (bz - az) * t - wobble * (bx - ax) / max(1, steps))
            for dx in (0, 1):
                for dz in (0, 1):
                    xx, zz = x + dx - 1, z + dz
                    yy = y_fn(xx, zz)
                    if yy is None:
                        continue
                    if build.get(xx, yy + 1, zz) is None:
                        kind = block if rng.random() < 0.55 else rng.choice(extra)
                        build.set(xx, yy, zz, B(kind))


def flower_bed(build: Build, x: int, z: int, rng: random.Random, radius: int = 2,
               border: str = "cobbled_deepslate") -> None:
    """A tidy flower bed: moss floor, stone border, mixed flowers inside."""
    for dx in range(-radius - 1, radius + 2):
        for dz in range(-radius - 1, radius + 2):
            d2 = dx * dx + dz * dz
            if d2 > (radius + 1.4) ** 2:
                continue
            gx, gz = x + dx, z + dz
            ground = build.get(gx, 0, gz)
            if ground is None or build.get(gx, 1, gz) is not None:
                continue
            if d2 >= radius * radius:
                if rng.random() < 0.6:
                    build.set(gx, 0, gz, B(border))
                continue
            build.set(gx, 0, gz, B("moss_block") if rng.random() < 0.7 else B("grass_block"))
    kinds = ["poppy", "oxeye_daisy", "azure_bluet", "dandelion", "lily_of_the_valley",
             "torchflower", "pink_petals"]
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            if dx * dx + dz * dz > radius * radius:
                continue
            if rng.random() < 0.55 and build.get(x + dx, 1, z + dz) is None:
                build.set(x + dx, 1, z + dz, B(rng.choice(kinds)))


def boulder(build: Build, x: int, z: int, rng: random.Random, y: int = 0) -> None:
    for dx, dy, dz, chance in ((0, 1, 0, 1.0), (1, 1, 0, 0.6), (0, 1, 1, 0.6), (0, 2, 0, 0.35)):
        if rng.random() < chance:
            build.set(x + dx, y + dy, z + dz,
                      B(rng.choice(["tuff", "mossy_cobblestone", "cobbled_deepslate"])))


# Blocks added in 2026 drops (26.1 / 26.2 / 26.3). We only sprinkle them into
# decorations, so the same scene still reads perfectly on older releases.
MC26_DECOR = {
    "flowers": ["red_shrub", "shelf_mushroom"],
    "carpet": ["cyan_cushion", "pink_cushion", "yellow_cushion"],
    "wool_slab": ["gray_wool_slab", "white_wool_slab"],
}


def spruce_26(build: Build, rng: random.Random, cells: list[tuple[int, int, int]],
              *, use: str = "flowers", chance: float = 0.5) -> None:
    """Replace some decorative cells with blocks introduced in Minecraft 26.x.

    Call this *after* the scene is built. ``cells`` are (x, y, z) positions whose
    current block is a flower / carpet / slab. Only positions that exist are touched.
    """
    options = MC26_DECOR.get(use, MC26_DECOR["flowers"])
    for (x, y, z) in cells:
        if rng.random() > chance:
            continue
        if build.get(x, y, z) is None:
            continue
        build.set(x, y, z, B(rng.choice(options)))
