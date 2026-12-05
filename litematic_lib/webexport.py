"""Export structures to a self-contained interactive 3D web gallery (no CDN needed)."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from . import blocks as _b
from .render import FLAT_BLOCKS
from .voxel import Build


def build_payload(name: str, description: str, build: Build) -> dict:
    """Compact voxel payload for the WebGL viewer."""
    palette: dict[str, int] = {}
    colors: list[list[int]] = []
    voxels: list[list] = []

    xs = [p[0] for p in build.cells]
    ys = [p[1] for p in build.cells]
    zs = [p[2] for p in build.cells]
    ox, oy, oz = min(xs), min(ys), min(zs)

    for (x, y, z), state in build.cells.items():
        bid = _b.base_id(state)
        if bid not in palette:
            palette[bid] = len(colors)
            colors.append(list(_b.color_of(state)))
        idx = palette[bid]

        kind = 0  # 0 cube, 1 translucent, 2 leaves, 3 flat, 4 light, 5 glass
        if bid == "glass_pane":
            kind = 5
        elif bid in _b.LEAVES:
            kind = 2
        elif bid in _b.TRANSLUCENT_BLOCKS:
            kind = 1
        elif bid in FLAT_BLOCKS:
            kind = 3
        elif bid in ("red_shrub", "shelf_mushroom", "cyan_cushion", "pink_cushion", "yellow_cushion"):
            kind = 3
        elif bid in _b.LIGHT_BLOCKS or bid == "shroomlight":
            kind = 4
        if bid.endswith("_slab") or bid.endswith("_stairs") or bid.endswith("_fence") \
                or bid.endswith("_pane") or bid.endswith("_door") or bid.endswith("_trapdoor") \
                or bid.endswith("_gate") or bid in ("lantern", "torch", "water", "iron_bars", "chain", "flower_pot"):
            # sub-block shapes still need per-block drawing => keep as individual voxel
            pass

        props = dict(state.properties())
        shape = 0
        meta = 0
        facing_code = {"north": 0, "south": 1, "east": 2, "west": 3}

        if bid.endswith("_slab"):
            t = props.get("type", "bottom")
            shape = 1 if t == "bottom" else (2 if t == "top" else 0)
            kind = 0
        elif bid.endswith("_stairs"):
            shape = 3
            kind = 0
            meta = facing_code.get(props.get("facing", "north"), 0)
            if props.get("half") == "top":
                meta += 4
        elif bid.endswith(("_fence", "_wall")):
            shape = 4
            kind = 0
        elif bid.endswith("_pane"):
            shape = 5
            kind = 5
            meta = 1 if (props.get("north") == "true" or props.get("south") == "true") else 2
        elif bid.endswith(("_door", "_trapdoor", "_gate")):
            shape = 6
            kind = 0
        elif bid in ("lantern", "torch"):
            shape = 7
            kind = 4

        voxels.append([x - ox, y - oy, z - oz, idx, kind, shape, meta])

    return {
        "name": name,
        "description": description,
        "colors": colors,
        "voxels": voxels,
        "bounds": [0, 0, 0, max(xs) - ox, max(ys) - oy, max(zs) - oz],
        "palette_size": len(colors),
    }


def export_web(structures: list[tuple[str, str, str, Build]], out_dir: str, title: str = "LiteMatic Gallery") -> None:
    """structures: list of (id, name, description, build)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    web_src = Path(__file__).parent / "web"
    for item in web_src.iterdir():
        if item.is_file():
            shutil.copy(item, out / item.name)

    payload = []
    for sid, name, desc, build in structures:
        data = build_payload(name, desc, build)
        data["id"] = sid
        data["blocks"] = len(build.cells)
        data["minecraft"] = {3700: "1.20.4", 3955: "1.21.1", 4790: "26.1",
                             4903: "26.2", 5023: "26.3"}.get(int(build.mc_version), str(build.mc_version))
        data["data_version"] = int(build.mc_version)
        data["file"] = sid.replace("-", "_") + ".litematic"
        data["file_legacy"] = data["file"].replace(".litematic", "-mc1.20.4.litematic")
        payload.append(data)
    (out / "structures.json").write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    (out / "gallery-title.txt").write_text(title, encoding="utf-8")
