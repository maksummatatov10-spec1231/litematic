"""Voxel grid helper on top of litemapy.

Coordinates given to ``Build`` are *local*: x/z start at 0 for the origin corner,
y is the local height.  ``Build.save()`` translates everything into a Region at
``(1, 0, 1)`` so the schematic is comfortably placed in the world.
"""
from __future__ import annotations

from collections import Counter
from itertools import product
from typing import Iterable, Iterator

from litemapy import BlockState, Region, Schematic

from . import blocks as _b

# --- Minecraft data versions -------------------------------------------------
MC_1_20_4 = 3700   # older Litematica builds can read this; safe for 1.20.4+
MC_1_21_1 = 3955
MC_26_1 = 4790     # Tiny Takeover  (2026-03-24)
MC_26_2 = 4903     # Chaos Cubed    (2026-06-16)
MC_26_3 = 5023     # Wilderness Bound (2026-09-15)  ← current default


class Build:
    def __init__(self, x1: int, y1: int, z1: int, x0: int = 0, y0: int = 0, z0: int = 0):
        self.bounds = (x0, y0, z0, x1, y1, z1)
        self.cells: dict[tuple[int, int, int], BlockState] = {}
        self.name = "Untitled"
        self.author = "Arena Agent"
        self.description = ""
        # Minecraft 26.3 "Wilderness Bound" (data version 5023).
        # Override with Build.mc_version if you need another release.
        self.mc_version = MC_26_3
        self.regions: list[tuple[str, dict[tuple[int, int, int], BlockState], tuple[int, ...]]] = []
        # entities (minecarts, armour stands, …) as (entity_id, x, y, z, yaw)
        self.entities: list[tuple[str, float, float, float, float]] = []

    # ----------------------------------------------------------------- construction
    def set(self, x: int, y: int, z: int, state: BlockState | None) -> None:
        if state is None:
            self.cells.pop((x, y, z), None)
        else:
            self.cells[(x, y, z)] = state

    def get(self, x: int, y: int, z: int) -> BlockState | None:
        return self.cells.get((x, y, z))

    def fill(self, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int, state: BlockState) -> None:
        """Fill an inclusive box."""
        for x, y, z in product(range(x0, x1 + 1), range(y0, y1 + 1), range(z0, z1 + 1)):
            self.cells[(x, y, z)] = state

    def hollow(self, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int, state: BlockState) -> None:
        """Box shell (all six faces), inclusive bounds."""
        for x, y, z in product(range(x0, x1 + 1), range(y0, y1 + 1), range(z0, z1 + 1)):
            on_shell = (
                x in (x0, x1)
                or y in (y0, y1)
                or z in (z0, z1)
            )
            if on_shell:
                self.cells[(x, y, z)] = state

    def frame(self, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int, state: BlockState) -> None:
        """Only the 12 edges of the box."""
        for x, y, z in product(range(x0, x1 + 1), range(y0, y1 + 1), range(z0, z1 + 1)):
            edges = sum(v in (lo, hi) for v, lo, hi in ((x, x0, x1), (y, y0, y1), (z, z0, z1)))
            if edges >= 2:
                self.cells[(x, y, z)] = state

    def line(self, p0: tuple[int, int, int], p1: tuple[int, int, int], state: BlockState) -> None:
        """3D DDA line, inclusive of both ends."""
        x0, y0, z0 = p0
        x1, y1, z1 = p1
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        steps = max(abs(dx), abs(dy), abs(dz)) or 1
        for i in range(steps + 1):
            t = i / steps
            x = round(x0 + dx * t)
            y = round(y0 + dy * t)
            z = round(z0 + dz * t)
            self.cells[(x, y, z)] = state

    def carve(self, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int) -> None:
        for x, y, z in product(range(x0, x1 + 1), range(y0, y1 + 1), range(z0, z1 + 1)):
            self.cells.pop((x, y, z), None)

    # ----------------------------------------------------------------- analysis
    def height(self) -> int:
        return max((y for _, y, _ in self.cells), default=0) + 1

    def palette(self) -> Counter[str]:
        return Counter(s.id.split(":", 1)[-1] for s in self.cells.values())

    def iter_yx(self) -> Iterator[tuple[int, int, int, BlockState]]:
        for (x, y, z), state in sorted(self.cells.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            yield x, y, z, state

    # ----------------------------------------------------------------- export
    def save(self, path: str, name: str | None = None, description: str | None = None,
             drop_to_zero: bool = True) -> None:
        """Write the build to a .litematic file.

        ``drop_to_zero`` shifts every cell so the lowest Y becomes 0.  Litematica
        places a schematic with its corner at the placement origin, so a build that
        reaches below Y=0 would end up buried in the ground / under the player and
        the paste appears to do nothing.  Keeping everything at Y >= 0 makes the
        file behave the same in-game as it looks in the preview.
        """
        by_layer: dict[str, dict[tuple[int, int, int], BlockState]] = {}
        by_layer.setdefault("main", {}).update(self.cells)
        for label, cells, _ in self.regions:
            by_layer.setdefault(label, {}).update(cells)

        sch = Schematic(
            name=name or self.name,
            author=self.author,
            description=description or self.description,
            mc_version=self.mc_version,
        )
        main_shift = (0, 0, 0)
        for label, cells in by_layer.items():
            reg, shift = self._region(cells, drop_to_zero=drop_to_zero, with_shift=True)
            sch.regions[label] = reg
            if label == "main":
                main_shift = shift
        # attach entities to the main region, shifted the same way as the blocks
        if self.entities:
            from litemapy import Entity
            sx, sy, sz = main_shift
            reg = sch.regions["main"]
            for eid, ex, ey, ez, yaw in self.entities:
                ent = Entity(eid)
                ent.position = (ex + sx, ey + sy, ez + sz)
                ent.rotation = (yaw, 0.0)
                ent.motion = (0.0, 0.0, 0.0)
                reg.entities.append(ent)
        sch.save(path)

    def add_entity(self, entity_id: str, x: float, y: float, z: float, yaw: float = 0.0) -> None:
        """Queue an entity (e.g. ``minecraft:minecart``) at a local position."""
        if ":" not in entity_id:
            entity_id = "minecraft:" + entity_id
        self.entities.append((entity_id, x, y, z, yaw))

    def _region(self, cells: dict[tuple[int, int, int], BlockState],
                drop_to_zero: bool = True,
                with_shift: bool = False):
        xs = [p[0] for p in cells]
        ys = [p[1] for p in cells]
        zs = [p[2] for p in cells]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        z0, z1 = min(zs), max(zs)
        # Position is the schematic's corner. Litematica pastes relative to it, so a
        # negative origin means part of the build goes below the placement point.
        origin_y = 0 if drop_to_zero else y0
        reg = Region(0, origin_y, 0, x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1)
        for (x, y, z), state in cells.items():
            reg[x - x0, y - y0 + origin_y, z - z0] = state
        if with_shift:
            # local -> region: subtract the corner, then the same drop applied to blocks
            return reg, (-x0, -y0 + origin_y, -z0)
        return reg

    # ----------------------------------------------------------------- magic helpers
    def scatter(self, cells: Iterable[tuple[int, int, int]], choices: Iterable[BlockState], rng) -> None:
        choices = list(choices)
        for pos in cells:
            self.cells[pos] = rng.choice(choices)
