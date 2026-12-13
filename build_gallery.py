#!/usr/bin/env python3
"""Build every structure, save .litematic files, render previews and the web gallery.

Usage:
    python build_gallery.py            # everything
    python build_gallery.py --only cottage
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from litematic_lib.cottage import build_cottage              # noqa: E402
from litematic_lib.moongarden import build_moongarden        # noqa: E402
from litematic_lib.watchtower import build_watchtower        # noqa: E402
from litematic_lib.rocket import build_rocket                # noqa: E402
from litematic_lib.door2x2 import build_door                 # noqa: E402
from litematic_lib.airport import build_airport              # noqa: E402
from litematic_lib.police import build_police                # noqa: E402
from litematic_lib.coaster import build_coaster              # noqa: E402
from litematic_lib.render import montage, render_iso         # noqa: E402
from litematic_lib.voxel import (                            # noqa: E402
    Build, MC_1_20_4, MC_1_21_1, MC_26_1, MC_26_2, MC_26_3,
)
from litematic_lib.webexport import export_web               # noqa: E402

STRUCTURES = [
    {
        "id": "mega-coaster",
        "file": "mega_coaster.litematic",
        "builder": build_coaster,
        "background": "dusk",
        "scale": 12,
        "hero_scale": 22,
        "crop": None,
    },
    {
        "id": "regional-airport",
        "file": "regional_airport.litematic",
        "builder": build_airport,
        "background": "dusk",
        "scale": 16,
        "hero_scale": 30,
        "crop": None,
    },
    {
        "id": "police-station",
        "file": "police_station.litematic",
        "builder": build_police,
        "background": "dusk",
        "scale": 17,
        "hero_scale": 30,
        "crop": None,
    },
    {
        "id": "cottage-in-a-valley",
        "file": "cottage_in_a_valley.litematic",
        "builder": build_cottage,
        "background": "dusk",
        "scale": 13,
        "hero_scale": 27,
        "crop": (10, 16, 60, 64),
    },
    {
        "id": "twilight-watchtower",
        "file": "twilight_watchtower.litematic",
        "builder": build_watchtower,
        "background": "dusk",
        "scale": 16,
        "hero_scale": 30,
        "crop": (6, 6, 48, 48),
    },
    {
        "id": "piston-door",
        "file": "mechanical_2x2_piston_door.litematic",
        "builder": build_door,
        "background": "paper",
        "scale": 30,
        "hero_scale": 46,
        "crop": None,
    },
    {
        "id": "orbital-launch-complex",
        "file": "orbital_launch_complex.litematic",
        "builder": build_rocket,
        "background": "moonlit",
        "scale": 13,
        "hero_scale": 24,
        "crop": (8, 4, 54, 54),
    },
    {
        "id": "moonlit-shrine-garden",
        "file": "moonlit_shrine_garden.litematic",
        "builder": build_moongarden,
        "background": "night",
        "scale": 18,
        "hero_scale": 26,
        "crop": (0, 0, 46, 46),
    },
]


def crop_build(build: Build, box) -> Build | None:
    if box is None:
        return build
    x0, z0, x1, z1 = box
    sub = Build(x1 - x0 + 4, 40, z1 - z0 + 4)
    sub.cells = {
        k: v for k, v in build.cells.items()
        if x0 <= k[0] <= x1 and z0 <= k[2] <= z1
    }
    return sub


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append", help="structure id to build")
    ap.add_argument("--no-web", action="store_true")
    ap.add_argument(
        "--mc", default="26.3",
        choices=["26.3", "26.2", "26.1", "1.21.1", "1.20.4"],
        help="target Minecraft release written into the schematic metadata (default: 26.3)",
    )
    args = ap.parse_args()

    data_version = {
        "26.3": MC_26_3, "26.2": MC_26_2, "26.1": MC_26_1,
        "1.21.1": MC_1_21_1, "1.20.4": MC_1_20_4,
    }[args.mc]
    print(f"▸ target Minecraft {args.mc} (data version {data_version})")

    structures_dir = ROOT / "structures"
    preview_dir = ROOT / "preview"
    web_dir = ROOT / "web"
    for d in (structures_dir, preview_dir, web_dir):
        d.mkdir(exist_ok=True)

    selected = [s for s in STRUCTURES if not args.only or s["id"] in args.only]
    builds = []
    meta_rows = []

    for spec in selected:
        t0 = time.time()
        print(f"▸ {spec['id']}")
        build = spec["builder"]()
        build.mc_version = data_version
        file_name = spec["file"] if args.mc == "26.3" else spec["file"].replace(".litematic", f"-mc{args.mc}.litematic")
        out = structures_dir / file_name
        build.save(str(out), name=spec.get("title") or build.name, description=build.description)
        print(f"  · {len(build.cells):>7,} blocks → {out.name} ({out.stat().st_size / 1024:.0f} KB)")

        # full shot
        full = preview_dir / f"{spec['id']}.png"
        size = render_iso(build, str(full), scale=spec["scale"], ss=2, background=spec["background"])
        print(f"  · preview {full.name} {size[0]}×{size[1]}")

        # hero close-up
        sub = crop_build(build, spec["crop"])
        hero = preview_dir / f"{spec['id']}-hero.png"
        render_iso(sub, str(hero), scale=spec["hero_scale"], ss=2,
                   background=spec["background"], skyline=False)
        print(f"  · hero {hero.name}")

        builds.append((spec["id"], build.name, build.description, build))
        meta_rows.append({
            "id": spec["id"],
            "title": build.name,
            "file": file_name,
            "minecraft": args.mc,
            "data_version": data_version,
            "blocks": len(build.cells),
            "palette": len(build.palette()),
            "size": build.bounds,
            "preview": f"preview/{spec['id']}.png",
            "hero": f"preview/{spec['id']}-hero.png",
        })
        print(f"  ✓ {time.time() - t0:.1f}s")

    # contact sheet of all heroes
    heroes = [str(preview_dir / f"{s['id']}-hero.png") for s in STRUCTURES
              if (preview_dir / f"{s['id']}-hero.png").exists()]
    if len(heroes) > 1:
        montage(heroes, str(preview_dir / "all-structures.png"), cols=2, pad=28)
        print("▸ contact sheet → preview/all-structures.png")

    # web gallery
    if not args.no_web and len(selected) == len(STRUCTURES) and args.mc == "26.3":
        web_builds = []
        for sid, name, desc, build in builds:
            web_builds.append((sid, name, desc, build))
            src = structures_dir / next(s["file"] for s in STRUCTURES if s["id"] == sid)
            (web_dir / "structures").mkdir(exist_ok=True)
            shutil.copy(src, web_dir / "structures" / src.name)
        # make the JSON file names match the web folder
        payload_specs = []
        for sid, name, desc, build in web_builds:
            spec = next(s for s in STRUCTURES if s["id"] == sid)
            payload_specs.append((sid, name, desc, build))
        export_web(payload_specs, str(web_dir), title="LiteMatic · мега красивые структуры")
        # patch the "file" field used by the page for downloads
        data_path = web_dir / "structures.json"
        data = json.loads(data_path.read_text())
        for entry in data:
            spec = next(s for s in STRUCTURES if s["id"] == entry["id"])
            entry["file"] = spec["file"]
        data_path.write_text(json.dumps(data, separators=(",", ":")))
        print("▸ web gallery → web/index.html")

    (ROOT / "structures" / "index.json").write_text(json.dumps(meta_rows, indent=2), encoding="utf-8")
    print("\nDone ✨")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
