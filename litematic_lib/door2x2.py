"""2×2 piston-door chamber, composed for an isometric view of the reference build.

The default isometric camera looks from the (-X, -Z) corner, so the two faces it
can see are the **north (-Z)** and **west (-X)** sides.  The doorway is therefore
cut into the north face of the chamber, with everything else (towers, beams,
redstone field) arranged behind and beside it so nothing hides the opening.
"""
from __future__ import annotations

import random

from .blocks import B
from .voxel import Build

SIZE = 30
WALL_Z = 13          # north (front) face of the chamber -> faces the camera
DOOR_X0, DOOR_X1 = 14, 15
DOOR_Y0, DOOR_Y1 = 1, 2
WALL_TOP = 8
TOWER_L, TOWER_R = 9, 20
TOWER_TOP = 10


def build_door(seed: int = 21) -> Build:
    rng = random.Random(seed)
    b = Build(SIZE, 22, SIZE)
    b.name = "Mechanical 2x2 Piston Door"
    b.description = (
        "A 2x2 sticky-piston door in a deepslate chamber, modelled on a working "
        "piston-door reference: two tall stone cabinets, an oak-plank face panel, "
        "oak beams bridging the cabinets, four pistons behind the doorway, "
        "redstone lamps and torches, and a scattered redstone field on the floor. "
        "Minecraft 26.3 / data version 5023."
    )
    _floor(b, rng)
    _chamber(b, rng)
    _pistons(b)
    _towers(b, rng)
    _beams(b)
    _redstone(b)
    _detail(b, rng)
    return b


def _floor(b: Build, rng: random.Random) -> None:
    for x in range(SIZE):
        for z in range(SIZE):
            b.set(x, 0, z, B(rng.choices(
                ["deepslate_tiles", "polished_deepslate", "deepslate_bricks", "tuff"],
                weights=[46, 30, 16, 8])[0]))


def _chamber(b: Build, rng: random.Random) -> None:
    """Central mass with the doorway cut into its north face."""
    x0, x1 = 12, 17
    z0, z1 = WALL_Z, WALL_Z + 4          # extends AWAY from the camera
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(1, WALL_TOP + 1):
                if z == WALL_Z and DOOR_X0 <= x <= DOOR_X1 and DOOR_Y0 <= y <= DOOR_Y1:
                    continue
                block = rng.choices(
                    ["deepslate_bricks", "polished_deepslate", "cracked_deepslate_bricks"],
                    weights=[58, 27, 15])[0]
                b.set(x, y, z, B(block))

    # oak-plank panel framing the doorway on the front face
    for x in range(DOOR_X0 - 2, DOOR_X1 + 3):
        for y in range(1, DOOR_Y1 + 3):
            if DOOR_X0 <= x <= DOOR_X1 and DOOR_Y0 <= y <= DOOR_Y1:
                continue
            b.set(x, y, WALL_Z, B("oak_planks"))
    # copper frame around the doorway — reads clearly from any angle
    for y in range(DOOR_Y0 - 1, DOOR_Y1 + 2):
        for x in (DOOR_X0 - 1, DOOR_X1 + 1):
            if y >= 1:
                b.set(x, y, WALL_Z, B("waxed_copper_block"))
    for x in range(DOOR_X0 - 1, DOOR_X1 + 2):
        b.set(x, DOOR_Y1 + 1, WALL_Z, B("cut_copper"))

    # oak trim along the top
    for x in range(x0, x1 + 1):
        b.set(x, WALL_TOP + 1, WALL_Z, B("oak_planks"))
    # oak step in front of the doorway
    for x in range(DOOR_X0 - 1, DOOR_X1 + 2):
        b.set(x, 0, WALL_Z - 1, B("oak_planks"))
        b.set(x, 1, WALL_Z - 1, B("oak_planks"))


def _pistons(b: Build) -> None:
    """Four sticky pistons inside the chamber firing south into the doorway."""
    for x in range(DOOR_X0, DOOR_X1 + 1):
        for y in range(DOOR_Y0, DOOR_Y1 + 1):
            b.set(x, y, WALL_Z, B("cut_copper"))                              # leaf
            b.set(x, y, WALL_Z + 1, B("sticky_piston", facing="north", extended="false"))
            b.set(x, y, WALL_Z + 2, B("polished_deepslate"))                  # back stop


def _towers(b: Build, rng: random.Random) -> None:
    """Tall cabinets either side of the doorway, flush with its face."""
    for tx in (TOWER_L, TOWER_R):
        for dx in range(3):
            for dz in range(3):
                for y in range(1, TOWER_TOP + 1):
                    if dx == 1 and dz == 1 and y < TOWER_TOP:
                        continue                                  # hollow shaft
                    block = rng.choices(
                        ["deepslate_bricks", "polished_deepslate", "cracked_deepslate_bricks"],
                        weights=[62, 26, 12])[0]
                    b.set(tx + dx, y, WALL_Z + 1 + dz, B(block))
        # cap
        for dx in range(3):
            for dz in range(3):
                b.set(tx + dx, TOWER_TOP + 1, WALL_Z + 1 + dz, B("polished_deepslate"))
        b.set(tx + 1, TOWER_TOP + 2, WALL_Z + 2, B("redstone_lamp", lit="true"))
        b.set(tx + 1, TOWER_TOP + 3, WALL_Z + 2, B("redstone_torch", lit="true"))
        # torch on the camera-facing side
        b.set(tx + 1, 5, WALL_Z, B("redstone_wall_torch", facing="north", lit="true"))


def _beams(b: Build) -> None:
    """Oak beams bridging the cabinets across the front of the chamber."""
    for y in (5, 6):
        for x in range(TOWER_L + 3, 12):
            b.set(x, y, WALL_Z, B("oak_fence"))
        for x in range(18, TOWER_R):
            b.set(x, y, WALL_Z, B("oak_fence"))
    for x in range(TOWER_L + 1, TOWER_R + 2):
        b.set(x, WALL_TOP + 2, WALL_Z, B("oak_fence"))


def _redstone(b: Build) -> None:
    # switch line on the floor in front of the door
    z = WALL_Z - 3
    for x in range(TOWER_L + 1, TOWER_R + 2):
        b.set(x, 1, z, B("redstone_wire", power="0",
                         **{"north": "side", "south": "side",
                            "east": "side", "west": "side"}))
    b.set(TOWER_L, 1, z, B("lever", face="floor", facing="east", powered="false"))
    # short ladder of dust reaching the doorway
    for x in range(DOOR_X0, DOOR_X1 + 1):
        for zz in range(WALL_Z - 2, WALL_Z):
            b.set(x, 1, zz, B("redstone_wire", power="0",
                              **{"north": "side", "south": "side",
                                 "east": "side", "west": "side"}))


def _detail(b: Build, rng: random.Random) -> None:
    # burnt redstone scatter on the floor (as in the reference)
    for _ in range(170):
        x = rng.randint(6, 24)
        z = rng.randint(WALL_Z - 8, WALL_Z - 2)
        if b.get(x, 1, z) is None and b.get(x, 0, z) is not None:
            b.set(x, 1, z, B("redstone_wire", power="0",
                             **{"north": "none", "south": "none",
                                "east": "none", "west": "none"}))
    # props
    b.set(TOWER_L + 1, 1, WALL_Z - 2, B("barrel", facing="up", open="false"))
    b.set(TOWER_R + 1, 1, WALL_Z - 2, B("barrel", facing="up", open="false"))
    # low glass wall marking the display area, behind the door
    for z in (WALL_Z + 5,):
        for x in range(7, 23):
            for y in range(1, 4):
                b.set(x, y, z, B("glass"))
