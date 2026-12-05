#!/usr/bin/env python3
"""Build the offline gallery site (site/ folder + ZIP for GitHub releases)."""
from __future__ import annotations

import json
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from build_gallery import STRUCTURES                      # noqa: E402
from litematic_lib.siteexport import export_site          # noqa: E402
from litematic_lib.voxel import MC_1_20_4, MC_26_3         # noqa: E402

SITE = ROOT / "site"
ZIP_NAME = "litematic-gallery.zip"
THUMB_DIR = ROOT / "preview"


def main() -> int:
    only = None
    args = sys.argv[1:]
    if "--only" in args:
        only = [args[args.index("--only") + 1]]

    chosen = [s for s in STRUCTURES if not only or s["id"] in only]
    structures_dir = ROOT / "structures"

    # 1. collect builds
    print(f"▸ собираю {len(chosen)} построек")
    entries = []
    for spec in chosen:
        t0 = time.time()
        build = spec["builder"]()
        build.mc_version = MC_26_3
        # make sure the .litematic exists next to us
        # always refresh: the voxel.py origin fix must apply to every file
        build.save(str(structures_dir / spec["file"]),
                   name=spec.get("title") or build.name, description=build.description)
        build.mc_version = MC_1_20_4
        legacy_name = spec["file"].replace(".litematic", "-mc1.20.4.litematic")
        build.save(str(structures_dir / legacy_name),
                   name=spec.get("title") or build.name, description=build.description)
        build.mc_version = MC_26_3
        # the site names files after the id, so publish an id-named copy as well
        id_name = structures_dir / f"{spec['id']}.litematic"
        if id_name != structures_dir / spec["file"]:
            build.save(str(id_name), name=spec.get("title") or build.name,
                       description=build.description)
            build.mc_version = MC_1_20_4
            build.save(str(structures_dir / f"{spec['id']}-mc1.20.4.litematic"),
                       name=spec.get("title") or build.name, description=build.description)
            build.mc_version = MC_26_3
        entries.append((spec["id"], build.name, build.description, build))
        print(f"  · {spec['id']:26} {len(build.cells):>7,} блоков   {time.time() - t0:.1f}s")

    # 2. write the site
    print("▸ пишу site/")
    export_site(entries, structures_dir, SITE,
                title="LiteMatic · мега красивые структуры")

    # 3. thumbnails from the rendered previews
    thumbs = SITE / "assets" / "thumbs"
    thumbs.mkdir(parents=True, exist_ok=True)
    for sid, *_ in entries:
        src = THUMB_DIR / f"{sid}.png"
        if src.exists():
            from PIL import Image
            img = Image.open(src).convert("RGB")
            img.thumbnail((320, 320), Image.LANCZOS)
            img.save(thumbs / f"{sid}.png", optimize=True)
        else:
            print(f"  ! нет превью для {sid}")

    # 4. zip it
    print(f"▸ {ZIP_NAME}")
    if (ROOT / ZIP_NAME).exists():
        (ROOT / ZIP_NAME).unlink()
    with zipfile.ZipFile(ROOT / ZIP_NAME, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(SITE.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(SITE).as_posix())
    size = (ROOT / ZIP_NAME).stat().st_size
    print(f"  · {size / 1024 / 1024:.1f} MB")

    # 5. also keep a copy inside the repo root docs for GitHub Pages style links
    total = sum(len(b.cells) for *_, b in entries)
    print(f"\nDone ✨  {len(entries)} построек · {total:,} блоков · "
          f"сайт в site/, архив {ZIP_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
