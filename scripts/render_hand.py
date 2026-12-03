"""Turn raw Ductus line renders into transparent note images (the only handwriting that is committed).

The raw renders come from Ductus with a private style profile that stays on the author's machine:
    python scripts/render_hand.py RAW_DIR   # RAW_DIR/<name>/<name>.png, one line of handwriting each
Only the finished images in docs/hand/ are added to git. Names and texts are in scripts/hand_notes.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
COLOURS = {"light": (27, 26, 24), "dark": (239, 234, 224)}


def process(src: Path):
    im = np.asarray(Image.open(src).convert("L")).astype(float)
    bg = np.percentile(im, 99)
    ink = im.min()
    a = np.clip((bg - im) / max(bg - ink, 1), 0, 1)
    a = np.clip((a - 0.12) / 0.7, 0, 1) ** 0.8
    ys, xs = np.where(a > 0.25)
    pad = 10
    y0, y1, x0, x1 = max(ys.min() - pad, 0), ys.max() + pad, max(xs.min() - pad, 0), xs.max() + pad
    return a[y0:y1, x0:x1]


def main():
    raw = Path(sys.argv[1])
    notes = json.loads((ROOT / "scripts/hand_notes.json").read_text())
    out = ROOT / "docs/hand"
    out.mkdir(parents=True, exist_ok=True)
    for key, text in notes.items():
        src = raw / key / f"{key}.png"
        if not src.exists():
            continue
        a = process(src)
        for cname, rgb in COLOURS.items():
            alpha = Image.fromarray((a * 255).astype(np.uint8), "L").resize((a.shape[1] // 3, a.shape[0] // 3), Image.LANCZOS)
            layer = Image.new("RGBA", alpha.size, rgb + (0,))
            layer.putalpha(alpha)
            layer.save(out / f"{key}-{cname}.png", optimize=True)
        print(key, text, a.shape)


if __name__ == "__main__":
    main()
