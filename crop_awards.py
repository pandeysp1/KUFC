#!/usr/bin/env python3
"""Face-aware crops for the player award portraits.

Uses YuNet (OpenCV) to find faces inside the award posters, then frames the
chosen player head-and-shoulders with room for the trophy beneath.
"""
import pathlib

import cv2
import numpy as np
from PIL import Image

ROOT = pathlib.Path("/home/user")
IG = ROOT / "assets" / "ig"
OUT = ROOT / "assets" / "img"
MODEL = "/tmp/yunet.onnx"

PLANS = {
    # name: (source poster, which face, horizontal bias, output file)
    "award-striker": ("2026-11-22-future-six-u13-champions__1.jpg", 0, 0.00),
    "award-gk": ("2026-11-22-future-six-u13-champions__2.jpg", 0, 0.00),
    "award-pair": ("2026-10-17-elite5s-champions__1.jpg", 1, 0.00),
    "award-defender": ("2025-04-14-wakad-premier-runnersup__1.jpg", 0, 0.00),
    "award-sundaygk": ("2025-06-08-sunday-league-runnersup__1.jpg", 1, 0.00),
}

det = cv2.FaceDetectorYN_create(MODEL, "", (320, 320), 0.55, 0.35, 5000)


def detect(path: pathlib.Path):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    small = im.copy()
    small.thumbnail((1400, 1400), Image.LANCZOS)
    bgr = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2BGR)
    det.setInputSize((bgr.shape[1], bgr.shape[0]))
    _, faces = det.detect(bgr)
    out = []
    if faces is not None:
        sx, sy = W / bgr.shape[1], H / bgr.shape[0]
        for f in faces:
            x, y, w, h = f[:4]
            score = float(f[-1])
            cx, cy = (x + w / 2) * sx, (y + h / 2) * sy
            if cy < H * 0.10 or cy > H * 0.90:
                continue           # poster header / footer text
            out.append((score, cx, cy, w * sx, h * sy))
    out.sort(key=lambda t: (t[2], -t[0]))     # top of frame first, then confidence
    return im, out


def crop_one(name: str, src: str, pick: int) -> None:
    im, faces = detect(IG / src)
    W, H = im.size
    if not faces:
        print("%-16s no face -> centre crop" % name)
        cx, cy, fw = W * 0.5, H * 0.34, W * 0.22
    else:
        score, cx, cy, fw, fh = faces[min(pick, len(faces) - 1)]
        print("%-16s faces=%d  pick=%d score=%.2f  face=%.0fpx" % (name, len(faces), pick, score, fw))

    side = max(fw * 3.0, min(W, H) * 0.40)
    side = min(side, min(W, H) * 0.86)
    left = cx - side / 2
    top = cy - side * 0.36                 # head above centre, trophy room below
    left = max(0, min(left, W - side))
    top = max(0, min(top, H - side))
    c = im.crop((int(left), int(top), int(left + side), int(top + side)))
    c = c.resize((440, 440), Image.LANCZOS)
    p = OUT / (name + ".jpg")
    c.save(p, "JPEG", quality=56, optimize=True, progressive=True)
    print("   -> %s  %d KB" % (p.name, p.stat().st_size // 1024))


for name, (src, pick, _bias) in PLANS.items():
    crop_one(name, src, pick)
