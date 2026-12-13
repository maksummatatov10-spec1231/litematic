"""Export the offline gallery: a self-contained site served by a tiny Python server.

The output directory ``site/`` is meant to be zipped and shipped together with
``START.bat`` (Windows) and ``start.sh`` (macOS / Linux).  Everything runs
offline: the voxel data is plain JSON, the 3D renderer is hand-written WebGL2,
and the server is the Python standard library only.

Two files are produced per structure:

``structures/<id>.json``      compressed voxel payload (palette + runs)
``structures/<id>.litematic`` the schematic itself, for one-click download
"""
from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path

from . import blocks as _b
from .render import FLAT_BLOCKS
from .voxel import Build

MC_NAMES = {3700: "1.20.4", 3955: "1.21.1", 4790: "26.1", 4903: "26.2", 5023: "26.3"}


# --------------------------------------------------------------------------- shapes
def _shape_of(bid: str, props: dict) -> tuple[int, int]:
    """(shape, meta) — mirrors the renderer's sub-block geometry."""
    shape, meta = 0, 0
    facing = {"north": 0, "south": 1, "east": 2, "west": 3}
    if bid.endswith("_slab"):
        t = props.get("type", "bottom")
        shape = 1 if t == "bottom" else (2 if t == "top" else 0)
    elif bid.endswith("_stairs"):
        shape = 3
        meta = facing.get(props.get("facing", "north"), 0)
        if props.get("half") == "top":
            meta += 4
    elif bid.endswith(("_fence", "_wall")):
        shape = 4
    elif bid.endswith("_pane"):
        shape = 5
        meta = 1 if props.get("north") == "true" or props.get("south") == "true" else 2
    elif bid.endswith(("_door", "_trapdoor", "_gate")):
        shape = 6
    elif bid in ("lantern", "torch"):
        shape = 7
    elif bid.endswith("_rail") or bid == "rail":
        # shape 8 = the engine's dedicated rail: sleepers + two steel strips.
        # The axis comes from the block state; when it is absent the rail is
        # running north-south, which is vanilla's default orientation.
        shape = 8
        sh = props.get("shape", "north_south")
        meta = 1 if ("north_south" in sh or "ascending_north" in sh
                     or "ascending_south" in sh or sh.startswith("north")) else 0
    return shape, meta


def _kind_of(bid: str) -> int:
    if bid.endswith("_rail") or bid == "rail":
        return 0          # rails draw through the dedicated shape-8 branch
    if bid == "glass_pane":
        return 5
    if bid in _b.LEAVES:
        return 2
    if bid in _b.TRANSLUCENT_BLOCKS:
        return 1
    if bid in FLAT_BLOCKS:
        return 3
    if bid in _b.LIGHT_BLOCKS or bid == "shroomlight":
        return 4
    return 0


# --------------------------------------------------------------------------- payload
def build_payload(name: str, description: str, build: Build) -> dict:
    """Column-run encoded voxels — small JSON, fast to decode in JS."""
    palette: dict[str, int] = {}
    colors: list[list[int]] = []
    kinds: list[int] = []
    shapes: list[list[int]] = []

    xs = [p[0] for p in build.cells]
    ys = [p[1] for p in build.cells]
    zs = [p[2] for p in build.cells]
    ox, oy, oz = min(xs), min(ys), min(zs)
    W = max(xs) - ox + 1
    H = max(ys) - oy + 1
    D = max(zs) - oz + 1

    # grid of palette indices.  The palette key includes the shape/meta pair for
    # rails and stairs, otherwise one entry would erase the other orientation.
    grid: dict[tuple[int, int, int], int] = {}
    for (x, y, z), state in build.cells.items():
        bid = _b.base_id(state)
        props_dict = dict(state.properties())
        shape, meta = _shape_of(bid, props_dict)
        # rails need the *block state* in the key: plain rails carry no shape
        # property, so two perpendicular rails would otherwise share an entry
        state_key = props_dict.get("shape", "") if shape == 8 else ""
        key = f"{bid}|{shape}|{meta}|{state_key}" if shape in (3, 6, 7, 8) else bid
        if key not in palette:
            palette[key] = len(colors)
            colors.append(list(_b.color_of(state)))
            kinds.append(_kind_of(bid))
            shapes.append([shape, meta])
        idx = palette[key]
        grid[(x - ox, y - oy, z - oz)] = idx

    # encode per column (x,z) as runs along y: [y0, count, paletteIndex]
    runs: list[list[int]] = []
    for x in range(W):
        for z in range(D):
            y = 0
            while y < H:
                key = (x, y, z)
                if key not in grid:
                    y += 1
                    continue
                idx = grid[key]
                y0 = y
                while y < H and grid.get((x, y, z)) == idx:
                    y += 1
                runs.extend([x, y0, z, y - y0, idx])

    return {
        "name": name,
        "description": description,
        "size": [W, H, D],
        "colors": colors,
        "kinds": kinds,
        "shapes": shapes,
        "runs": runs,
        "count": len(build.cells),
        "palette_size": len(colors),
        "block_types": sorted(palette.keys()),
    }


# --------------------------------------------------------------------------- export
def _real_filename(sid: str, structures_dir: Path) -> Path | None:
    """Locate ``<sid>.litematic`` allowing dashes/underscores in the file stem."""
    for candidate in (sid, sid.replace("-", "_"), sid.replace("_", "-")):
        path = structures_dir / f"{candidate}.litematic"
        if path.exists():
            return path
    # last resort: match by normalised stem
    want = sid.replace("-", "_")
    for path in structures_dir.glob("*.litematic"):
        if path.stem.replace("-", "_") == want:
            return path
    return None


def export_site(structures: list[tuple[str, str, str, Build]],
                structures_dir: Path,
                out_dir: Path,
                title: str = "LiteMatic Gallery") -> None:
    """Write the offline site. ``structures`` is (id, name, description, build)."""
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    (out / "structures").mkdir(parents=True)
    (out / "assets").mkdir(parents=True)
    (out / "assets" / "thumbs").mkdir(parents=True)

    app_src = Path(__file__).parent / "site"
    for item in app_src.rglob("*"):
        if item.is_file():
            target = out / item.relative_to(app_src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(item, target)

    index = []
    for sid, name, desc, build in structures:
        payload = build_payload(name, desc, build)
        payload["id"] = sid
        payload["minecraft"] = MC_NAMES.get(int(build.mc_version), str(build.mc_version))
        payload["data_version"] = int(build.mc_version)
        payload["file"] = f"{sid}.litematic"
        (out / "structures" / f"{sid}.json").write_text(
            json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

        # the on-disk names use underscores; the site id uses dashes
        real_name = _real_filename(sid, Path(structures_dir))
        if real_name is None:
            print(f"  ! .litematic not found for {sid}")
        else:
            shutil.copy(real_name, out / "structures" / payload["file"])
            # legacy (1.20.4) copies are matched by the same normalised stem
            for legacy in Path(structures_dir).glob("*-mc1.20.4.litematic"):
                if legacy.stem.replace("-mc1.20.4", "").replace("-", "_") == sid.replace("-", "_"):
                    target = payload["file"].replace(".litematic", "-mc1.20.4.litematic")
                    shutil.copy(legacy, out / "structures" / target)

        index.append({
            "id": sid,
            "name": name,
            "description": desc,
            "size": payload["size"],
            "count": payload["count"],
            "palette_size": payload["palette_size"],
            "minecraft": payload["minecraft"],
            "file": payload["file"],
            "json": f"structures/{sid}.json",
            "thumb": f"assets/thumbs/{sid}.png",
        })

    (out / "structures.json").write_text(
        json.dumps({"title": title, "structures": index},
                   separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
