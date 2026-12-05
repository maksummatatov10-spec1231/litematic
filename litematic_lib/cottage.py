"""Cottage in a Valley — dark-oak & deepslate cottage with landscaping.

Axes: x → east, z → south, y → up.  The cottage faces +x (east) and the garden
sits to the south-east of it, so the default isometric camera (looking from
+x/+z towards the scene) sees the porch, the garden and the pond at once.
"""
from __future__ import annotations

import math
import random

from . import blocks as _b
from .blocks import B
from .procedural import (
    MC26_DECOR,
    bush,
    flower_bed,
    flower_cluster,
    grass_patch,
    lantern_post,
    pond,
    tree,
)
from .voxel import Build

SIZE = 76

# ------------------------------------------------------------------ house metrics
WX0, WX1 = 24, 36      # outer wall planes
WZ0, WZ1 = 20, 38
FLOOR_Y = 0
WALL_Y0, WALL_Y1 = 1, 9
CEIL_Y = 10
RIDGE_X = 30            # ridge runs along z, in the middle of the x span
ROOF_X0, ROOF_X1 = WX0 - 1, WX1 + 1
ROOF_Z0, ROOF_Z1 = WZ0 - 1, WZ1 + 1
RIDGE_Y = 17
CHIMNEY_X, CHIMNEY_Z = 35, 24


def roof_y(x: int) -> int:
    """Height of the roof stair row at x (flat at the eaves, peak at the ridge)."""
    return RIDGE_Y - min(abs(x - RIDGE_X), 5)


def build_cottage(seed: int = 21) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 26, SIZE)
    b.name = "Cottage in a Valley"
    b.description = (
        "A cosy dark-oak & deepslate cottage with a steep tiled roof, glowing windows, "
        "a timber porch and a chimney. The garden adds a crop plot, a mossy well, a koi pond "
        "with lily pads, lantern posts and a winding gravel path. "
        "Minecraft 1.21; the cottage floor is y=0."
    )

    _terrain(b, rng)
    _house(b, rng)
    _roof(b)
    _chimney(b, rng)
    _porch(b)
    _interior(b)
    _garden(b, rng)
    _well(b)
    _pond(b, rng)
    _paths(b, rng)
    _flora(b, rng)
    return b


def _sprinkle_26_plants(b: Build, rng: random.Random) -> None:
    """Swap a few flowers for 26.3 red shrubs / shelf mushrooms."""
    candidates = []
    for (x, y, z), state in b.cells.items():
        if _b.base_id(state) in ("poppy", "oxeye_daisy", "azure_bluet", "dandelion",
                                 "lily_of_the_valley", "torchflower", "short_grass", "fern"):
            candidates.append((x, y, z))
    rng.shuffle(candidates)
    for (x, y, z) in candidates[:14]:
        b.set(x, y, z, B(rng.choice(MC26_DECOR["flowers"])))


# ------------------------------------------------------------------ terrain
def _terrain(b: Build, rng: random.Random) -> None:
    """A flat lawn with soft rolling hills only around the border."""
    cx = cz = SIZE / 2

    def hill(x: int, z: int) -> float:
        d = max(abs(x - cx), abs(z - cz)) / (SIZE / 2)
        edge = min(1.0, max(0.0, (d - 0.52) / 0.30))
        n = (
            math.sin(x * 0.075 + 1.2) * math.cos(z * 0.068 - 0.4) * 1.15
            + math.sin((x - z) * 0.045 + 2.0) * 0.85
            + (rng.random() - 0.5) * 0.30
        )
        return edge * (2.0 + n * 3.0)

    heights: dict[tuple[int, int], int] = {}
    for x in range(SIZE):
        for z in range(SIZE):
            heights[(x, z)] = int(round(hill(x, z)))

    for x in range(SIZE):
        for z in range(SIZE):
            h = heights[(x, z)]
            for y in range(h - 4, h):
                if y < h - 1:
                    b.set(x, y, z, B(rng.choice(["stone", "deepslate", "tuff", "stone"])))
                else:
                    b.set(x, y, z, B(rng.choice(["dirt", "coarse_dirt", "rooted_dirt"])))
            top = rng.choices(
                ["grass_block", "moss_block", "podzol", "grass_block"],
                weights=[70, 12, 6, 12],
            )[0]
            b.set(x, h, z, B(top))


def _flat_ground(b: Build, x: int, z: int) -> int | None:
    """Return the y of the top block if there is open air above it."""
    for y in range(2, -3, -1):
        cell = b.get(x, y, z)
        if cell is not None:
            return y
    return None


# ------------------------------------------------------------------ house
def _house(b: Build, rng: random.Random) -> None:
    # foundation skirt
    for x in range(ROOF_X0, ROOF_X1 + 1):
        for z in range(ROOF_Z0, ROOF_Z1 + 1):
            for y in range(-3, FLOOR_Y):
                b.set(x, y, z, B(rng.choice(["cobbled_deepslate", "deepslate_bricks", "cobbled_deepslate"])))

    # floor
    for x in range(WX0 + 1, WX1):
        for z in range(WZ0 + 1, WZ1):
            b.set(x, FLOOR_Y, z, B("dark_oak_planks"))

    # walls
    for y in range(WALL_Y0, WALL_Y1 + 1):
        for x in range(WX0, WX1 + 1):
            for z in range(WZ0, WZ1 + 1):
                if x in (WX0, WX1) or z in (WZ0, WZ1):
                    b.set(x, y, z, B("dark_oak_planks"))

    # stone plinth and a beam under the eaves
    for x in range(WX0, WX1 + 1):
        for z in (WZ0, WZ1):
            b.set(x, WALL_Y0, z, B("deepslate_bricks"))
            b.set(x, WALL_Y1, z, B("dark_oak_log", axis="x"))
    for z in range(WZ0 + 1, WZ1):
        for x in (WX0, WX1):
            b.set(x, WALL_Y0, z, B("deepslate_bricks"))
            b.set(x, WALL_Y1, z, B("dark_oak_log", axis="z"))

    # corner posts
    for (x, z) in ((WX0, WZ0), (WX1, WZ0), (WX0, WZ1), (WX1, WZ1)):
        for y in range(WALL_Y0 + 1, WALL_Y1):
            b.set(x, y, z, B("dark_oak_log"))

    # studs every 4 blocks
    for y in range(WALL_Y0 + 2, WALL_Y1 - 1):
        for x in range(WX0 + 4, WX1, 4):
            b.set(x, y, WZ0, B("dark_oak_log"))
            b.set(x, y, WZ1, B("dark_oak_log"))
        for z in range(WZ0 + 4, WZ1, 4):
            b.set(WX0, y, z, B("dark_oak_log"))
            b.set(WX1, y, z, B("dark_oak_log"))

    # ceiling
    for x in range(WX0, WX1 + 1):
        for z in range(WZ0, WZ1 + 1):
            if x in (WX0, WX1) or z in (WZ0, WZ1):
                b.set(x, CEIL_Y, z, B("deepslate_tiles"))
            else:
                b.set(x, CEIL_Y, z, B("dark_oak_planks"))

    _windows(b)
    _doors(b)


def _windows(b: Build) -> None:
    """Casement windows with sills, shutters and warm interior light."""
    def win_x(a0, a1, wall, y0, y1):
        """Window in a z-facing wall (spans x)."""
        for a in range(a0, a1 + 1):
            for y in range(y0, y1 + 1):
                b.set(a, y, wall, B("glass_pane"))
            b.set(a, y0 - 1, wall, B("stripped_dark_oak_log", axis="x"))
        for a in range(a0 - 1, a1 + 2):
            b.set(a, y0 - 1, wall + (1 if wall == WZ1 else -1),
                  B("dark_oak_slab", type="bottom"))
        for a in (a0 - 1, a1 + 1):
            for y in range(y0, y1 + 1):
                b.set(a, y, wall + (1 if wall == WZ1 else -1),
                      B("dark_oak_trapdoor", facing="north" if wall == WZ1 else "south",
                        half="top", open="true"))

    def win_z(a0, a1, wall, y0, y1):
        """Window in an x-facing wall (spans z)."""
        for a in range(a0, a1 + 1):
            for y in range(y0, y1 + 1):
                b.set(wall, y, a, B("glass_pane"))
            b.set(wall, y0 - 1, a, B("stripped_dark_oak_log", axis="z"))
        for a in range(a0 - 1, a1 + 2):
            b.set(wall + (1 if wall == WX1 else -1), y0 - 1, a, B("dark_oak_slab", type="bottom"))
        for a in (a0 - 1, a1 + 1):
            for y in range(y0, y1 + 1):
                b.set(wall + (1 if wall == WX1 else -1), y, a,
                      B("dark_oak_trapdoor", facing="east" if wall == WX1 else "west",
                        half="top", open="true"))

    # front (+z, the camera-facing wall): two wide windows
    win_x(26, 27, WZ1, 4, 5)
    win_x(33, 34, WZ1, 4, 5)
    # west +x visible wall: one window
    win_z(30, 31, WX1, 4, 5)
    win_z(24, 25, WX1, 4, 5)
    # back walls
    win_x(28, 29, WZ0, 4, 5)
    win_z(28, 29, WX0, 4, 5)

    # warm glow right behind the windows
    for (x, z) in ((26, WZ1 - 1), (28, WZ1 - 1), (33, WZ1 - 1), (35, WZ1 - 1),
                   (WX1 - 1, 30), (WX1 - 1, 25), (28, WZ0 + 1), (WX0 + 1, 29)):
        b.set(x, 5, z, B("shroomlight"))

    # corner trim
    for (x, z) in ((WX0, WZ0), (WX1, WZ0), (WX0, WZ1), (WX1, WZ1)):
        for y in (2, 3):
            b.set(x, y, z, B("stripped_dark_oak_log", axis="y"))


def _doors(b: Build) -> None:
    """Double door centred on the +x gable end."""
    door_z0, door_z1 = 28, 29
    for i, z in enumerate((door_z0, door_z1)):
        for y in (1, 2):
            b.set(WX1, y, z, B(
                "dark_oak_door", facing="west", half="lower" if y == 1 else "upper",
                hinge="left" if i == 0 else "right", open="false", powered="false",
            ))
    for y in range(1, 4):
        b.set(WX1, y, door_z0 - 1, B("stripped_dark_oak_log", axis="y"))
        b.set(WX1, y, door_z1 + 1, B("stripped_dark_oak_log", axis="y"))
    for z in range(door_z0 - 1, door_z1 + 2):
        b.set(WX1, 3, z, B("deepslate_tile_slab", type="bottom"))
    b.set(WX1, 4, door_z0 - 1, B("lantern", hanging="false"))


def _roof(b: Build) -> None:
    """Gabled roof running along z: stair rows rise towards the ridge, planks on the gables."""
    for x in range(ROOF_X0, ROOF_X1 + 1):
        y = roof_y(x)
        facing = "east" if x < RIDGE_X else "west"  # tall side towards the ridge
        for z in range(ROOF_Z0, ROOF_Z1 + 1):
            b.set(x, y, z, B("deepslate_tile_stairs", facing=facing, half="bottom", waterlogged="false"))
            b.set(x, y - 1, z, B("deepslate_tiles"))
        # gable ends (the +z one is the big visible facade)
        for gz in (ROOF_Z0, ROOF_Z1):
            for yy in range(CEIL_Y, y):
                b.set(x, yy, gz, B("dark_oak_planks"))
            b.set(x, y, gz, B("stripped_dark_oak_log", axis="z"))

    # barge boards
    for gz in (ROOF_Z0, ROOF_Z1):
        for x in range(ROOF_X0, ROOF_X1 + 1):
            b.set(x, roof_y(x), gz, B("stripped_dark_oak_log", axis="z"))

    # ridge cap
    for z in range(ROOF_Z0, ROOF_Z1 + 1):
        b.set(RIDGE_X, RIDGE_Y, z, B("deepslate_tile_slab", type="bottom"))

    # eave trim
    for x in (ROOF_X0, ROOF_X1):
        for z in range(ROOF_Z0, ROOF_Z1 + 1):
            b.set(x, roof_y(x) - 2, z, B("dark_oak_slab", type="bottom"))

    # big gable window in the front gable
    gz = ROOF_Z1
    for x in (RIDGE_X - 1, RIDGE_X, RIDGE_X + 1):
        for y in (13, 14):
            b.set(x, y, gz, B("glass_pane"))
    for x in (RIDGE_X - 2, RIDGE_X + 2):
        for y in (13, 14):
            b.set(x, y, gz, B("stripped_dark_oak_log", axis="y"))
    b.set(RIDGE_X - 2, 15, gz, B("dark_oak_slab", type="bottom"))
    b.set(RIDGE_X + 2, 15, gz, B("dark_oak_slab", type="bottom"))
    b.set(RIDGE_X - 1, 15, gz, B("deepslate_tile_slab", type="bottom"))
    b.set(RIDGE_X, 15, gz, B("deepslate_tile_slab", type="bottom"))
    b.set(RIDGE_X + 1, 15, gz, B("deepslate_tile_slab", type="bottom"))
    # small window in the back gable
    for x in (RIDGE_X - 1, RIDGE_X, RIDGE_X + 1):
        b.set(x, 13, ROOF_Z0, B("glass_pane"))


def _chimney(b: Build, rng: random.Random) -> None:
    top = 21
    for y in range(CEIL_Y, top + 1):
        for dx in (0, 1):
            for dz in (0, 1):
                b.set(CHIMNEY_X + dx, y, CHIMNEY_Z + dz,
                      B("cobbled_deepslate") if rng.random() < 0.5 else B("deepslate_bricks"))
    for dx in (-1, 0, 1, 2):
        for dz in (-1, 0, 1, 2):
            b.set(CHIMNEY_X + dx, top + 1, CHIMNEY_Z + dz, B("polished_deepslate_slab", type="bottom"))
    for dx in (0, 1):
        for dz in (0, 1):
            b.carve(CHIMNEY_X + dx, top + 1, CHIMNEY_Z + dz, CHIMNEY_X + dx, top + 1, CHIMNEY_Z + dz)
    b.set(CHIMNEY_X, top + 2, CHIMNEY_Z, B("campfire", lit="true", signal_fire="false"))


def _porch(b: Build) -> None:
    """Timber porch over the +x door with hanging lanterns."""
    door_z0, door_z1 = 28, 29
    px = WX1 + 1
    for (x, z) in ((px + 1, door_z0 - 1), (px + 1, door_z1 + 1)):
        for y in (1, 2, 3):
            b.set(x, y, z, B("dark_oak_fence"))
    for x in (px, px + 1):
        for z in range(door_z0 - 1, door_z1 + 2):
            b.set(x, 4, z, B("dark_oak_slab", type="bottom"))
            b.set(x, 5, z, B("deepslate_tile_slab", type="bottom"))
    b.set(px, 3, door_z0, B("lantern", hanging="true"))
    b.set(px, 3, door_z1, B("lantern", hanging="true"))
    b.set(px + 1, 1, door_z0 - 1, B("potted_flowering_azalea_bush"))
    b.set(px + 1, 1, door_z1 + 1, B("potted_fern"))


def _interior(b: Build) -> None:
    for x in range(WX0 + 3, WX0 + 9):
        for z in range(WZ0 + 5, WZ0 + 12):
            b.set(x, FLOOR_Y, z, B("red_carpet"))
    # bed in the north-west corner
    for x in (WX0 + 2, WX0 + 3):
        for z in (WZ0 + 2, WZ0 + 3):
            b.set(x, FLOOR_Y, z, B("red_bed", part="head" if z == WZ0 + 2 else "foot",
                                  facing="south", occupied="false"))
    # kitchen corner
    b.set(WX1 - 1, FLOOR_Y, WZ0 + 1, B("crafting_table"))
    b.set(WX1 - 2, FLOOR_Y, WZ0 + 1, B("barrel", facing="up", open="false"))
    b.set(WX1 - 1, FLOOR_Y, WZ0 + 2, B("smoker", facing="west", lit="true"))
    b.set(WX1 - 1, FLOOR_Y, WZ0 + 3, B("blast_furnace", facing="west", lit="true"))
    # library + storage
    for z in (WZ1 - 2, WZ1 - 1):
        b.set(WX0 + 1, FLOOR_Y, z, B("bookshelf"))
    b.set(WX0 + 1, FLOOR_Y, WZ1 - 3, B("bookshelf"))
    b.set(WX0 + 3, FLOOR_Y, WZ1 - 1, B("composter", level="3"))
    b.set(WX0 + 4, FLOOR_Y, WZ1 - 1, B("cauldron"))
    # hanging lights
    for (x, z) in ((WX0 + 5, WZ0 + 6), (WX1 - 3, WZ1 - 4)):
        b.set(x, CEIL_Y - 1, z, B("lantern", hanging="true"))
    b.set(WX0 + 6, CEIL_Y + 4, 29, B("lantern", hanging="false"))


# ------------------------------------------------------------------ garden
def _garden(b: Build, rng: random.Random) -> None:
    gx0, gx1 = 45, 56
    gz0, gz1 = 46, 56
    # soil bed
    for x in range(gx0, gx1 + 1):
        for z in range(gz0, gz1 + 1):
            b.set(x, 0, z, B("farmland", moisture="7"))
            b.carve(x, 1, z, x, 3, z)
    # water channels
    mid = (gx0 + gx1) // 2
    for z in range(gz0, gz1 + 1):
        b.set(mid, 0, z, B("water"))
    zmid = (gz0 + gz1) // 2
    for x in range(gx0, gx1 + 1):
        b.set(x, 0, zmid, B("water"))
    # crops
    crops = ["wheat", "carrots", "potatoes", "beetroots"]
    for x in range(gx0, gx1 + 1):
        for z in range(gz0, gz1 + 1):
            cell = b.get(x, 0, z)
            if cell is None or _b.base_id(cell) != "farmland" or rng.random() > 0.85:
                continue
            kind = crops[((x // 2) + (z // 2)) % len(crops)]
            props = {"age": str(rng.randint(5, 7))} if kind == "wheat" else {"age": str(rng.randint(2, 3))}
            b.set(x, 1, z, B(kind, **props))
    # fence with a gate facing the cottage
    for x in range(gx0 - 1, gx1 + 2):
        for z in (gz0 - 1, gz1 + 1):
            b.set(x, 1, z, B("dark_oak_fence"))
    for z in range(gz0 - 1, gz1 + 2):
        for x in (gx0 - 1, gx1 + 1):
            if x == gx0 - 1 and z in (zmid - 1, zmid, zmid + 1):
                continue
            b.set(x, 1, z, B("dark_oak_fence"))
    for z in (zmid - 1, zmid + 1):
        b.set(gx0 - 1, 1, z, B("dark_oak_fence_gate", facing="west", open="true", powered="false", in_wall="false"))
    # lantern posts at the gate
    b.set(gx0 - 1, 2, gz0 - 1, B("lantern", hanging="false"))
    b.set(gx1 + 1, 2, gz1 + 1, B("lantern", hanging="false"))
    # props
    b.set(gx1, 1, gz0, B("composter", level="0"))
    b.set(gx1, 1, gz1, B("barrel", facing="up", open="false"))
    b.set(gx1 - 1, 1, gz0, B("hay_block"))


def _well(b: Build) -> None:
    wx, wz = 20, 47
    for x in range(wx, wx + 3):
        for z in range(wz, wz + 3):
            for y in (0, 1):
                edge = x in (wx, wx + 2) or z in (wz, wz + 2)
                if edge:
                    b.set(x, y, z, B("mossy_cobblestone") if (x + z) % 3 else B("cobbled_deepslate"))
                else:
                    b.set(x, y, z, B("water"))
    # corner posts
    for (x, z) in ((wx, wz), (wx + 2, wz), (wx, wz + 2), (wx + 2, wz + 2)):
        for y in (2, 3):
            b.set(x, y, z, B("dark_oak_fence"))
    # little gabled roof over the well
    for z in range(wz, wz + 3):
        y = 4 + abs(z - (wz + 1))
        b.set(wx + 0, y, z, B("deepslate_tile_stairs", facing="east", half="bottom"))
        b.set(wx + 2, y, z, B("deepslate_tile_stairs", facing="west", half="bottom"))
        b.set(wx + 1, y, z, B("deepslate_tile_slab", type="top"))
    for z in range(wz, wz + 3):
        b.set(wx + 1, 5, z, B("deepslate_tile_slab", type="bottom"))
    b.set(wx + 1, 3, wz + 1, B("lantern", hanging="true"))


# ------------------------------------------------------------------ pond & paths
def _pond(b: Build, rng: random.Random) -> None:
    pond(b, 16, 60, 7, 5, 0, rng)
    pond(b, 24, 66, 4, 3, 0, rng)
    for _ in range(18):
        x = 16 + rng.randint(-6, 6)
        z = 60 + rng.randint(-5, 5)
        cell = b.get(x, 0, z)
        if cell is not None and _b.base_id(cell) == "water":
            b.set(x, 1, z, B("lily_pad"))
    for _ in range(24):
        x = 16 + rng.randint(-8, 8)
        z = 60 + rng.randint(-7, 7)
        cell = b.get(x, 0, z)
        if cell is not None and _b.base_id(cell) == "water":
            b.set(x, 1, z, B("short_grass"))
    # shoreline boulders
    for _ in range(14):
        x = 16 + rng.randint(-9, 9)
        z = 60 + rng.randint(-8, 8)
        if b.get(x, 0, z) is not None and b.get(x, 1, z) is None and rng.random() < 0.3:
            b.set(x, 0, z, B(rng.choice(["tuff", "mossy_cobblestone"])))


def _paths(b: Build, rng: random.Random) -> None:
    """A 3-wide gravel path with a rough stone border, from the porch to the garden."""
    core = ["cobbled_deepslate", "gravel", "tuff", "coarse_dirt"]
    edge = ["mossy_cobblestone", "cobbled_deepslate", "tuff"]

    def height_at(x: int, z: int) -> int | None:
        y = _flat_ground(b, x, z)
        if y is None or y > 1:
            return None
        if b.get(x, y + 1, z) is not None:
            return None
        cell = b.get(x, y, z)
        if cell is None or _b.base_id(cell) == "water":
            return None
        return y

    def paint(cx: float, cz: float) -> None:
        for x in range(int(math.floor(cx - 2)), int(math.ceil(cx + 2)) + 1):
            for z in range(int(math.floor(cz - 2)), int(math.ceil(cz + 2)) + 1):
                d = math.hypot(x - cx, z - cz)
                if d > 1.85:
                    continue
                y = height_at(x, z)
                if y is None:
                    continue
                if d <= 1.05:
                    kind = rng.choices(core, weights=[40, 34, 16, 10])[0]
                elif d <= 1.75:
                    if rng.random() < 0.55:
                        kind = edge[0]
                    else:
                        continue
                else:
                    continue
                b.set(x, y, z, B(kind))

    def polyline(points, step: float = 0.4) -> None:
        for (x0, z0), (x1, z1) in zip(points, points[1:]):
            n = max(1, int(math.hypot(x1 - x0, z1 - z0) / step))
            for i in range(n + 1):
                t = i / n
                paint(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t)

    polyline([(WX1 + 3, 28.5), (43, 32), (45, 39), (44, 46), (45, 54), (47, 60)])
    polyline([(43, 32), (36, 38), (28, 45), (24, 52)])
    polyline([(45, 39), (38, 32), (33, 24)])

    # lantern posts along the path
    for (x, z) in ((42, 34), (44, 48), (47, 62), (31, 47), (34, 27)):
        lantern_post(b, x, 0, z)


def _flora(b: Build, rng: random.Random) -> None:
    tree(b, 10, 0, 12, rng, height=9, big=True)
    tree(b, 66, 0, 12, rng, height=9, big=True)
    tree(b, 8, 0, 34, rng, height=8, big=True)
    tree(b, 68, 0, 36, rng, height=8, big=True)
    tree(b, 62, 0, 68, rng, height=8, big=True)
    tree(b, 8, 0, 68, rng, height=7)
    tree(b, 38, 0, 8, rng, height=7)
    tree(b, 70, 0, 56, rng, height=8)
    tree(b, 30, 0, 68, rng, height=7)
    tree(b, 6, 0, 52, rng, height=8, leaf="azalea_leaves", trunk="birch_log")
    tree(b, 58, 0, 52, rng, height=7, leaf="azalea_leaves", trunk="birch_log")

    for (x, z) in ((20, 16), (62, 28), (14, 42), (56, 18), (36, 42), (64, 62), (28, 60), (50, 16)):
        bush(b, x, 1, z, rng)
    for (x, z) in ((18, 20), (44, 18), (20, 32), (48, 24), (32, 14), (40, 42), (60, 46), (24, 56), (52, 36), (38, 52)):
        flower_bed(b, x, z, rng, radius=2)

    # 26.3 flavour: a couple of red shrubs and shelf mushrooms in the beds
    _sprinkle_26_plants(b, rng)
    for (x, z) in ((12, 26), (62, 46), (26, 12), (54, 64), (34, 64), (56, 8), (14, 52), (68, 24),
                   (50, 62), (20, 64), (58, 20), (6, 46)):
        grass_patch(b, x, 0, z, rng, radius=3, density=0.30)
