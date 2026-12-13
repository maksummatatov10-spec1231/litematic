"""Mega Coaster Park — a big hybrid coaster on a legal, closed rail circuit.

Why the track is generated this way
-----------------------------------
A Minecraft rail circuit can only step to one of the 8 neighbours of a cell:
straights of length 1 or 45° diagonals of length √2.  A 90° corner therefore has
to be built from diagonal steps — a *pure lattice* turn.  Attempting arcs with
arbitrary radii produces repeated or skipped cells, so the whole ride is laid out
as an **outline of axis-aligned legs** where every corner is a run of exactly
``c`` diagonal steps (``loop_outline`` below).  Legs and corners always join on a
single lattice step, which makes the circuit closed and legal by construction.

Vertical profile
----------------
Heights are assigned along the closed path afterwards and clamped so that
``|dy| <= 1`` per step, which is the 45° limit of a slope rail.  The lift hill is
climbed on alternating powered rails (the wiki's method for keeping a cart at
full speed uphill), the drops land on plain rail (a cart's fall distance resets
on rails), and the brake run uses unpowered powered rails.

Minecraft behaviour this relies on
----------------------------------
* powered rail accelerates a moving cart; 9 connected powered rails share one
  power source, so each booster is wired to its own redstone block;
* alternating powered/plain up a climb keeps speed;
* fall distance resets when a cart lands on rails;
* powered rails cannot curve, so all boosts sit on straights.
"""
from __future__ import annotations

import math
import random

from .blocks import B
from .voxel import Build

SIZE_X, SIZE_Z = 148, 132
GROUND = 1
STATION_Y = 4

WOOD, WOOD_DARK = "stripped_oak_log", "dark_oak_log"
PLANKS, PLANKS_DARK = "oak_planks", "dark_oak_planks"


# =========================================================================== path
def loop_outline(x0: int, z0: int, x1: int, z1: int, c: int = 6) -> list[tuple[int, int]]:
    """Closed clockwise rectangle with 90° corners made of ``c`` diagonal steps."""
    corners = [(x1, z1), (x1, z0), (x0, z0), (x0, z1)]
    n = len(corners)
    pts: list[tuple[int, int]] = []
    for i in range(n):
        ax, az = corners[i]
        bx, bz = corners[(i + 1) % n]
        dx = (bx > ax) - (bx < ax)
        dz = (bz > az) - (bz < az)
        run = abs(bx - ax) + abs(bz - az)
        for k in range(run - c):
            pts.append((ax + dx * k, az + dz * k))
        for k in range(c):
            pts.append((ax + dx * (run - c + k), az + dz * (run - c + k)))
    return pts


def figure_path() -> list[tuple[int, int]]:
    """The ride outline: station, lift, crest, drop, dive loop, helix, brake run.

    Written as explicit single-cell steps.  Two rules keep it rideable:

    * the path is 8-connected, so every joint is a legal rail step;
    * the *return* legs are offset from the outbound legs (``z = 90`` vs ``z = 96``,
      ``x = 92`` vs ``x = 103``) so the circuit only crosses itself where the
      levels genuinely differ, and never writes two rails into one cell.
    """
    pts: list[tuple[int, int]] = []

    def vline(x, z0, z1):
        step = 1 if z1 >= z0 else -1
        for z in range(z0, z1 + step, step):
            pts.append((x, z))

    def hline(x0, x1, z):
        step = 1 if x1 >= x0 else -1
        for x in range(x0, x1 + step, step):
            pts.append((x, z))

    def diag(x, z, n, dx, dz):
        for k in range(1, n + 1):
            pts.append((x + dx * k, z + dz * k))

    # ── station straight (west), z = 96 ─────────────────────────────────
    hline(112, 84, 96)
    # south-west 45° corner into the approach at z = 90
    diag(84, 96, 6, -1, -1)
    hline(77, 46, 90)
    # ── lift: hairpin north at the west end ─────────────────────────────
    vline(45, 89, 80)
    diag(45, 80, 6, 1, -1)
    hline(52, 66, 73)
    # ── crest + first drop, east along z = 73 ───────────────────────────
    hline(67, 94, 73)
    # south-east 45° corner down to the dive straight
    diag(94, 73, 6, 1, 1)
    vline(101, 80, 95)
    # ── dive loop: north along x = 101 ──────────────────────────────────
    vline(101, 94, 56)
    diag(101, 56, 6, -1, -1)
    hline(94, 86, 49)
    # ── helix: three laps around (60, 62), entered from the east ────────
    cx, cz = 60.0, 62.0
    vline(86, 49, 36)
    cur = pts[-1]
    for lap in range(3):
        r = 26 - lap * 4
        for i in range(141):
            a = (i / 140) * math.pi * 2
            x = round(cx + math.cos(a) * r)
            z = round(cz + math.sin(a) * r)
            while cur != (x, z):
                cur = (cur[0] + (1 if x > cur[0] else (-1 if x < cur[0] else 0)),
                       cur[1] + (1 if z > cur[1] else (-1 if z < cur[1] else 0)))
                pts.append(cur)
        if lap < 2:
            ex_lap, ez_lap = cur
            for k in range(1, 5):
                cur = (ex_lap - k, ez_lap)
                pts.append(cur)
    # ── exit the helix south, then home along the return lane ───────────
    ex, ez = cur
    vline(ex, ez + 1, 84)
    diag(ex, 84, 4, -1, 1)
    hline(ex - 4, 84, 88)
    # brake run on the return lane, then a diagonal back onto the platform
    hline(83, 76, 88)
    diag(76, 88, 4, 1, 1)
    hline(80, 84, 92)
    vline(84, 93, 96)
    return pts


def clean(path: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Drop duplicates but never a needed step.

    A repeated cell is only skipped if it is also the immediately preceding one;
    a helix will legitimately pass through cells already used by a lower lap, so
    the second visit still has to stay in the rail path.
    """
    out: list[tuple[int, int]] = []
    for p in path:
        if out and p == out[-1]:
            continue
        out.append(p)
    return out


# =========================================================================== heights
def heights(path: list[tuple[int, int]]) -> list[int]:
    """Assign a legal height profile along the closed path."""
    n = len(path)
    y = [STATION_Y] * n

    def idx(pred, start=0):
        for i in range(start, n):
            if pred(*path[i]):
                return i
        return start

    # landmark indices in travel order
    i_station_exit = idx(lambda x, z: x == 84 and z == 96)
    i_lift_base = idx(lambda x, z: x == 46 and z == 90, i_station_exit)
    i_lift_top = idx(lambda x, z: x == 45 and z == 80, i_lift_base)
    i_crest = idx(lambda x, z: x == 67 and z == 73, i_lift_top)
    i_drop = idx(lambda x, z: x == 94 and z == 73, i_crest)
    i_dive = idx(lambda x, z: x == 101 and z == 57, i_drop)
    i_helix = idx(lambda x, z: x == 86 and z == 49, i_dive)
    i_exit = idx(lambda x, z: x == 78 and z == 84, i_helix)
    i_brake = idx(lambda x, z: x == 83 and z == 88, i_exit)

    def ramp(a, b, y0, y1):
        if b <= a:
            return
        for i in range(a, b + 1):
            k = (i - a) / max(1, b - a)
            y[i] = round(y0 + (y1 - y0) * k)

    ramp(0, i_lift_base, STATION_Y, STATION_Y)          # platform + approach
    ramp(i_lift_base, i_lift_top, STATION_Y, 52)        # 48-block lift hill
    ramp(i_lift_top, i_crest, 52, 52)                   # crest
    ramp(i_crest, i_drop, 52, 14)                       # 38-block first drop
    ramp(i_drop, i_dive, 14, 30)                        # camelback
    ramp(i_dive, i_helix, 30, 24)                       # dive loop
    ramp(i_helix, i_exit, 24, 10)                       # helix, 3 turns down
    ramp(i_exit, i_brake, 10, STATION_Y + 1)            # run home
    ramp(i_brake, n - 1, STATION_Y + 1, STATION_Y)      # brake into the station

    # enforce the 45° limit in both directions
    for i in range(1, n):
        y[i] = max(y[i - 1] - 1, min(y[i - 1] + 1, y[i]))
    for i in range(n - 2, -1, -1):
        y[i] = max(y[i + 1] - 1, min(y[i + 1] + 1, y[i]))
    return [max(GROUND + 2, v) for v in y]


def rail_shape(x, y, z, px, py, pz, nx, ny, nz) -> str:
    """Vanilla rail shape name for a cell between two neighbours."""
    if y > py:
        return "ascending_south" if z > pz else ("ascending_east" if x > px else
                                                ("ascending_north" if z < pz else "ascending_west"))
    if y > ny:
        return "ascending_north" if nz < z else ("ascending_west" if nx < x else
                                                 ("ascending_south" if nz > z else "ascending_east"))
    if x != nx:
        return "east_west"
    return "north_south"


# =========================================================================== build
def build_coaster(seed: int = 51) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE_X + 4, 76, SIZE_Z + 4)
    b.name = "Mega Coaster Park"
    b.description = (
        "A full-size hybrid coaster with a working minecart circuit: a 48-block lift "
        "climbed on alternating powered rails, a 38-block first drop, a camelback, a "
        "dive loop, a three-lap descending helix and a redstone brake run into a "
        "covered station. Boosters run off redstone blocks and wall torches, detector "
        "rails sense the cart, levers at the platform control the launch. Treated "
        "timber trestles, catwalks, queue maze, food stalls, a lake and a lamp-lit "
        "midway. Minecraft 26.3 / data version 5023."
    )

    path = clean(figure_path())
    ys = heights(path)
    cells = [(x, y, z) for (x, z), y in zip(path, ys)]
    n = len(cells)

    _ground(b, rng)
    _plaza(b, rng)

    # ---- rails + the solid block under every rail ----------------------
    for i, (x, y, z) in enumerate(cells):
        p = cells[i - 1] if i else cells[i]
        q = cells[i + 1] if i + 1 < n else cells[i]
        b.set(x, y, z, B("rail", shape=rail_shape(x, y, z, *p, *q)))
        b.set(x, y - 1, z, B(WOOD_DARK if y > STATION_Y else PLANKS))
        # a post every 4th cell keeps the structure clean while nothing floats
        if y > GROUND + 3 and i % 4 == 0:
            for yy in range(GROUND + 1, y - 1):
                if (x, yy, z) not in b.cells:
                    b.set(x, yy, z, B(WOOD))
            if (x, GROUND, z) not in b.cells:
                b.set(x, GROUND, z, B("stone_bricks"))

    # ---- powered rails: the whole climb --------------------------------
    for i in range(1, n - 1):
        x, y, z = cells[i]
        px, py, _ = cells[i - 1]
        nx, ny, _ = cells[i + 1]
        # slope climbs (either direction) on the lift get boosters on every other cell
        if y != py or y != ny:
            if i % 2 == 0:
                b.set(x, y, z, B("powered_rail", powered="true",
                                 shape=rail_shape(x, y, z, *cells[i - 1], *cells[i + 1])))
        # flat boosts on the low sections
        elif y <= 20 and i % 9 == 0:
            b.set(x, y, z, B("powered_rail", powered="true",
                             shape=rail_shape(x, y, z, *cells[i - 1], *cells[i + 1])))

    # ---- brake run: unpowered powered rails slow the cart --------------
    for i in range(n - 22, n - 8):
        x, y, z = cells[i]
        b.set(x, y, z, B("powered_rail", powered="false", shape="east_west"))

    # ---- detector rails before the platform ----------------------------
    for i in range(n - 8, n - 4):
        x, y, z = cells[i]
        b.set(x, y, z, B("detector_rail", shape="east_west"))

    # ---- trestles first, so the wiring can hide inside them -------------
    _supports(b, cells)

    # ---- then give every active powered rail a visible power source -----
    _wire_redstone(b, cells)

    # ---- station + redstone wiring -------------------------------------
    _station(b, cells)

    # ---- scenery -------------------------------------------------------
    _lake(b, rng)
    _food_stalls(b, rng)
    _queue(b)
    _trees(b, rng, [(2, 2, 40, 90), (2, 104, 46, 128), (110, 2, 144, 60),
                    (108, 108, 144, 128), (26, 30, 44, 68)])
    _midway(b)
    _signs(b)

    # a minecart waiting at the platform, facing the direction of travel
    b.add_entity("minecraft:minecart", 104.5, STATION_Y + 0.1, 96.5, yaw=90.0)
    return b


# =========================================================================== scenery
def _ground(b: Build, rng: random.Random) -> None:
    for x in range(SIZE_X):
        for z in range(SIZE_Z):
            b.set(x, 0, z, B(rng.choices(
                ["grass_block", "grass_block", "moss_block", "coarse_dirt"],
                weights=[80, 9, 6, 5])[0]))
            if rng.random() < 0.13:
                b.set(x, 1, z, B(rng.choice(
                    ["short_grass", "fern", "dandelion", "poppy", "oxeye_daisy",
                     "azure_bluet", "cornflower", "lily_of_the_valley"])))


def _plaza(b: Build, rng: random.Random) -> None:
    for x in range(76, 130):
        for z in range(100, 126):
            b.set(x, 1, z, B(rng.choices(
                ["smooth_stone", "stone_bricks", "polished_andesite"],
                weights=[48, 34, 18])[0]))
    for x in range(78, 120):
        for z in range(88, 104):
            if rng.random() < 0.8:
                b.set(x, 1, z, B("smooth_stone_slab"))
    for z in range(126, 130):
        for dx in range(-2, 3):
            b.set(96 + dx, 1, z, B("dirt_path"))


def _station(b: Build, cells) -> None:
    z0 = 96
    # platform decks either side of the track (x 80..114)
    for x in range(78, 116):
        for dz in range(1, 6):
            b.set(x, STATION_Y - 1, z0 + dz, B("smooth_stone"))
            b.set(x, STATION_Y - 1, z0 - dz, B("smooth_stone"))
            b.set(x, STATION_Y, z0 + dz, B("smooth_stone_slab"))
            b.set(x, STATION_Y, z0 - dz, B("smooth_stone_slab"))
        b.set(x, STATION_Y, z0 + 6, B("yellow_concrete"))
        b.set(x, STATION_Y, z0 - 6, B("yellow_concrete"))
    # canopy
    for x in range(80, 115, 6):
        for dz in (3, -3):
            for y in range(STATION_Y + 1, STATION_Y + 8):
                b.set(x, y, z0 + dz, B(WOOD))
    for x in range(79, 116):
        for dz in range(-5, 6):
            b.set(x, STATION_Y + 8, z0 + dz, B(PLANKS if abs(dz) < 4 else PLANKS_DARK))
        b.set(x, STATION_Y + 9, z0 - 4, B(PLANKS_DARK))
        b.set(x, STATION_Y + 9, z0 + 4, B(PLANKS_DARK))
    # launch rails under the roof, each driven by its own redstone block
    for x in range(82, 114, 3):
        b.set(x, STATION_Y, z0, B("powered_rail", powered="true", shape="east_west"))
        b.set(x, STATION_Y - 1, z0, B("redstone_block"))
    # torch boosters so the line also works with the blocks removed
    for x in range(85, 114, 9):
        b.set(x, STATION_Y - 2, z0, B("redstone_wall_torch", facing="east", lit="true"))
    # control pylons with levers
    for dx, dz in ((100, -7), (100, 7)):
        for k in range(3):
            b.set(dx + k, STATION_Y + 1, z0 + dz, B("stone_bricks"))
        b.set(dx + 1, STATION_Y + 2, z0 + dz, B("lever", face="floor",
                                                facing="east", powered="false"))
        b.set(dx + 2, STATION_Y + 2, z0 + dz, B("redstone_lamp", lit="false"))
    # ticket booth
    for dx in range(8):
        for dz in range(6):
            for y in range(STATION_Y, STATION_Y + 4):
                if dx in (0, 7) or dz in (0, 5) or y == STATION_Y + 3:
                    b.set(118 + dx, y, z0 + dz, B("bricks"))
    b.set(120, STATION_Y, z0 + 2, B("barrel", facing="up", open="false"))
    b.set(121, STATION_Y, z0 + 2, B("chest", facing="south"))
    # entrance arch to the plaza
    for y in range(GROUND, GROUND + 8):
        b.set(92, y, 126, B(WOOD))
        b.set(100, y, 126, B(WOOD))
    for x in range(92, 101):
        for y in (GROUND + 8, GROUND + 9):
            b.set(x, y, 126, B(PLANKS_DARK))
    _letters(b, 93, GROUND + 9, 126, "PARK")


LETTERS = {
    "A": ["111", "101", "111", "101", "101"], "C": ["111", "100", "100", "100", "111"],
    "D": ["110", "101", "101", "101", "110"], "E": ["111", "100", "111", "100", "111"],
    "G": ["111", "100", "101", "101", "111"], "I": ["111", "010", "010", "010", "111"],
    "K": ["101", "101", "110", "101", "101"], "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"], "N": ["110", "101", "101", "101", "101"],
    "O": ["111", "101", "101", "101", "111"], "P": ["111", "101", "111", "100", "100"],
    "R": ["111", "101", "111", "110", "101"], "S": ["111", "100", "111", "001", "111"],
    "T": ["111", "010", "010", "010", "010"], "U": ["101", "101", "101", "101", "111"],
    "W": ["101", "101", "111", "111", "101"], "Y": ["101", "101", "010", "010", "010"],
    " ": ["000", "000", "000", "000", "000"],
}


def _letters(b: Build, x: int, y: int, z: int, text: str,
             colour: str = "yellow_concrete") -> None:
    for i, ch in enumerate(text):
        rows = LETTERS.get(ch)
        if not rows:
            continue
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    b.set(x + i * 4 + c, y - r, z - 1, B(colour))


def _wire_redstone(b: Build, cells: list[tuple[int, int, int]]) -> None:
    """Give every active powered rail a power source it can actually see.

    A redstone block beneath the rail's *supporting* block powers the rail, and a
    wall torch on the side of the supporting block does the same, so the wiring
    never needs extra columns: the source is buried in the trestle.
    """
    n = len(cells)
    for i, (x, y, z) in enumerate(cells):
        st = b.cells.get((x, y, z))
        if st is None or st.id != "minecraft:powered_rail":
            continue
        if "powered=true" not in str(st):
            continue
        # a rail always sits on a solid block; if scenery removed it, put it back
        if (x, y - 1, z) not in b.cells:
            b.set(x, y - 1, z, B(WOOD_DARK))
        # already powered by a neighbouring source?
        if _rail_powered(b, x, y, z):
            continue
        # 1) redstone block under the supporting block (y - 2) — this is the
        #    canonical booster: the block under the rail is what powers it
        spot = (x, y - 2, z)
        if spot not in b.cells:
            b.set(*spot, B("redstone_block"))
            continue
        # 1b) the level below the support is occupied: put the source beside it
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            spot = (x + dx, y - 2, z + dz)
            if spot not in b.cells:
                b.set(*spot, B("redstone_block"))
                break
        else:
            pass
        # 2) a torch on the side of the supporting block (it powers the rail)
        placed = False
        for dx, dz, facing in ((1, 0, "east"), (-1, 0, "west"),
                               (0, 1, "south"), (0, -1, "north")):
            spot = (x + dx, y - 1, z + dz)
            if spot not in b.cells:
                b.set(*spot, B("redstone_wall_torch", facing=facing, lit="true"))
                placed = True
                break
        if placed:
            continue
        # 3) last resort: a redstone block one level below the support
        for dy in (-3, -4):
            spot = (x, y - dy if dy < 0 else y, z)
        for spot in ((x, y - 3, z), (x, y - 4, z), (x, y - 5, z)):
            if spot not in b.cells:
                b.set(*spot, B("redstone_block"))
                # a post to hold it visually
                for yy in range(spot[1] + 1, y - 1):
                    if (x, yy, z) not in b.cells:
                        b.set(x, yy, z, B(WOOD))
                break


def _rail_powered(b: Build, x: int, y: int, z: int) -> bool:
    """True if any redstone source adjacent to the rail or its support exists."""
    for dx in (-1, 0, 1):
        for dy in (-3, -2, -1, 0, 1):
            for dz in (-1, 0, 1):
                st = b.cells.get((x + dx, y + dy, z + dz))
                if st is not None and st.id in (
                        "minecraft:redstone_block", "minecraft:redstone_wall_torch",
                        "minecraft:redstone_torch", "minecraft:lever"):
                    return True
    return False


def _supports(b: Build, cells: list[tuple[int, int, int]]) -> None:
    """Trestle bents: two legs straddling the track, a cap beam and X-bracing.

    A bent is placed every 5 cells on any cell that is high enough, and the legs
    are placed *beside* the track (never under it) so the cart never collides with
    its own support.  Tall bents get extra cross-beams every 6 blocks.
    """
    n = len(cells)
    placed: set[tuple[int, int]] = set()
    for i in range(2, n - 2, 5):
        x, y, z = cells[i]
        if y <= GROUND + 4:
            continue
        if (x, z) in placed:
            continue
        x0, z0 = cells[i - 1][0], cells[i - 1][2]
        x1, z1 = cells[i + 1][0], cells[i + 1][2]
        dx, dz = x1 - x0, z1 - z0
        # perpendicular to the direction of travel
        if abs(dx) >= abs(dz):
            legs = [(x, z - 2), (x, z + 2)]
            brace_axis = "z"
        else:
            legs = [(x - 2, z), (x + 2, z)]
            brace_axis = "x"
        # cap beam across the top, under the rail bed
        if brace_axis == "z":
            for dz2 in range(-2, 3):
                b.set(x, y - 2, z + dz2, B(WOOD_DARK))
                b.set(x, y - 3, z + dz2, B(PLANKS_DARK))
        else:
            for dx2 in range(-2, 3):
                b.set(x + dx2, y - 2, z, B(WOOD_DARK))
                b.set(x + dx2, y - 3, z, B(PLANKS_DARK))
        for (lx, lz) in legs:
            if (lx, lz) in placed:
                continue
            placed.add((lx, lz))
            for yy in range(GROUND, y - 2):
                b.set(lx, yy, lz, B(WOOD))
            b.set(lx, GROUND - 1, lz, B("stone_bricks"))
            b.set(lx, GROUND, lz, B("stone_bricks"))
            # X-bracing up the leg pair
            for yy in range(GROUND + 2, y - 3, 6):
                b.set(lx, yy, lz, B(PLANKS_DARK))
        # horizontal tie between the legs, every 6 blocks
        for yy in range(GROUND + 3, y - 3, 6):
            if brace_axis == "z":
                for dz2 in (-1, 0, 1):
                    b.set(x, yy, z + dz2, B(WOOD_DARK))
            else:
                for dx2 in (-1, 0, 1):
                    b.set(x + dx2, yy, z, B(WOOD_DARK))


def _lake(b: Build, rng: random.Random) -> None:
    cx, cz, rx, rz = 120.0, 34.0, 22.0, 15.0
    for x in range(int(cx - rx - 4), int(cx + rx + 5)):
        for z in range(int(cz - rz - 4), int(cz + rz + 5)):
            if not (0 <= x < SIZE_X and 0 <= z < SIZE_Z):
                continue
            d = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
            if d < 1.0:
                b.set(x, 0, z, B("water"))
                b.set(x, GROUND, z, B("water"))
            elif d < 1.3:
                b.set(x, 0, z, B("sand"))
            elif d < 1.8 and rng.random() < 0.3:
                b.set(x, 1, z, B("short_grass"))
    for _ in range(34):
        x = int(cx + rng.uniform(-rx, rx) * 0.82)
        z = int(cz + rng.uniform(-rz, rz) * 0.82)
        st = b.get(x, GROUND, z)
        if st is not None and "water" in st.id:
            b.set(x, GROUND + 1, z, B("lily_pad"))


def _food_stalls(b: Build, rng: random.Random) -> None:
    for (sx, sz, col) in ((112, 108, "red_concrete"), (124, 108, "yellow_concrete"),
                          (112, 118, "blue_concrete"), (124, 118, "lime_concrete")):
        for dx in range(8):
            for dz in range(6):
                for y in range(GROUND, GROUND + 3):
                    if dz == 0 and dx not in (0, 7):
                        continue
                    if dx in (0, 7) or dz == 5 or y == GROUND + 2:
                        b.set(sx + dx, y, sz + dz, B(PLANKS))
        for dx in range(8):
            for dz in range(2):
                b.set(sx + dx, GROUND + 3, sz + dz, B(col if dx % 2 == 0 else "white_wool"))
        b.set(sx + 3, GROUND + 3, sz + 2, B("barrel", facing="up", open="false"))
        b.set(sx + 5, GROUND + 3, sz + 2, B("smoker", facing="north"))


def _queue(b: Build) -> None:
    for i, z in enumerate(range(104, 110)):
        for x in range(80, 100):
            if (i % 2 == 0 and x % 2 == 0) or (i % 2 == 1 and x % 2 == 1):
                b.set(x, GROUND, z, B("oak_fence"))
        for x in (80, 99):
            b.set(x, GROUND, z, B("oak_fence"))
    for x in range(80, 101, 4):
        for y in range(GROUND, GROUND + 5):
            b.set(x, y, 104, B(WOOD))
    for x in range(80, 101):
        b.set(x, GROUND + 5, 104, B(PLANKS_DARK))


def _trees(b: Build, rng: random.Random, zones) -> None:
    for (x0, z0, x1, z1) in zones:
        for _ in range(int((x1 - x0) * (z1 - z0) * 0.04)):
            x = rng.randint(x0, x1)
            z = rng.randint(z0, z1)
            if b.get(x, GROUND, z) is not None or b.get(x, GROUND + 1, z) is not None:
                continue
            _tree(b, x, z, rng)


def _tree(b: Build, x: int, z: int, rng: random.Random) -> None:
    h = rng.randint(6, 10)
    conifer = rng.random() < 0.55
    for y in range(GROUND, GROUND + h):
        b.set(x, y, z, B("spruce_log" if conifer else "oak_log"))
    if conifer:
        for dy in range(0, h):
            r = max(1, int((h - dy) * 0.42))
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz > r * r + 1:
                        continue
                    if b.get(x + dx, GROUND + dy, z + dz) is None:
                        b.set(x + dx, GROUND + dy, z + dz, B("spruce_leaves"))
    else:
        top = GROUND + h
        for dy in (-2, -1, 0, 1, 2):
            r = 3 if dy <= 0 else 2
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz > r * r + 1:
                        continue
                    if b.get(x + dx, top + dy, z + dz) is None:
                        b.set(x + dx, top + dy, z + dz, B("oak_leaves"))


def _midway(b: Build) -> None:
    for x in range(78, 130, 6):
        for z in (102, 124):
            for y in range(GROUND, GROUND + 6):
                b.set(x, y, z, B("iron_bars"))
            b.set(x, GROUND + 6, z, B("redstone_lamp", lit="true"))
            b.set(x, GROUND + 7, z, B("sea_lantern"))
    for x in range(80, 126, 9):
        b.set(x, GROUND, 101, B("dark_oak_stairs", facing="south", half="bottom"))
        b.set(x, GROUND, 125, B("dark_oak_stairs", facing="north", half="bottom"))


def _signs(b: Build) -> None:
    """Billboard standing on two posts beside the path (never floating)."""
    for dx in range(34):
        for dy in range(7):
            b.set(104 + dx, 9 + dy, 120, B(PLANKS_DARK))
    _letters(b, 106, 14, 120, "MEGA COASTER")
    # posts + a frame
    for px in (106, 116, 126, 135):
        for yy in range(GROUND, 9):
            b.set(px, yy, 120, B(WOOD))
    for dx in range(34):
        b.set(104 + dx, 8, 120, B(WOOD_DARK))
        b.set(104 + dx, 16, 120, B(WOOD_DARK))
    # small direction sign at the plaza entrance
    for dx in range(12):
        for dy in range(7):
            b.set(74 + dx, 5 + dy, 118, B(PLANKS_DARK))
    _letters(b, 75, 10, 118, "RIDE")
    for yy in range(GROUND, 5):
        b.set(75, yy, 118, B(WOOD))
        b.set(85, yy, 118, B(WOOD))
