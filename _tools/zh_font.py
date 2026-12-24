#!/usr/bin/env python3
"""Cut the Chinese heading font down to the characters the site uses. Needs fonttools and brotli.

    python3 _tools/zh_font.py NotoSerifSC-Bold.ttf

Run after changing a Chinese heading. _tools/check.py says when it is needed.
"""
import subprocess, sys
import build

chars = "".join(sorted(build.heading_characters()))
(build.SRC / "zh-heading-characters.txt").write_text(chars, "utf-8")
subprocess.run([sys.executable, "-m", "fontTools.subset", sys.argv[1], f"--text={chars}", "--flavor=woff2",
                f'--output-file={build.ROOT / "assets/fonts/noto-serif-sc-700-site.woff2"}'], check=True)
print(len(chars), "characters")
