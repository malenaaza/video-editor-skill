"""Softens fine lines and skin texture in the user's photos, before they are cut out (photo Reel, paper doll, cut-out presenter).

  <face python> -I softface.py faces/*.png --out soft/ [--level light|medium] [--face-model face_landmarker.task]

Only the skin inside the face is touched: eyes, brows, lips, teeth, moles, hair and the shape of the face stay as they are, and part of the
texture is always kept, so it doesn't look airbrushed. The originals are never changed. Writes the pictures to --out with the same names, and
softface-check.png in the current folder (before and after, side by side), to look at with the user. Needs OpenCV, NumPy and MediaPipe.
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperdoll import OVAL, find_face, flat, pieces, read, soft, write  # noqa: E402

LEVELS = {"light": (0.45, 0.40), "medium": (0.65, 0.65)}           # how much of the texture, and of the lines, goes
KEEP = [[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],                 # eyes
        [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466],
        [70, 63, 105, 66, 107, 55, 65, 52, 53, 46], [300, 293, 334, 296, 336, 285, 295, 282, 283, 276],   # brows
        [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185],     # lips and mouth
        [98, 97, 2, 326, 327, 294, 278, 344, 440, 275, 4, 45, 220, 115, 48, 64]]                         # nostrils and nose tip


def soften(picture, points, level):
    """The picture (BGR or BGRA) with softer skin."""
    texture, lines = LEVELS[level]
    bgr = np.float32(picture[..., :3])
    h, w = bgr.shape[:2]
    wide = float(np.ptp(points[OVAL][:, 0]))
    skin = np.zeros((h, w), np.uint8)
    cv2.fillPoly(skin, [np.int32(points[OVAL])], 1)
    for part in KEEP:
        shape = np.zeros((h, w), np.uint8)
        cv2.fillPoly(shape, [cv2.convexHull(np.int32(points[part]))], 1)
        size = round(wide * 0.03) | 1
        skin[cv2.dilate(shape, np.ones((size, size), np.uint8)) > 0] = 0
    grey = cv2.cvtColor(np.uint8(bgr), cv2.COLOR_BGR2GRAY).astype(np.float32)
    around = cv2.GaussianBlur(grey, (0, 0), wide * 0.035)
    # moles stay: small, round and much darker than the skin beside them
    label, stats = pieces((around - grey > 16) & (skin > 0))
    moles = np.zeros((h, w), np.uint8)
    for i in range(1, len(stats)):
        _, _, bw, bh, size = stats[i]
        if size > (0.008 * wide) ** 2 and max(bw, bh) < 0.07 * wide and max(bw, bh) < 1.8 * min(bw, bh) and size > 0.5 * bw * bh:
            moles[label == i] = 1
    size = round(wide * 0.022) | 1
    skin[cv2.dilate(moles, np.ones((size, size), np.uint8)) > 0] = 0
    mask = soft(cv2.erode(skin, np.ones((round(wide * 0.02) | 1,) * 2, np.uint8)), wide * 0.015)[..., None]
    smooth = np.float32(cv2.bilateralFilter(np.uint8(bgr), 0, 22, wide * 0.02))
    out = bgr + (smooth - bgr) * texture
    # lines are thin and darker than the skin on both sides: lift them part of the way
    dip = cv2.GaussianBlur(np.maximum(cv2.GaussianBlur(grey, (0, 0), wide * 0.03) - cv2.GaussianBlur(grey, (0, 0), wide * 0.005), 0), (0, 0), wide * 0.004)
    lift = np.minimum(dip, 26) * lines
    out *= ((np.maximum(grey, 1) + lift) / np.maximum(grey, 1))[..., None]
    done = picture.copy()
    done[..., :3] = np.uint8((bgr + (out - bgr) * mask).clip(0, 255).round())
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--level", choices=LEVELS, default="light")
    ap.add_argument("--face-model", default=str(Path.home() / ".video-editor/models/face_landmarker.task"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in a.photos:
        photo = Path(name)
        if photo.resolve().parent == out.resolve():
            sys.exit("--out must be another folder: the originals are never overwritten.")
        before = read(photo)
        if before.ndim != 3:
            sys.exit(f"{photo}: a colour picture is needed.")
        view = flat(before) if before.shape[2] == 4 else before
        points = find_face(view, a.face_model)
        if points is None:
            sys.exit(f"{photo}: no face found. Leave it out.")
        after = soften(before, points, a.level)
        write(out / f"{photo.stem}.png", after)
        both = np.hstack([view, flat(after) if after.shape[2] == 4 else after])
        rows.append(cv2.resize(both, (1200, round(both.shape[0] * 1200 / both.shape[1])), interpolation=cv2.INTER_AREA))
    write("softface-check.png", np.vstack(rows))
    print(f"Wrote {len(rows)} pictures ({a.level}) to {out}, and softface-check.png (before | after): look at it with the user.")


if __name__ == "__main__":
    main()
