#!/usr/bin/env python3
"""Make the web versions of the product renderings. Needs Pillow with AVIF support.

    python3 _tools/images.py FOLDER_WITH_ORIGINAL_PNG_FILES

Run only when an original changes. The originals are not kept in this repository.
"""
import sys
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "assets" / "img"
NAMES = {"lights": "snowbot-static-lights-gamma.png", "still": "snowbot-static-gamma.png",
         "clearing": "snowbot-clearing-gamma.png"}
for name, source in NAMES.items():
    original = Image.open(Path(sys.argv[1]) / source).convert("RGB")
    for width in (640, 960, 1280, 1672):
        image = original.resize((width, round(width * original.height / original.width)), Image.LANCZOS)
        image.save(OUT / f"snowbot-{name}-{width}.avif", quality=52, speed=4)
        image.save(OUT / f"snowbot-{name}-{width}.webp", quality=72, method=6)
        image.save(OUT / f"snowbot-{name}-{width}.jpg", quality=74, optimize=True, progressive=True)
