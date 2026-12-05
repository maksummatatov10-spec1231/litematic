"""Police Station — two-storey brick precinct with a forecourt and a patrol yard.

Cinematic layout (x → east, z → south, y → up)::

    z≈6    parking lot with patrol cruisers
    z≈18   forecourt: flag poles, planters, notice board, entrance canopy
    z≈26   station: 2 floors, reception, duty desk, cells, briefing room
    z≈44   rear yard: garage, kennel, training dummy, tennis-court style fence

The isometric preview camera sits at the +X/+Z corner, so the façade faces +Z.
"""
from __future__ import annotations

import random

from .blocks import B
from .voxel import Build

SIZE = 84

BX0, BX1 = 16, 60          # station footprint
BZ0, BZ1 = 28, 52
F1, F2, ROOF = 1, 6, 11
FRONT = BZ1               # façade plane (towards camera)

PARK_Z0, PARK_Z1 = 4, 16
YARD_Z0, YARD_Z1 = 58, 72


def build_police(seed: int = 41) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 32, SIZE)
    b.name = "Police Station"
    b.description = (
        "A two-storey brick police precinct: glass entrance with a canopy, reception "
        "and duty desk, briefing room, four holding cells with barred doors, a parapet "
        "roof with HVAC and a helipad marking, a forecourt with flag poles and "
        "planters, a patrol car park, and a rear yard with a garage, kennels and a "
        "training area. Minecraft 26.3 / data version 5023."
    )
    _ground(b, rng)
    _roads(b)
    _shell(b, rng)
    _interior(b, rng)
    _roof(b, rng)
    _forecourt(b, rng)
    _parking(b, rng)
    _yard(b, rng)
    _props(b, rng)
    return b


# --------------------------------------------------------------------------- ground
def _ground(b: Build, rng: random.Random) -> None:
    for x in range(SIZE):
        for z in range(SIZE):
            b.set(x, 0, z, B(rng.choices(
                ["grass_block", "grass_block", "moss_block", "coarse_dirt"],
                weights=[76, 12, 7, 5])[0]))


def _roads(b: Build) -> None:
    # asphalt forecourt strip in front of the station
    for x in range(6, SIZE - 6):
        for z in range(PARK_Z0, BZ0 - 2):
            b.set(x, 1, z, B("gray_concrete"))
    # kerbs
    for x in range(6, SIZE - 6):
        b.set(x, 2, PARK_Z0 - 1, B("light_gray_concrete"))
        b.set(x, 2, BZ0 - 3, B("light_gray_concrete"))
    # white parking separators
    for x in range(10, SIZE - 10, 5):
        for z in range(PARK_Z0 + 1, PARK_Z0 + 9):
            b.set(x, 2, z, B("white_concrete"))
    # lane arrows
    for x in range(20, SIZE - 20, 12):
        b.set(x, 3, PARK_Z0 + 9, B("white_concrete"))
        b.set(x + 1, 3, PARK_Z0 + 9, B("white_concrete"))


# --------------------------------------------------------------------------- shell
def _shell(b: Build, rng: random.Random) -> None:
    """Two storeys of brick with a stone plinth and a stone cornice."""
    for y in range(F1, ROOF + 1):
        for x in range(BX0, BX1 + 1):
            for z in range(BZ0, BZ1 + 1):
                edge = x in (BX0, BX1) or z in (BZ0, BZ1)
                if not edge:
                    continue
                if y == F1:
                    block = "chiseled_stone_bricks"
                elif y in (F2 - 1, ROOF):
                    block = "smooth_stone"
                else:
                    block = rng.choices(
                        ["bricks", "bricks", "bricks", "stone_bricks", "mud_bricks"
                         if False else "polished_granite"],
                        weights=[62, 12, 10, 10, 6])[0]
                b.set(x, y, z, B(block))

    # recessed entrance: 8-wide glass front with a stone frame
    ex0, ex1 = BX0 + 18, BX0 + 25
    for x in range(ex0 - 1, ex1 + 2):
        for y in range(F1, F2 + 4):
            b.set(x, y, FRONT, B("smooth_stone"))
    for x in range(ex0, ex1 + 1):
        for y in range(F1, F2 + 3):
            b.set(x, y, FRONT, B("glass" if y < F2 + 2 else "smooth_stone"))
    for y in range(F1, F2 + 3):
        b.set(ex0 - 1, y, FRONT, B("chiseled_stone_bricks"))
        b.set(ex1 + 1, y, FRONT, B("chiseled_stone_bricks"))
    # double doors
    for x in range(ex0 + 2, ex1 - 1):
        for y in range(F1, F1 + 3):
            b.set(x, y, FRONT, B("glass"))
    b.set(ex0 + 3, F1, FRONT, B("iron_door", facing="south", half="lower"))
    b.set(ex0 + 4, F1, FRONT, B("iron_door", facing="south", half="lower"))

    # windows: ground floor (barred) and first floor (open)
    for x in range(BX0 + 3, BX1 - 2, 6):
        if ex0 - 2 <= x <= ex1 + 1:
            continue
        for y in (F1 + 2, F1 + 3):
            b.set(x, y, FRONT, B("light_gray_stained_glass"))
            b.set(x, y, BZ0, B("light_gray_stained_glass"))
        b.set(x, F1 + 1, FRONT, B("iron_bars"))     # security bars
        for y in (F2 + 1, F2 + 2):
            b.set(x, y, FRONT, B("glass"))
            b.set(x, y, BZ0, B("glass"))
    # side windows
    for z in range(BZ0 + 3, BZ1 - 2, 5):
        for y in (F1 + 2, F1 + 3, F2 + 1, F2 + 2):
            b.set(BX0, y, z, B("light_gray_stained_glass"))
            b.set(BX1, y, z, B("light_gray_stained_glass"))

    # floor slabs
    for x in range(BX0, BX1 + 1):
        for z in range(BZ0, BZ1 + 1):
            b.set(x, F1 - 1, z, B("polished_andesite"))
            b.set(x, F2 - 1, z, B("smooth_stone"))
    # interior partition wall between reception and cell block
    for z in range(BZ0, BZ0 + 16):
        for y in range(F1, F2 - 1):
            b.set(BX0 + 16, y, z, B("polished_andesite"))

    # blue civic band across the façade just under the first-floor windows
    for x in range(BX0 + 1, BX1):
        if not (ex0 - 1 <= x <= ex1 + 1):
            b.set(x, F2, FRONT, B("blue_concrete"))

    # a thin blue cornice line tying the façade together
    for x in range(BX0, BX1 + 1):
        if b.get(x, ROOF, FRONT) is not None:
            b.set(x, ROOF, FRONT, B("blue_concrete"))

    # entrance canopy
    for x in range(ex0 - 3, ex1 + 4):
        for z in range(FRONT + 1, FRONT + 5):
            b.set(x, F2 + 4, z, B("smooth_stone"))
    for x in (ex0 - 2, ex1 + 2):
        for y in range(F1, F2 + 4):
            b.set(x, y, FRONT + 4, B("polished_granite"))
    # steps
    for x in range(ex0 - 2, ex1 + 3):
        for z in range(FRONT + 1, FRONT + 4):
            b.set(x, 1, z, B("smooth_stone"))
    b.set(ex0 + 3, 2, FRONT + 1, B("smooth_stone_slab"))
    b.set(ex0 + 4, 2, FRONT + 1, B("smooth_stone_slab"))


LETTERS = {
    "P": ["111", "101", "111", "100", "100"],
    "O": ["111", "101", "101", "101", "111"],
    "L": ["100", "100", "100", "100", "111"],
    "I": ["111", "010", "010", "010", "111"],
    "C": ["111", "100", "100", "100", "111"],
    "E": ["111", "100", "111", "100", "111"],
}


def _letter(b: Build, ch: str, x: int, y: int, z: int,
            colour: str = "blue_concrete", max_h: int = 7) -> None:
    """Stamp a 5-wide letter; ``max_h`` crops the glyph to fit a plaque."""
    rows = LETTERS.get(ch)
    if not rows:
        return
    rows = rows[-max_h:]
    for r, row in enumerate(rows):
        for c, bit in enumerate(row):
            if bit == "1":
                b.set(x + c, y + (len(rows) - 1 - r), z, B(colour))


# --------------------------------------------------------------------------- interior
def _interior(b: Build, rng: random.Random) -> None:
    # reception counter + seating
    for x in range(BX0 + 3, BX0 + 14):
        b.set(x, F1, BZ0 + 8, B("dark_oak_planks"))
        b.set(x, F1 + 1, BZ0 + 8, B("dark_oak_slab"))
    for x in range(BX0 + 4, BX0 + 13, 3):
        b.set(x, F1, BZ0 + 4, B("light_gray_bed"))
        b.set(x, F1 + 1, BZ0 + 4, B("light_gray_bed"))
    # notice boards + evidence lockers on the back wall
    for x in range(BX0 + 3, BX0 + 14, 4):
        b.set(x, F1 + 2, BZ0, B("white_concrete"))
        b.set(x + 1, F1 + 2, BZ0, B("blue_concrete"))
    # cells: four boxes in the east wing with barred fronts
    for i, cz in enumerate(range(BZ0 + 3, BZ0 + 16, 4)):
        for dz in range(0, 3):
            for y in range(F1, F1 + 4):
                b.set(BX1 - 1, y, cz + dz, B("iron_bars"))
        b.set(BX1 - 1, F2 - 2, cz, B("polished_andesite"))
        b.set(BX1 - 1, F2 - 2, cz + 1, B("polished_andesite"))
        # bunk + toilet in each cell
        b.set(BX1 - 4, F1, cz, B("light_gray_bed"))
        b.set(BX1 - 4, F1 + 1, cz, B("light_gray_bed"))
        b.set(BX1 - 3, F1, cz + 2, B("cauldron"))
        b.set(BX1 - 2, F2 - 1, cz, B("sea_lantern"))
    # partitions between cells
    for cz in range(BZ0 + 3, BZ0 + 16, 4):
        for dz in range(0, 4):
            for y in range(F1, F2 - 1):
                b.set(BX0 + 20, y, cz + dz, B("polished_andesite"))
    # briefing room upstairs: table, chairs, projection screen
    for x in range(BX0 + 4, BX0 + 20):
        b.set(x, F2, BZ0 + 12, B("dark_oak_planks"))
        b.set(x, F2 + 1, BZ0 + 12, B("dark_oak_slab"))
    for x in range(BX0 + 5, BX0 + 19, 3):
        for dz in (-1, 1):
            b.set(x, F2, BZ0 + 12 + dz, B("dark_oak_stairs", facing="north", half="bottom"))
    for dx in range(10):
        for dy in range(4):
            b.set(BX0 + 26 + dx, F2 + 1 + dy, BZ0, B("white_concrete"))
    # open-plan desks upstairs + lockers
    for x in range(BX0 + 4, BX0 + 30, 6):
        b.set(x, F2, BZ0 + 4, B("smooth_quartz"))
        b.set(x, F2 + 1, BZ0 + 4, B("quartz_slab"))
        b.set(x, F2, BZ0 + 4, B("black_concrete"))
    # stairwell between floors
    for i in range(0, 6):
        b.set(BX0 + 2, F1 + i, BZ0 + 18 + i, B("smooth_stone_slab"))
    # ceiling lights
    for x in range(BX0 + 4, BX1 - 2, 8):
        for z in range(BZ0 + 4, BZ1 - 3, 8):
            b.set(x, F2 - 2, z, B("sea_lantern"))


# --------------------------------------------------------------------------- roof
def _roof(b: Build, rng: random.Random) -> None:
    """Flat roof with a crenellated parapet, helipad, HVAC, solar array and mast."""
    roof_front = BZ1
    # tar roof with a lighter inlay grid so it is not a dead slab
    for x in range(BX0, BX1 + 1):
        for z in range(BZ0, roof_front + 1):
            b.set(x, ROOF + 1, z, B("gray_concrete"))
    for x in range(BX0 + 2, BX1 - 1, 6):
        for z in range(BZ0 + 2, roof_front - 1, 6):
            b.set(x, ROOF + 1, z, B("light_gray_concrete"))
    # parapet with merlons
    for x in range(BX0, BX1 + 1):
        b.set(x, ROOF + 2, BZ0, B("stone_brick_wall"))
        b.set(x, ROOF + 2, roof_front, B("stone_brick_wall"))
        if x % 2 == 0:
            b.set(x, ROOF + 3, BZ0, B("stone_brick_wall"))
            b.set(x, ROOF + 3, roof_front, B("stone_brick_wall"))
    for z in range(BZ0, roof_front + 1):
        b.set(BX0, ROOF + 2, z, B("stone_brick_wall"))
        b.set(BX1, ROOF + 2, z, B("stone_brick_wall"))
        if z % 2 == 0:
            b.set(BX0, ROOF + 3, z, B("stone_brick_wall"))
            b.set(BX1, ROOF + 3, z, B("stone_brick_wall"))
    # HVAC units + solar
    for x in range(BX0 + 5, BX1 - 6, 11):
        for z in range(BZ0 + 4, roof_front - 3, 9):
            b.set(x, ROOF + 2, z, B("light_gray_concrete"))
            b.set(x + 1, ROOF + 2, z, B("light_gray_concrete"))
            b.set(x, ROOF + 3, z, B("iron_bars"))
    # helipad marking on the west half
    hx, hz = BX0 + 10, BZ0 + 8
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            if max(abs(dx), abs(dz)) == 4:
                b.set(hx + dx, ROOF + 2, hz + dz, B("yellow_concrete"))
    for dy in range(-2, 3):
        b.set(hx - 1, ROOF + 2, hz + dy, B("white_concrete"))
        b.set(hx + 1, ROOF + 2, hz + dy, B("white_concrete"))
    for dx in (-1, 0, 1):
        b.set(hx + dx, ROOF + 2, hz, B("white_concrete"))
    # roof mast with the radio antenna and a beacon
    mx, mz = BX1 - 4, BZ0 + 4
    for y in range(ROOF + 2, ROOF + 9):
        b.set(mx, y, mz, B("iron_bars"))
    b.set(mx, ROOF + 9, mz, B("end_rod"))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.set(mx + dx, ROOF + 5, mz + dz, B("iron_bars"))


# --------------------------------------------------------------------------- forecourt
def _forecourt(b: Build, rng: random.Random) -> None:
    cx = BX0 + 21
    # flag poles
    for i, (col, dx) in enumerate((("blue_concrete", -8), ("white_concrete", 0), ("red_concrete", 8))):
        px = cx + dx
        for y in range(1, 13):
            b.set(px, y, FRONT + 7, B("iron_bars"))
        for dy in range(2):
            for dz in range(3):
                b.set(px + 1 + dz, 12 - dy, FRONT + 7, B(col))
    # planters
    for px in (BX0 + 4, BX1 - 6):
        for dx in range(4):
            for dz in range(2):
                b.set(px + dx, 1, FRONT + 3 + dz, B("bricks"))
        for dx in range(1, 3):
            for dz in range(2):
                b.set(px + dx, 2, FRONT + 3 + dz, B("grass_block"))
                b.set(px + dx, 3, FRONT + 3 + dz, B("azalea_leaves"))
    # notice board
    nx = BX0 + 8
    for y in range(1, 5):
        b.set(nx, y, FRONT + 6, B("dark_oak_fence"))
        b.set(nx + 4, y, FRONT + 6, B("dark_oak_fence"))
    for y in range(3, 5):
        for dx in range(1, 4):
            b.set(nx + dx, y, FRONT + 6, B("white_concrete"))
    # bollards along the walkway
    for x in range(BX0 + 14, BX1 - 12, 4):
        b.set(x, 1, FRONT + 2, B("stone_brick_wall"))
        b.set(x, 2, FRONT + 2, B("stone_brick_wall"))
    # walkway paving
    for x in range(cx - 10, cx + 11):
        for z in range(FRONT + 1, FRONT + 10):
            b.set(x, 1, z, B("smooth_stone_slab"))

    # --- rooftop POLICE sign: letters set INTO a wall (flat, high contrast) ---
    bx0 = BX0 + 15
    panel_w, panel_h = 25, 8
    sign_z = FRONT - 1                       # one block back, inside the parapet
    for dx in range(0, panel_w):
        for dy in range(0, panel_h):
            b.set(bx0 + dx, ROOF + 2 + dy, sign_z, B("white_concrete"))
    # letters cut into the panel plane in blue
    for i, letter in enumerate("POLICE"):
        _letter(b, letter, bx0 + 2 + i * 4, ROOF + 3, sign_z, colour="blue_concrete")
    # blue frame around the panel
    for dx in range(-1, panel_w + 1):
        b.set(bx0 + dx, ROOF + 1, sign_z, B("blue_concrete"))
        b.set(bx0 + dx, ROOF + 2 + panel_h, sign_z, B("blue_concrete"))
    for dx in (-1, panel_w):
        for dy in range(0, panel_h + 1):
            b.set(bx0 + dx, ROOF + 1 + dy, sign_z, B("blue_concrete"))
    # a small blue beacon on either end of the sign
    for dx in (0, panel_w - 1):
        b.set(bx0 + dx, ROOF + 2 + panel_h + 1, sign_z, B("sea_lantern"))

    # bollards along the walkway
    for x in range(BX0 + 14, BX1 - 12, 4):
        b.set(x, 1, FRONT + 2, B("stone_brick_wall"))
        b.set(x, 2, FRONT + 2, B("stone_brick_wall"))
    # walkway paving
    for x in range(cx - 10, cx + 11):
        for z in range(FRONT + 1, FRONT + 10):
            b.set(x, 1, z, B("smooth_stone_slab"))

    # --- rooftop POLICE billboard over the entrance ------------------------
    # White panel on the parapet, blue 3x5 letters one block in front of it.
    bx0 = BX0 + 15
    panel_w, panel_h = 25, 7
    for dx in range(0, panel_w):
        for dy in range(0, panel_h):
            b.set(bx0 + dx, ROOF + 3 + dy, FRONT, B("white_concrete"))
    # single-block blue frame
    for dx in range(-1, panel_w + 1):
        b.set(bx0 + dx, ROOF + 2, FRONT, B("blue_concrete"))
        b.set(bx0 + dx, ROOF + 3 + panel_h, FRONT, B("blue_concrete"))
    for dx in (-1, panel_w):
        for dy in range(0, panel_h + 1):
            b.set(bx0 + dx, ROOF + 2 + dy, FRONT, B("blue_concrete"))
    # letters, 3 wide with a 1-block gap
    for i, letter in enumerate("POLICE"):
        _letter(b, letter, bx0 + 2 + i * 4, ROOF + 4, FRONT + 1, colour="blue_concrete")
    # struts down to the roof
    for dx in (2, 12, 22):
        for dy in range(1, 3):
            b.set(bx0 + dx, ROOF + 2 - dy, FRONT, B("iron_bars"))

    # bollards along the walkway
    for x in range(BX0 + 14, BX1 - 12, 4):
        b.set(x, 1, FRONT + 2, B("stone_brick_wall"))
        b.set(x, 2, FRONT + 2, B("stone_brick_wall"))
    # walkway paving
    for x in range(cx - 10, cx + 11):
        for z in range(FRONT + 1, FRONT + 10):
            b.set(x, 1, z, B("smooth_stone_slab"))

    # --- rooftop POLICE billboard over the entrance ------------------------
    # Panel on the parapet, letters one block in FRONT of it (i.e. on +Z) so the
    # isometric camera reads them.
    bx0 = BX0 + 13
    for dx in range(0, 30):
        for dy in range(0, 8):
            b.set(bx0 + dx, ROOF + 3 + dy, FRONT, B("white_concrete"))
    # blue frame
    for dx in range(-1, 31):
        b.set(bx0 + dx, ROOF + 2, FRONT, B("blue_concrete"))
        b.set(bx0 + dx, ROOF + 11, FRONT, B("blue_concrete"))
    for dx in (-1, 30):
        for dy in range(0, 12):
            b.set(bx0 + dx, ROOF + 2 + dy, FRONT, B("blue_concrete"))
    # letters on the camera-facing side
    for i, letter in enumerate("POLICE"):
        _letter(b, letter, bx0 + 2 + i * 5, ROOF + 3, FRONT + 1, colour="blue_concrete", max_h=7)
    # support struts down to the roof
    for dx in (2, 14, 27):
        for dy in range(1, 3):
            b.set(bx0 + dx, ROOF + 2 - dy, FRONT, B("iron_bars"))

    # bollards along the walkway
    for x in range(BX0 + 14, BX1 - 12, 4):
        b.set(x, 1, FRONT + 2, B("stone_brick_wall"))
        b.set(x, 2, FRONT + 2, B("stone_brick_wall"))
    # walkway paving
    for x in range(cx - 10, cx + 11):
        for z in range(FRONT + 1, FRONT + 10):
            b.set(x, 1, z, B("smooth_stone_slab"))

    # --- rooftop POLICE billboard over the entrance ------------------------
    bx0 = BX0 + 13
    # white panel, 30 wide x 8 tall, standing on the parapet
    for dx in range(0, 30):
        for dy in range(0, 8):
            b.set(bx0 + dx, ROOF + 3 + dy, FRONT, B("white_concrete"))
    # blue frame
    for dx in range(-1, 31):
        b.set(bx0 + dx, ROOF + 2, FRONT, B("blue_concrete"))
        b.set(bx0 + dx, ROOF + 11, FRONT, B("blue_concrete"))
    for dx in (-1, 30):
        for dy in range(0, 12):
            b.set(bx0 + dx, ROOF + 2 + dy, FRONT, B("blue_concrete"))
    # letters
    for i, letter in enumerate("POLICE"):
        _letter(b, letter, bx0 + 1 + i * 5, ROOF + 3, FRONT - 1, colour="blue_concrete", max_h=7)
    # support struts down to the roof
    for dx in (2, 14, 27):
        for dy in range(0, 3):
            b.set(bx0 + dx, ROOF + 2 - dy, FRONT - 1, B("iron_bars"))

    # bollards along the walkway
    for x in range(BX0 + 14, BX1 - 12, 4):
        b.set(x, 1, FRONT + 2, B("stone_brick_wall"))
        b.set(x, 2, FRONT + 2, B("stone_brick_wall"))
    # walkway paving
    for x in range(cx - 10, cx + 11):
        for z in range(FRONT + 1, FRONT + 10):
            b.set(x, 1, z, B("smooth_stone_slab"))

    # --- freestanding POLICE monument sign beside the walkway --------------
    sx, sz = BX0 - 10, FRONT + 8
    # stone plinth
    for dx in range(-1, 30):
        for dz in range(-1, 2):
            b.set(sx + dx, 1, sz + dz, B("chiseled_stone_bricks"))
    # sign body: white panel 30 wide x 9 tall, double-sided letters
    for dx in range(0, 30):
        for dy in range(2, 11):
            b.set(sx + dx, dy, sz, B("white_concrete"))
    # blue lettering on both faces
    for face_dz, axis in ((-1, sz - 1), (1, sz + 1)):
        for i, letter in enumerate("POLICE"):
            _letter(b, letter, sx + 1 + i * 5, 3, axis, colour="blue_concrete", max_h=7)
    # blue caps on the sign body
    for dx in range(0, 30):
        b.set(sx + dx, 11, sz, B("blue_concrete"))
        b.set(sx + dx, 2, sz, B("blue_concrete"))
    # two small floodlights aimed at the sign
    for dx in (0, 29):
        for dy in range(1, 12):
            b.set(sx + dx, dy, sz - 2, B("iron_bars"))
        b.set(sx + dx, 12, sz - 2, B("sea_lantern"))


# --------------------------------------------------------------------------- parking
def _parking(b: Build, rng: random.Random) -> None:
    colours = ["white_concrete", "blue_concrete", "black_concrete", "light_gray_concrete"]
    # patrol cruisers: white with blue stripe + light bar
    for i, px in enumerate(range(16, SIZE - 18, 10)):
        pz = PARK_Z0 + 3
        base = "white_concrete"
        stripe = "blue_concrete"
        for dx in range(4):
            for dz in range(2):
                b.set(px + dx, 2, pz + dz, B(base))
                b.set(px + dx, 3, pz + dz, B(stripe if dz == 0 else base))
        for dx in (0, 3):
            for dz in (0, 1):
                b.set(px + dx, 2, pz + dz, B("black_concrete"))
        # light bar
        b.set(px + 1, 4, pz, B("red_concrete"))
        b.set(px + 2, 4, pz, B("blue_concrete"))
        b.set(px + 1, 4, pz + 1, B("red_concrete"))
        b.set(px + 2, 4, pz + 1, B("blue_concrete"))
        # windshield
        b.set(px + 1, 3, pz + 1, B("glass"))
        b.set(px + 2, 3, pz + 1, B("glass"))
        # civilian car in the next bay
        if i % 2 == 0:
            col = colours[i % len(colours)]
            b.set(px + 6, 2, pz + 3, B(col))
            b.set(px + 7, 2, pz + 3, B(col))
            b.set(px + 6, 3, pz + 3, B("glass"))
            b.set(px + 7, 3, pz + 3, B("glass"))
    # parking signs
    for x in range(12, SIZE - 12, 15):
        for y in range(1, 5):
            b.set(x, y, PARK_Z0 + 10, B("iron_bars"))
        b.set(x, 5, PARK_Z0 + 10, B("blue_concrete"))


# --------------------------------------------------------------------------- yard
def _yard(b: Build, rng: random.Random) -> None:
    # yard surface
    for x in range(8, SIZE - 8):
        for z in range(YARD_Z0, YARD_Z1 + 1):
            b.set(x, 1, z, B("smooth_stone"))
    # perimeter fence
    for x in range(8, SIZE - 8):
        for y in range(2, 5):
            b.set(x, y, YARD_Z1 + 1, B("iron_bars"))
    for z in range(YARD_Z0, YARD_Z1 + 2):
        for y in range(2, 5):
            b.set(8, y, z, B("iron_bars"))
            b.set(SIZE - 9, y, z, B("iron_bars"))
    # garage: open-fronted, with a roller door and two bays
    gx0, gx1 = BX0 + 2, BX0 + 24
    gz0, gz1 = YARD_Z0 + 3, YARD_Z0 + 13
    # brick walls with a stone base
    for y in range(1, 8):
        for x in range(gx0, gx1 + 1):
            block = "chiseled_stone_bricks" if y == 1 else "bricks"
            b.set(x, y, gz0, B(block))
            b.set(x, y, gz1, B(block))
    for z in range(gz0, gz1 + 1):
        for y in range(1, 8):
            block = "chiseled_stone_bricks" if y == 1 else "bricks"
            b.set(gx0, y, z, B(block))
            b.set(gx1, y, z, B(block))
    # flat roof with a parapet
    for x in range(gx0, gx1 + 1):
        for z in range(gz0, gz1 + 1):
            b.set(x, 8, z, B("light_gray_concrete"))
    for x in range(gx0, gx1 + 1):
        b.set(x, 9, gz0, B("stone_brick_wall"))
        b.set(x, 9, gz1, B("stone_brick_wall"))
    for z in range(gz0, gz1 + 1):
        b.set(gx0, 9, z, B("stone_brick_wall"))
        b.set(gx1, 9, z, B("stone_brick_wall"))
    # two roller doors on the yard-facing (+Z) side, with glass clerestories above
    for dx0 in (4, 14):
        for dx in range(dx0, dx0 + 6):
            for y in range(1, 6):
                b.set(gx0 + dx, y, gz1, B("iron_block"))
        for dx in range(dx0, dx0 + 6):
            b.set(gx0 + dx, 6, gz1, B("glass"))
        # yellow hazard frame
        for dy in range(1, 7):
            b.set(gx0 + dx0 - 1, dy, gz1, B("yellow_concrete"))
            b.set(gx0 + dx0 + 6, dy, gz1, B("yellow_concrete"))
    # a patrol car parked inside
    for dx in range(4, 9):
        for dz in range(2, 4):
            b.set(gx0 + dx, 1, gz0 + dz, B("white_concrete"))
            b.set(gx0 + dx, 2, gz0 + dz, B("blue_concrete" if dz == 2 else "white_concrete"))
    b.set(gx0 + 6, 3, gz0 + 2, B("glass"))
    b.set(gx0 + 7, 3, gz0 + 2, B("glass"))
    b.set(gx0 + 5, 3, gz0 + 2, B("red_concrete"))
    b.set(gx0 + 8, 3, gz0 + 2, B("blue_concrete"))
    # kennels
    for i, kx in enumerate(range(BX1 + 4, SIZE - 14, 8)):
        for dx in range(5):
            for dz in range(4):
                for y in range(1, 4):
                    edge = dx in (0, 4) or dz in (0, 3) or y == 3
                    if edge:
                        b.set(kx + dx, y, YARD_Z0 + dz, B("bricks"))
        b.set(kx + 2, 1, YARD_Z0 + 2, B("oak_fence"))
        b.set(kx + 2, 2, YARD_Z0 + 2, B("oak_fence"))
    # training area: obstacle hurdles and a dummy
    for x in range(18, 50, 8):
        for y in (2, 3):
            b.set(x, y, YARD_Z1 - 6, B("stripped_oak_log"))
    dummy_x = 54
    for y in range(1, 6):
        b.set(dummy_x, y, YARD_Z1 - 6, B("stripped_oak_log"))
    b.set(dummy_x + 1, 5, YARD_Z1 - 6, B("white_wool"))
    b.set(dummy_x - 1, 5, YARD_Z1 - 6, B("white_wool"))
    b.set(dummy_x, 6, YARD_Z1 - 6, B("white_concrete"))
    # yard lights
    for x in range(12, SIZE - 12, 14):
        for y in range(2, 7):
            b.set(x, y, YARD_Z0 + 12, B("iron_bars"))
        b.set(x, 7, YARD_Z0 + 12, B("sea_lantern"))


# --------------------------------------------------------------------------- props
def _props(b: Build, rng: random.Random) -> None:
    # trees around the plot
    for _ in range(50):
        x = rng.choice([rng.randint(2, 11), rng.randint(SIZE - 12, SIZE - 3)])
        z = rng.randint(2, SIZE - 4)
        if b.get(x, 1, z) is None and b.get(x, 0, z) is not None:
            _tree(b, x, z, rng)
    for _ in range(22):
        x = rng.randint(6, SIZE - 7)
        z = rng.randint(YARD_Z1 + 2, SIZE - 3)
        if 28 <= x <= 50:
            continue
        if b.get(x, 1, z) is None and b.get(x, 0, z) is not None:
            _tree(b, x, z, rng)
    # street lamps along the kerb
    for x in range(10, SIZE - 10, 16):
        for y in range(1, 8):
            b.set(x, y, PARK_Z0 - 2, B("iron_bars"))
        b.set(x, 8, PARK_Z0 - 2, B("sea_lantern"))
        b.set(x, 8, PARK_Z0 - 3, B("sea_lantern"))
    # hedge line along the west boundary
    for z in range(BZ0 - 4, SIZE - 6):
        b.set(4, 1, z, B("oak_leaves"))
        b.set(5, 1, z, B("oak_leaves"))
        if z % 3 == 0:
            b.set(4, 2, z, B("oak_leaves"))


def _tree(b: Build, x: int, z: int, rng: random.Random) -> None:
    h = rng.randint(4, 6)
    for y in range(1, h + 1):
        b.set(x, y, z, B("spruce_log"))
    for dy in range(h - 2, h + 2):
        r = 2 if dy < h + 1 else 1
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) == r and abs(dz) == r:
                    continue
                if b.get(x + dx, dy, z + dz) is None:
                    b.set(x + dx, dy, z + dz, B("spruce_leaves"))
