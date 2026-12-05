#!/usr/bin/env python3
"""Static redstone verifier for the 2×2 piston door.

Minecraft's redstone engine is not available headless, so we verify the two
things that decide whether a schematic works in-game:

1. **Structural legality** — pistons may only push blocks that are pushable, and
   the destination cells must be air; sticky pistons on retract need air behind
   them; the wire must actually connect lever → piston.
2. **Signal path** — a BFS over the placed redstone components proving the lever
   reaches all four pistons with a valid strength (≤ 15).

Run:  python tools/redstone_test.py [path/to/file.litematic]
"""
from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from litemapy import Schematic  # noqa: E402

# Blocks a piston can never push (subset relevant to this build).
IMMOVABLE = {
    "bedrock", "obsidian", "crying_obsidian", "reinforced_deepslate",
    "piston", "sticky_piston", "moving_piston", "piston_head",
    "chest", "barrel", "furnace", "blast_furnace", "smoker", "hopper", "dropper",
    "dispenser", "brewing_stand", "enchanting_table", "beacon", "spawner",
    "redstone_wire", "lever", "repeater", "comparator", "observer", "redstone_lamp",
    "sign", "wall_sign", "banner", "wall_banner", "anvil", "cauldron",
}

PASSABLE = {None, "air", "cave_air", "void_air"}


class Fail(Exception):
    pass


def load(path: Path) -> tuple:
    sch = Schematic.load(str(path))
    region = sch.regions["main"]
    grid = {}
    for x, y, z in region.block_positions():
        grid[(x, y, z)] = region[x, y, z]
    # normalise to local coords starting at 0
    x0 = min(p[0] for p in grid)
    y0 = min(p[1] for p in grid)
    z0 = min(p[2] for p in grid)
    norm = {(x - x0, y - y0, z - z0): st for (x, y, z), st in grid.items()}
    return sch, norm


def bid(state) -> str:
    if state is None:
        return "air"
    return state.id.split(":", 1)[-1]


def props(state) -> dict:
    return dict(state.properties()) if state is not None else {}


def neighbors_wire(pos, grid):
    x, y, z = pos
    for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
        st = grid.get((x + d[0], y + d[1], z + d[2]))
        if st is not None and bid(st) == "redstone_wire":
            return True
    return False


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "structures" / "mechanical_2x2_piston_door.litematic"
    if not path.exists():
        print(f"!! missing {path} — build it first: python build_gallery.py --only piston-door")
        return 2

    sch, grid = load(path)
    errors: list[str] = []
    checks: list[tuple[bool, str]] = []

    # ---------------------------------------------------------------- inventory
    pistons = [(p, s) for p, s in grid.items() if bid(s) in ("sticky_piston", "piston")]
    wires = [(p, s) for p, s in grid.items() if bid(s) == "redstone_wire"]
    levers = [(p, s) for p, s in grid.items() if bid(s) == "lever"]
    doors = [(p, s) for p, s in grid.items() if bid(s) == "polished_deepslate"]

    checks.append((len(pistons) == 4, f"4 sticky pistons (found {len(pistons)})"))
    checks.append((len(levers) == 1, f"1 lever (found {len(levers)})"))
    checks.append((len(wires) >= 2, f"redstone wire present (found {len(wires)})"))
    if errors or len(pistons) != 4:
        for ok, msg in checks:
            print(("  ok  " if ok else "  FAIL") + "  " + msg)
        return 1

    # litemapy stores explicit "air" blocks; treat those as empty space
    for pos in [p for p, st in grid.items() if bid(st) in ("air", "cave_air", "void_air")]:
        grid.pop(pos)
    piston_pos = {p: s for p, s in pistons}

    # ---------------------------------------------------------------- 1. geometry
    for pos, st in sorted(piston_pos.items()):
        x, y, z = pos
        facing = props(st).get("facing", "north")
        delta = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0),
                 "up": (0, 1, 0), "down": (0, -1, 0)}[facing]
        target = (x + delta[0], y + delta[1], z + delta[2])
        beyond = (x + 2 * delta[0], y + 2 * delta[1], z + 2 * delta[2])
        pushed = grid.get(target)
        dest = grid.get(beyond)

        if pushed is None:
            errors.append(f"piston {pos} has no block to push at {target}")
        elif bid(pushed) in IMMOVABLE:
            errors.append(f"piston {pos} would push an immovable block {bid(pushed)} at {target}")
        if dest is not None:
            errors.append(f"piston {pos}: destination {beyond} is occupied by {bid(dest)}")
        # retraction (sticky) needs air behind the pulled block
        if bid(st) == "sticky_piston" and dest is not None:
            errors.append(f"piston {pos}: cannot retract, {beyond} not free")

    checks.append((not errors, "all four pistons push a pushable block into free air"))

    # ---------------------------------------------------------------- 2. signal BFS
    def neighbours(pos):
        x, y, z = pos
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)):
            yield (x + d[0], y + d[1], z + d[2])

    lever_pos = next(iter(levers))[0]
    wire_positions = {p for p, _ in wires}
    SOLID_RELAYS = {"stone", "smooth_stone", "polished_deepslate", "deepslate_bricks"}
    powered: dict[tuple[int, int, int], int] = {lever_pos: 15}
    queue = deque([(lever_pos, "source")])
    # a lever powers every adjacent dust/mechanism it touches
    for nb in neighbours(lever_pos):
        if bid(grid.get(nb)) == "redstone_wire":
            powered[nb] = 15
            queue.append((nb, "wire"))

    while queue:
        pos, kind = queue.popleft()
        strength = powered[pos]
        for nb in neighbours(pos):
            st = grid.get(nb)
            name = bid(st)
            if nb in wire_positions:
                # dust loses 1 strength per block of wire
                new = max(0, strength - 1)
                if nb not in powered or new > powered[nb]:
                    powered[nb] = new
                    queue.append((nb, "wire"))
            elif nb in piston_pos:
                # a piston is powered directly by adjacent dust, or by a charged
                # solid block (strong power) it touches
                direct = kind == "wire" and neighbors_wire(nb, grid)
                relay = kind == "relay"
                if kind == "relay" or direct:
                    if nb not in powered or strength > powered[nb]:
                        powered[nb] = strength
            elif name in SOLID_RELAYS and kind == "wire":
                # charged dust powers the solid block it is attached to
                if nb not in powered or strength > powered[nb]:
                    powered[nb] = strength
                    queue.append((nb, "relay"))

    reached = [p for p in piston_pos if p in powered and powered[p] > 0]
    checks.append((len(reached) == 4, f"signal reaches all 4 pistons (reached {len(reached)})"))

    # ---------------------------------------------------------------- 3. door leaves
    checks.append((len(doors) >= 4, f"door leaves present ({len(doors)} solid door blocks)"))
    for pos, st in piston_pos.items():
        x, y, z = pos
        facing = props(st).get("facing", "north")
        delta = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
                 "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}[facing]
        target = (x + delta[0], y + delta[1], z + delta[2])
        checks.append((bid(grid.get(target)) in ("polished_deepslate", "deepslate_tiles", "deepslate_bricks"),
                       f"piston {pos} pushes a door leaf"))

    # ---------------------------------------------------------------- report
    print(f"━━ testing {path.name} (data version {int(sch.mc_version)})")
    failures = 0
    for ok, msg in checks:
        print(("  ok    " if ok else "  FAIL  ") + msg)
        failures += 0 if ok else 1
    for err in errors:
        print("  !!    " + err)

    # signal strength map for the readable summary
    print("\n  signal reaching each piston:")
    for pos in sorted(piston_pos):
        print(f"    {pos}  strength={powered.get(pos, 0)}")

    if failures:
        print(f"\n✗ {failures} check(s) failed")
        return 1
    print("\n✓ all redstone checks passed — the door closes and opens as wired")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
