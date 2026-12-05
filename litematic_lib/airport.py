"""Regional Airport — terminal building, two airliners, apron, runway and taxiway.

Layout (x → east, z → south, y → up)::

    z≈8    runway 09/27 with threshold markings and edge lights
    z≈24   parallel taxiway
    z≈32   apron with two parked airliners and stand markings
    z≈52   glass terminal (cut-away roof so the hall is visible)
    z≈68   car park and access road

The isometric camera looks from the (-X, -Z) corner, so the terminal sits at the
far (+Z) side and the aircraft stand in front of it, unobstructed.
"""
from __future__ import annotations

import math
import random

from .blocks import B
from .voxel import Build

SIZE = 88

RUNWAY_Z0, RUNWAY_Z1 = 60, 72
TAXI_Z0, TAXI_Z1 = 52, 55
APRON_Z0, APRON_Z1 = 33, 47

TERM_Z0, TERM_Z1 = 15, 29
TERM_X0, TERM_X1 = 16, 94
TERM_H = 10

ROAD_Z0, ROAD_Z1 = 3, 9


# --------------------------------------------------------------------------- entry
def build_airport(seed: int = 31) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 44, SIZE)
    b.name = "Regional Airport"
    b.description = (
        "A regional airport with a 100-block runway (threshold bars, runway numbers, "
        "edge and approach lights), a parallel taxiway, an apron with two parked "
        "airliners on stand markings, a glazed terminal with check-in desks and jet "
        "bridges, a control tower, a car park, a fuel farm and a fire truck. "
        "Minecraft 26.3 / data version 5023."
    )
    _grass(b, rng)
    _runway(b)
    _taxiway(b)
    _apron(b)
    _terminal(b, rng)
    _tower(b)
    _aircraft(b, x=40, z=40, livery="blue")
    _aircraft(b, x=78, z=40, livery="red")
    _car_park(b, rng)
    _perimeter(b, rng)
    _props(b, rng)
    return b


# --------------------------------------------------------------------------- ground
def _grass(b: Build, rng: random.Random) -> None:
    for x in range(SIZE):
        for z in range(SIZE):
            b.set(x, 0, z, B(rng.choices(
                ["grass_block", "grass_block", "grass_block", "moss_block"],
                weights=[74, 12, 9, 5])[0]))


def _runway(b: Build) -> None:
    """09/27 runway: asphalt, dashed centreline, threshold bars, numbers, lights."""
    for x in range(4, SIZE - 4):
        for z in range(RUNWAY_Z0, RUNWAY_Z1 + 1):
            edge = z in (RUNWAY_Z0, RUNWAY_Z1)
            b.set(x, 1, z, B("light_gray_concrete" if edge else "gray_concrete"))
    for x in range(2, SIZE - 2):
        b.set(x, 1, RUNWAY_Z0 - 1, B("smooth_stone"))
        b.set(x, 1, RUNWAY_Z1 + 1, B("smooth_stone"))

    mid = (RUNWAY_Z0 + RUNWAY_Z1) // 2
    for x in range(10, SIZE - 10):
        if (x // 6) % 2 == 0:
            for dz in (-1, 0, 1):
                b.set(x, 2, mid + dz, B("white_concrete"))

    # threshold piano keys
    for end_x, direction in ((7, 1), (SIZE - 8, -1)):
        for i in range(9):
            z = RUNWAY_Z0 + 2 + i
            b.set(end_x, 2, z, B("white_concrete"))
            b.set(end_x + direction, 2, z, B("white_concrete"))
    # touchdown zone markers
    for base in (18, 27, SIZE - 20, SIZE - 29):
        for dz in (-3, 3):
            for i in range(4):
                b.set(base + i, 2, mid + dz, B("white_concrete"))

    # runway designators
    _glyph(b, "0", x=13, z=mid - 2)
    _glyph(b, "9", x=18, z=mid - 2)
    _glyph(b, "2", x=SIZE - 22, z=mid - 2)
    _glyph(b, "7", x=SIZE - 17, z=mid - 2)

    # edge lights + approach lights
    for x in range(4, SIZE - 4, 5):
        b.set(x, 2, RUNWAY_Z0 - 1, B("sea_lantern"))
        b.set(x, 2, RUNWAY_Z1 + 1, B("sea_lantern"))
    for i in range(1, 7):
        for x in range(10, SIZE - 10, 4):
            b.set(x, 2, RUNWAY_Z0 - 1 - i, B("end_rod"))
        if i < 4:
            for x in range(20, SIZE - 20, 8):
                b.set(x, 3, RUNWAY_Z0 - 1 - i, B("sea_lantern"))


FONT = {
    "0": ["111", "101", "101", "101", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "9": ["111", "101", "111", "001", "111"],
}


def _glyph(b: Build, char: str, x: int, z: int, scale: int = 1) -> None:
    rows = FONT.get(char)
    if not rows:
        return
    for row_i, row in enumerate(rows):
        for col_i, ch in enumerate(row):
            if ch == "1":
                for sx in range(scale):
                    for sz in range(scale):
                        b.set(x + col_i * scale + sx, 2, z + row_i * scale + sz, B("white_concrete"))


def _taxiway(b: Build) -> None:
    for x in range(4, SIZE - 4):
        for z in range(TAXI_Z0, TAXI_Z1 + 1):
            b.set(x, 1, z, B("gray_concrete"))
    for x in range(8, SIZE - 8, 4):
        b.set(x, 2, TAXI_Z0 + 1, B("yellow_concrete"))
        b.set(x, 2, TAXI_Z1 - 1, B("yellow_concrete"))
    # connectors between runway / taxiway / apron
    for zc in (RUNWAY_Z0 - 1, TAXI_Z0 - 1, APRON_Z1 + 1):
        for x in (32, 33, 34, 70, 71, 72):
            b.set(x, 1, zc, B("gray_concrete"))
    # hold-short bars
    for z in range(TAXI_Z0, TAXI_Z1 + 1):
        b.set(31, 2, z, B("yellow_concrete"))
        b.set(69, 2, z, B("yellow_concrete"))


def _apron(b: Build) -> None:
    for x in range(6, SIZE - 6):
        for z in range(APRON_Z0, APRON_Z1 + 1):
            b.set(x, 1, z, B("light_gray_concrete"))
    # stand boxes
    for cx in (40, 78):
        for dz in (-5, 6):
            for x in range(cx - 16, cx + 17, 3):
                b.set(x, 2, 40 + dz, B("yellow_concrete"))
        for dz in range(-5, 7):
            b.set(cx - 16, 2, 40 + dz, B("yellow_concrete"))
            b.set(cx + 16, 2, 40 + dz, B("yellow_concrete"))
        # stop bar at the nose-wheel position
        for dz in (-1, 0, 1):
            for dx in (-1, 0, 1):
                b.set(cx + 19, 2, 40 + dz, B("red_concrete"))


# --------------------------------------------------------------------------- terminal
def _terminal(b: Build, rng: random.Random) -> None:
    """Glazed hall with a cut-away roof: solid over the back, open over the front."""
    y0 = 1
    # floor
    for x in range(TERM_X0, TERM_X1 + 1):
        for z in range(TERM_Z0, TERM_Z1 + 1):
            b.set(x, 0, z, B("polished_diorite"))
            b.set(x, y0, z, B("smooth_stone"))

    # apron-side curtain wall (mostly glass, mullions every 4) -- faces the camera
    for x in range(TERM_X0, TERM_X1 + 1):
        for y in range(2, TERM_H + 1):
            glass = (x % 4 != 0) and y < TERM_H
            b.set(x, y, TERM_Z1, B("light_blue_stained_glass" if glass else "white_concrete"))
    # side walls
    for z in range(TERM_Z0, TERM_Z1 + 1):
        for y in range(2, TERM_H + 1):
            glass = (z % 4 != 0) and y < TERM_H
            b.set(TERM_X0, y, z, B("light_blue_stained_glass" if glass else "white_concrete"))
            b.set(TERM_X1, y, z, B("light_blue_stained_glass" if glass else "white_concrete"))
    # land-side wall with the entrance (far side)
    for x in range(TERM_X0, TERM_X1 + 1):
        for y in range(2, TERM_H + 1):
            door = TERM_X0 + 32 <= x <= TERM_X0 + 40 and y <= 5
            glass = door or ((x % 4 != 0) and y < TERM_H and 6 <= y <= 8)
            b.set(x, y, TERM_Z0, B("light_blue_stained_glass" if glass else "white_concrete"))
    # back wall solid
    for x in range(TERM_X0, TERM_X1 + 1):
        for y in range(2, TERM_H + 2):
            b.set(x, y, TERM_Z0, B("white_concrete"))

    # roof: solid over the rear third, open over the front so the hall is visible
    roof_z1 = TERM_Z1 - 6
    for x in range(TERM_X0 - 1, TERM_X1 + 2):
        for z in range(TERM_Z0 - 1, roof_z1 + 1):
            b.set(x, TERM_H + 1, z, B("light_gray_concrete"))
    # slim canopy edge along the apron side
    for x in range(TERM_X0 - 1, TERM_X1 + 2):
        for z in range(roof_z1, TERM_Z1 + 2):
            b.set(x, TERM_H + 1, z, B("smooth_quartz"))
    # roof units + solar array
    for x in range(TERM_X0 + 6, TERM_X1 - 4, 9):
        for z in range(TERM_Z1 - 8, TERM_Z1 - 2, 5):
            b.set(x, TERM_H + 2, z, B("black_stained_glass"))
            b.set(x + 1, TERM_H + 2, z, B("black_stained_glass"))
    for x in range(TERM_X0 + 10, TERM_X1 - 8, 14):
        for dz in range(2):
            b.set(x, TERM_H + 2, TERM_Z1 - 12 + dz, B("light_gray_concrete"))

    # entrance canopy on the land side
    for x in range(TERM_X0 + 24, TERM_X1 - 23):
        for z in range(TERM_Z0 - 6, TERM_Z0):
            b.set(x, 7, z, B("smooth_quartz"))
    for x in range(TERM_X0 + 25, TERM_X1 - 24, 6):
        for y in range(1, 7):
            b.set(x, y, TERM_Z0 - 6, B("white_concrete"))

    # interior: check-in desks, seats, plants, gate screens
    for x in range(TERM_X0 + 5, TERM_X1 - 4, 7):
        b.set(x, y0, TERM_Z0 + 4, B("smooth_quartz"))
        b.set(x + 1, y0, TERM_Z0 + 4, B("smooth_quartz"))
        b.set(x, y0 + 1, TERM_Z0 + 4, B("quartz_slab"))
        b.set(x + 1, y0 + 1, TERM_Z0 + 4, B("quartz_slab"))
        b.set(x, y0, TERM_Z1 - 5, B("light_gray_bed"))
        b.set(x, y0 + 1, TERM_Z1 - 5, B("light_gray_bed"))
        b.set(x + 1, y0, TERM_Z1 - 5, B("light_gray_bed"))
        if x % 14 == 5:
            b.set(x, y0, TERM_Z0 + 2, B("potted_fern"))
    for x in range(TERM_X0 + 6, TERM_X1 - 5, 11):
        for dx in range(3):
            b.set(x + dx, 8, TERM_Z1 - 1, B("black_concrete"))
    # departure board
    for dx in range(0, 10):
        b.set(TERM_X0 + 40 + dx, 8, TERM_Z1 - 1, B("black_concrete"))
    # gate rotundas + jet bridges
    for cx in (40, 78):
        for dx in (-2, -1, 0, 1, 2):
            for dz in (-1, 0, 1):
                b.set(cx + dx, y0 + 5, TERM_Z1 + 1 + dz, B("white_concrete"))
        for z in range(TERM_Z1 + 2, APRON_Z0):
            for y in range(3, 6):
                if y in (3, 5):
                    for dx in (-1, 0, 1):
                        b.set(cx + dx, y, z, B("light_gray_concrete"))
                else:
                    b.set(cx - 1, y, z, B("glass"))
                    b.set(cx + 1, y, z, B("glass"))
                    b.set(cx, y, z, B("light_gray_concrete"))


# --------------------------------------------------------------------------- tower
def _tower(b: Build) -> None:
    """Control tower beside the terminal: shaft, glazed cab, mast, beacon."""
    tx, tz = TERM_X1 + 14, TERM_Z0 + 4
    for y in range(1, 21):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if max(abs(dx), abs(dz)) == 2:
                    b.set(tx + dx, y, tz + dz, B("white_concrete"))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                b.set(tx + dx, y, tz + dz, B("light_gray_concrete"))
    # cab
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            edge = max(abs(dx), abs(dz)) == 3
            if edge:
                for y in range(22, 26):
                    b.set(tx + dx, y, tz + dz, B("black_stained_glass"))
            b.set(tx + dx, 21, tz + dz, B("polished_andesite"))
            b.set(tx + dx, 26, tz + dz, B("light_gray_concrete"))
    b.set(tx, 22, tz, B("sea_lantern"))
    # mast + beacon
    for y in range(27, 33):
        b.set(tx, y, tz, B("iron_bars"))
    b.set(tx, 33, tz, B("beacon"))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.set(tx + dx, 29, tz + dz, B("iron_bars"))
        b.set(tx + dx * 2, 29, tz + dz * 2, B("iron_bars"))
    # tower is connected to the hall by a glazed link
    for z in range(tz, TERM_Z0):
        for y in range(2, 6):
            b.set(TERM_X1, y, z, B("glass"))
    for dx in range(0, 13):
        b.set(TERM_X1 + dx, 6, tz, B("light_gray_concrete"))


# --------------------------------------------------------------------------- aircraft
def _aircraft(b: Build, x: int, z: int, livery: str = "blue") -> None:
    """A clean regional airliner.

    Local frame: +X = nose, Z = wing span, Y = up.  The fuselage is a 5-wide
    capsule, the wings are single-block swept surfaces with a 1-block root
    thickening, engines hang on pylons under the inner wing, and the fin is a
    triangular swept surface at the tail.
    """
    body, belly = "white_concrete", "light_gray_concrete"
    accent = {"blue": "blue_concrete", "red": "red_concrete"}[livery]
    dark, silver = "black_stained_glass", "gray_concrete"
    cy = 7              # fuselage centre height
    R = 2               # fuselage radius (5 blocks across)
    nose_x, tail_x = 20, -16

    # ---- fuselage ----------------------------------------------------------
    for xi in range(tail_x, nose_x + 1):
        if xi > 14:                       # nose cone
            r = R * max(0.35, 1.0 - (xi - 14) / 7.5)
        elif xi < -10:                    # tail cone
            r = R * max(0.35, 1.0 - (-10 - xi) / 7.5)
        else:
            r = R
        ri = int(math.ceil(r))
        for dy in range(-R, R + 1):
            for dz in range(-R, R + 1):
                if math.hypot(dy, dz) > r + 0.3:
                    continue
                b.set(x + xi, cy + dy, z + dz, B(belly if dy <= -1 else body))
        # livery + windows along the cabin
        if -10 <= xi <= 13:
            b.set(x + xi, cy + 1, z - R, B(accent) if xi % 4 == 0 else B(dark))
            b.set(x + xi, cy + 1, z + R, B(accent) if xi % 4 == 0 else B(dark))
            b.set(x + xi, cy, z - R, B(accent))
            b.set(x + xi, cy, z + R, B(accent))
        # cockpit windows
        if 11 <= xi <= 13:
            b.set(x + xi, cy + 1, z - 1, B(dark))
            b.set(x + xi, cy + 1, z + 1, B(dark))
    b.set(x + tail_x - 1, cy, z, B(silver))

    # ---- wings: swept, tapering, 1 block thick -----------------------------
    for i in range(0, 14):
        zz = 2 + i
        x_le = 4 - i // 2                     # leading edge sweeps back
        x_te = -5 - i // 3                    # trailing edge too
        for dx in range(x_te, x_le + 1):
            for side in (1, -1):
                b.set(x + dx, cy - 1, z + side * zz, B(accent if i >= 11 else body))
        if i < 6:                              # thicker root section
            for dx in range(x_te + 1, x_le):
                for side in (1, -1):
                    b.set(x + dx, cy - 2, z + side * zz, B(body))
        if i == 13:                            # winglet
            for dy in (0, 1, 2):
                for side in (1, -1):
                    b.set(x + x_le, cy - 1 + dy, z + side * zz, B(accent))

    # ---- engines on pylons under the inner wing ---------------------------
    for side in (1, -1):
        ez = z + side * 6
        for xi in range(-6, 1):
            b.set(x + xi, cy - 2, ez, B(silver))          # nacelle top
            b.set(x + xi, cy - 3, ez, B(silver))          # nacelle bottom
            b.set(x + xi, cy - 2, ez + side, B(silver))
            b.set(x + xi, cy - 3, ez + side, B(silver))
            if xi in (-1, 0):                             # pylon to the wing
                b.set(x + xi, cy - 1, ez, B(body))
        b.set(x + 1, cy - 2, ez, B(dark))
        b.set(x + 1, cy - 3, ez, B(dark))
        b.set(x - 6, cy - 2, ez, B(belly))
        b.set(x - 6, cy - 3, ez, B(belly))

    # ---- horizontal stabiliser --------------------------------------------
    for i in range(0, 5):
        zz = 2 + i
        x_le = tail_x + 6 - i // 2
        for dx in range(-3, 1):
            b.set(x + x_le + dx, cy + 1, z + zz, B(body))
            b.set(x + x_le + dx, cy + 1, z - zz, B(body))

    # ---- vertical fin -----------------------------------------------------
    for i in range(0, 8):
        y = cy + 2 + i
        x_hi = tail_x + 7 - i // 2
        for c in range(4):
            xx = x_hi - c
            if xx < tail_x:
                continue
            b.set(x + xx, y, z, B(accent if i >= 5 else body))
    for c in range(3):
        b.set(x + tail_x + 2 - c, cy + 10, z, B(accent))
    b.set(x + tail_x + 3, cy + 9, z, B(accent))

    # ---- landing gear -----------------------------------------------------
    for xx, dzs in ((15, (0,)), (-2, (-2, 2)), (-5, (-2, 2))):
        for dz in dzs:
            for y in range(3, cy - 3):
                b.set(x + xx, y, z + dz, B("iron_bars"))
            for d in (-1, 0, 1):
                b.set(x + xx + d, 2, z + dz, B("black_concrete"))

    # ---- pushback tug in front of the nose --------------------------------
    for dx in range(3):
        for dz in (0, 1):
            b.set(x + 23 + dx, 1, z + dz, B("yellow_concrete"))
            b.set(x + 23 + dx, 2, z + dz, B("yellow_concrete" if dx else "glass"))


# --------------------------------------------------------------------------- car park
def _car_park(b: Build, rng: random.Random) -> None:
    for x in range(TERM_X0, TERM_X1 + 1):
        for z in range(ROAD_Z0 - 6, ROAD_Z1 + 1):
            b.set(x, 1, z, B("light_gray_concrete"))
    for x in range(TERM_X0, TERM_X1 + 1, 4):
        for z in range(ROAD_Z0 - 6, ROAD_Z1 + 1, 4):
            b.set(x, 2, z, B("white_concrete"))
    colours = ["red_concrete", "blue_concrete", "white_concrete", "black_concrete",
               "yellow_concrete", "gray_concrete", "lime_concrete"]
    for i, x in enumerate(range(TERM_X0 + 2, TERM_X1 - 2, 5)):
        if i % 3 == 2:
            continue
        col = colours[i % len(colours)]
        z = ROAD_Z0 - 3
        b.set(x, 2, z, B(col))
        b.set(x, 3, z, B(col))
        b.set(x, 2, z + 1, B(col))
        b.set(x, 3, z + 1, B(col))
        b.set(x, 4, z, B("glass"))
        b.set(x, 4, z + 1, B("glass"))
        b.set(x, 5, z + 1, B("glass"))
    # lamp posts
    for x in range(TERM_X0 + 4, TERM_X1 - 2, 12):
        for y in range(2, 9):
            b.set(x, y, ROAD_Z1 + 1, B("iron_bars"))
        b.set(x, 9, ROAD_Z1 + 1, B("sea_lantern"))


# --------------------------------------------------------------------------- perimeter
def _perimeter(b: Build, rng: random.Random) -> None:
    for x in range(2, SIZE - 2):
        for z in (2, SIZE - 3):
            if x % 6 == 0:
                b.set(x, 1, z, B("iron_bars"))
                b.set(x, 2, z, B("iron_bars"))
    for z in range(2, SIZE - 2):
        for x in (2, SIZE - 3):
            if z % 6 == 0:
                b.set(x, 1, z, B("iron_bars"))
                b.set(x, 2, z, B("iron_bars"))
    for _ in range(90):
        x = rng.randint(4, SIZE - 5)
        z = rng.randint(0, ROAD_Z0 - 2)
        if b.get(x, 0, z) is not None and b.get(x, 1, z) is None:
            _tree(b, x, z, rng)


def _tree(b: Build, x: int, z: int, rng: random.Random) -> None:
    h = rng.randint(4, 7)
    for y in range(1, h + 1):
        b.set(x, y, z, B("oak_log"))
    for dy in range(h - 2, h + 2):
        r = 2 if dy < h + 1 else 1
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) == r and abs(dz) == r:
                    continue
                if b.get(x + dx, dy, z + dz) is None:
                    b.set(x + dx, dy, z + dz, B("oak_leaves"))


def _props(b: Build, rng: random.Random) -> None:
    # windsock
    wx, wz = 12, 46
    for y in range(1, 10):
        b.set(wx, y, wz, B("iron_bars"))
    for i, col in enumerate(["orange_concrete", "white_concrete", "orange_concrete"]):
        b.set(wx + 1 + i, 9, wz, B(col))
    b.set(wx + 4, 9, wz, B("orange_concrete"))

    # radar
    rx, rz = 8, 30
    for y in range(1, 9):
        b.set(rx, y, rz, B("iron_bars"))
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            if dx * dx + dy * dy <= 9:
                b.set(rx + dx, 10 + dy, rz, B("white_concrete"))

    # fuel farm
    for fx in range(98, 106, 6):
        for dz in range(34, 42):
            for dy in range(1, 6):
                b.set(fx, dy, dz, B("light_gray_concrete"))
            b.set(fx, 6, dz, B("smooth_stone"))
        b.set(fx, 7, 38, B("iron_bars"))
    # pump island
    for dz in range(34, 42):
        b.set(95, 1, dz, B("yellow_concrete"))

    # fire trucks on the apron
    for i, (ftx, ftz) in enumerate(((100, 46), (100, 51))):
        for dx in range(0, 6):
            for dz in range(0, 2):
                b.set(ftx + dx, 2, ftz + dz, B("red_concrete"))
                b.set(ftx + dx, 3, ftz + dz, B("black_stained_glass" if 4 <= dx <= 5 else "red_concrete"))
        b.set(ftx, 4, ftz, B("red_concrete"))
        b.set(ftx + 1, 4, ftz, B("red_concrete"))
        b.set(ftx, 4, ftz + 1, B("red_concrete"))
        b.set(ftx + 1, 4, ftz + 1, B("red_concrete"))

    # apron floodlight masts
    for mx in range(TERM_X0 + 8, TERM_X1 - 4, 30):
        for y in range(1, 11):
            b.set(mx, y, APRON_Z1 + 1, B("iron_bars"))
        for dx in (-1, 0, 1):
            b.set(mx + dx, 11, APRON_Z1 + 1, B("sea_lantern"))
