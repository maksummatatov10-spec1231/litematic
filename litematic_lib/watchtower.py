"""Twilight Watchtower — a ruined-modern deepslate tower on a rocky outcrop.

A 3-storey tower with a spiral stair, arched windows, a wood-and-tile roof, a
beacon at the top and a small lantern-lit courtyard at its feet.
"""
from __future__ import annotations

import math
import random

from . import blocks as _b
from .blocks import B
from .procedural import MC26_DECOR, boulder, flower_bed, lantern_post
from .voxel import Build

SIZE = 54
CX, CZ = 27, 27

# tower metrics (octagonal-ish footprint approximated with a rounded square)
TX0, TX1 = 21, 33
TZ0, TZ1 = 21, 33
BASE_Y = 0
FLOOR2 = 5
FLOOR3 = 10
TOP_Y = 18
RADIUS = 5.2


def build_watchtower(seed: int = 3) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 32, SIZE)
    b.name = "Twilight Watchtower"
    b.description = (
        "A three-storey deepslate watchtower with a winding interior stair, arched windows "
        "glowing with lantern light, a steep tiled roof with a beacon, and a lantern-lit "
        "stone courtyard with banners. Minecraft 1.21; base sits at y=0."
    )

    _terrain(b, rng)
    _tower(b, rng)
    _roof(b)
    _courtyard(b, rng)
    return b


def _in_tower(x: int, z: int, pad: float = 0.0) -> bool:
    """Rounded-square footprint."""
    dx = abs(x - (TX0 + TX1) / 2)
    dz = abs(z - (TZ0 + TZ1) / 2)
    half = (TX1 - TX0) / 2 + pad
    return max(dx, dz) <= half and math.hypot(max(0, dx - half + 2.5), max(0, dz - half + 2.5)) <= 2.5


def _terrain(b: Build, rng: random.Random) -> None:
    for x in range(SIZE):
        for z in range(SIZE):
            d = math.hypot(x - CX, z - CZ)
            h = 0
            if d > 17:
                # stepped terraces every 4 blocks so the hill reads smoothly at 2:1 iso
                h = 2 * int(min(3, max(0, (d - 17) // 4.5)))
            b.fill(x, h - 4, z, x, h - 1, z, B(rng.choice(["stone", "deepslate", "tuff"])))
            top = "grass_block" if d > 15 else rng.choice(["grass_block", "cobbled_deepslate", "moss_block"])
            b.set(x, h, z, B(top))

    # rocky outcrop under the tower
    for x in range(SIZE):
        for z in range(SIZE):
            d = math.hypot(x - CX, z - CZ)
            if d <= 14:
                lift = int(round(max(0, (14 - d) * 0.35)))
                for y in range(1, lift + 1):
                    b.set(x, y, z, B(rng.choice(["cobbled_deepslate", "deepslate", "tuff", "mossy_cobblestone"])))


def _tower(b: Build, rng: random.Random) -> None:
    # hollow tower shell
    for y in range(BASE_Y + 1, TOP_Y + 1):
        for x in range(TX0, TX1 + 1):
            for z in range(TZ0, TZ1 + 1):
                if not _in_tower(x, z):
                    continue
                edge = not _in_tower(x, z, -0.9)
                if edge:
                    if y % 4 == 0:
                        block = B("deepslate_bricks")
                    elif rng.random() < 0.18:
                        block = B(rng.choice(["cracked_deepslate_bricks", "cobbled_deepslate", "deepslate_tiles"]))
                    else:
                        block = B("deepslate_tiles")
                    b.set(x, y, z, block)
                else:
                    b.carve(x, y, z, x, y, z)

    # floors
    for y, ring in ((BASE_Y, "polished_deepslate"), (FLOOR2, "dark_oak_planks"), (FLOOR3, "dark_oak_planks")):
        for x in range(TX0, TX1 + 1):
            for z in range(TZ0, TZ1 + 1):
                if _in_tower(x, z):
                    b.set(x, y, z, B(ring))

    # entrance arch on the south wall (visible side)
    for x in range(25, 30):
        for y in range(1, 5):
            b.carve(x, y, TZ1, x, y, TZ1)
    for x in (24, 30):
        for y in (1, 2, 3, 4):
            b.set(x, y, TZ1, B("stripped_dark_oak_log", axis="y"))
    for x in range(25, 30):
        b.set(x, 5, TZ1, B("deepslate_tile_slab", type="bottom"))
    # door leaves
    for y in (1, 2, 3):
        b.set(27, y, TZ1, B("dark_oak_door", facing="north", half="lower" if y % 2 else "upper", hinge="left", open="false", powered="false"))

    # arched windows + glowing panes on all four sides
    def window(cx_: int, cz_: int, axis: str, y0: int) -> None:
        for i in (-1, 0, 1):
            x, z = (cx_ + i, cz_) if axis == "x" else (cx_, cz_ + i)
            for y in (y0, y0 + 1):
                b.set(x, y, z, B("glass_pane"))
            b.set(x, y0 + 2, z, B("deepslate_tile_slab", type="bottom"))
        inner = (cx_, cz_)
        b.set(inner[0], y0, inner[1] + (1 if axis == "x" else 0), B("shroomlight")) if axis == "x" else b.set(inner[0] + 1, y0, inner[1], B("shroomlight"))

    for y0 in (2, 7, 13):
        window(CX, TZ1, "x", y0)
        window(CX, TZ0, "x", y0)
        window(TX1, CZ, "z", y0)
        window(TX0, CZ, "z", y0)

    # corbels under the parapet
    for x in range(TX0 - 1, TX1 + 2):
        for z in range(TZ0 - 1, TZ1 + 2):
            if _in_tower(x, z, 0.6) and not _in_tower(x, z):
                b.set(x, TOP_Y, z, B("deepslate_tile_stairs", facing="south" if z > CZ else "north", half="top"))
    for x in range(TX0 - 1, TX1 + 2):
        for z in range(TZ0 - 1, TZ1 + 2):
            if _in_tower(x, z, 0.6):
                b.set(x, TOP_Y + 1, z, B("deepslate_bricks"))
                if not _in_tower(x, z, -0.2) or (x + z) % 3 == 0:
                    b.set(x, TOP_Y + 2, z, B("deepslate_brick_wall"))

    # interior spiral stair (log steps hugging the wall)
    stair_cells = [
        (22, 1, 32), (22, 2, 31), (23, 3, 30), (24, 4, 30), (25, 5, 30),
        (31, 6, 22), (31, 7, 23), (31, 8, 24), (31, 9, 25), (30, 10, 26),
    ]
    for (x, y, z) in stair_cells:
        b.set(x, y, z, B("deepslate_tile_stairs", facing="east" if x < CX else "west", half="bottom"))
    # a couple of landings
    b.set(28, FLOOR2, 29, B("lantern", hanging="false"))
    b.set(26, FLOOR3, 25, B("lantern", hanging="false"))


def _roof(b: Build) -> None:
    """Steep wooden-and-tile roof with a beacon."""
    # roof pyramid
    for i, half in enumerate(range(6, -1, -1)):
        y = TOP_Y + 1 + i
        for x in range(CX - half, CX + half + 1):
            for z in range(CZ - half, CZ + half + 1):
                on_edge = abs(x - CX) == half or abs(z - CZ) == half
                if not on_edge:
                    continue
                if half <= 1:
                    b.set(x, y, z, B("deepslate_tile_slab", type="bottom"))
                else:
                    facing = "south" if z > CZ else ("north" if z < CZ else ("east" if x > CX else "west"))
                    b.set(x, y, z, B("deepslate_tile_stairs", facing=facing, half="bottom"))
    b.set(CX, TOP_Y + 8, CZ, B("deepslate_tiles"))
    b.set(CX, TOP_Y + 9, CZ, B("dark_oak_fence"))
    b.set(CX, TOP_Y + 10, CZ, B("lantern", hanging="false"))
    b.set(CX, TOP_Y + 11, CZ, B("lantern", hanging="false"))

    # decorative corner spires
    for (dx, dz) in ((-5, -5), (-5, 5), (5, -5), (5, 5)):
        for y in (TOP_Y + 1, TOP_Y + 2):
            b.set(CX + dx, y, CZ + dz, B("dark_oak_fence"))


def _courtyard(b: Build, rng: random.Random) -> None:
    # cobbled courtyard ring
    for x in range(SIZE):
        for z in range(SIZE):
            d = math.hypot(x - CX, z - CZ)
            if 7.5 < d < 15:
                ground = b.get(x, 1, z)
                if ground is not None and b.get(x, 2, z) is None and rng.random() < 0.55:
                    b.set(x, 1, z, B(rng.choice(["cobbled_deepslate", "mossy_cobblestone", "cobbled_deepslate", "tuff"])))

    # lantern posts around the courtyard
    for ang in (0.6, 2.2, 3.6, 5.1):
        x = int(CX + math.cos(ang) * 12)
        z = int(CZ + math.sin(ang) * 12)
        lantern_post(b, x, 1, z)

    # flower beds & boulders
    for (x, z) in ((CX - 11, CZ + 8), (CX + 10, CZ - 7), (CX + 9, CZ + 10)):
        flower_bed(b, x, z, rng, radius=2)

    # 26.3 flavour: shelf mushrooms on the outcrop + red shrubs in the beds
    for _ in range(10):
        x = CX + rng.randint(-12, 12)
        z = CX + rng.randint(-12, 12)
        y = 2
        if b.get(x, y, z) is None and b.get(x, y + 1, z) is None:
            b.set(x, y, z, B(rng.choice(["shelf_mushroom", "red_shrub"])))
    for (x, z) in ((CX - 13, CZ - 10), (CX + 13, CZ + 3), (CX + 4, CZ - 14)):
        boulder(b, x, z, rng, y=1)

    # pennant banners flanking the door
    for x in (23, 31):
        for y in (1, 2, 3):
            b.set(x, y, TZ1 + 1, B("dark_oak_fence"))
        b.set(x, 4, TZ1 + 1, B("red_banner"))
    # gravel approach path
    for z in range(TZ1 + 1, SIZE - 2):
        for dx in (-1, 0, 1):
            x = CX + dx
            ground = b.get(x, 1, z)
            if ground is not None and b.get(x, 2, z) is None:
                b.set(x, 1, z, B(rng.choice(["cobbled_deepslate", "gravel", "tuff"])))

    # fire pit
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if abs(dx) + abs(dz) <= 1:
                b.set(CX + dx, 1, TZ1 + 5, B("cobbled_deepslate"))
    b.set(CX, 2, TZ1 + 5, B("campfire", lit="true", signal_fire="false"))
