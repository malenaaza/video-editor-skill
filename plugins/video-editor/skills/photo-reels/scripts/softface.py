"""Softens fine lines and skin texture in the user's photos, before they are cut out (photo Reel, paper doll, cut-out presenter).

  <face python> -I softface.py faces/*.png --out soft/ [--level light|medium|none] [--makeup soft|glam] [--face-model face_landmarker.task]

Only the skin inside the face is touched: eyes, brows, lips, teeth, moles, hair and the shape of the face stay as they are, and part of the
texture is always kept, so it doesn't look airbrushed. --makeup adds lipstick, blush, eyeshadow, eyeliner and mascara that follow the face in each
expression: "soft" (rose lips, a fine line) or "glam" (red lips, smoky bronze eyes, a wing). The originals are never changed. Writes the pictures to --out with the same names, and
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
# lip, blush and eyeshadow colours (BGR) with their strength, the strength and thickness of the eyeliner, its wing, and how long the upper
# and lower lashes are
MAKEUP = {"soft": ((92, 82, 178), 0.50, (120, 115, 225), 0.20, (85, 105, 150), 0.32, 0.55, 0.011, 0.0, 0.034, 0.0),
          "glam": ((38, 22, 165), 0.78, (105, 100, 215), 0.28, (45, 62, 98), 0.55, 0.88, 0.016, 0.07, 0.046, 0.0)}
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
MOUTH = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
LIDS = [[133, 173, 157, 158, 159, 160, 161, 246, 33], [362, 398, 384, 385, 386, 387, 388, 466, 263]]     # from the nose outwards
UNDER = [[133, 155, 154, 153, 145, 144, 163, 7, 33], [362, 382, 381, 380, 374, 373, 390, 249, 263]]
BROWS = [[55, 65, 52, 53, 46], [285, 295, 282, 283, 276]]                                                # their lower edge, the same way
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


def make_up(picture, points, look):
    """The picture with makeup: the light and texture of the skin stay, only its colour changes."""
    lip, lip_much, blush, blush_much, shade, shade_much, liner, thick, wing, lash, lower = MAKEUP[look]
    h, w = picture.shape[:2]
    wide = float(np.ptp(points[OVAL][:, 0]))
    out = np.float32(picture[..., :3])

    def area(shape):
        mask = np.zeros((h, w), np.uint8)
        cv2.fillPoly(mask, [np.int32(np.round(shape))], 1, cv2.LINE_8)
        return np.float32(mask)

    def tint(mask, colour, much, dark=1.0):                         # the colour, with the light of the skin under it
        nonlocal out
        base = cv2.cvtColor(np.uint8(out.clip(0, 255)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        on = mask > 0.5
        level = np.median(base[on]) if on.any() else 128.0
        painted = np.float32(colour) * ((base / max(1.0, level)) ** dark)[..., None]
        out += (painted.clip(0, 255) - out) * (mask * much)[..., None]

    eyes = np.maximum(area(points[KEEP[0]]), area(points[KEEP[1]]))
    for lid, under, brow, cheek, side in zip(LIDS, UNDER, BROWS, (50, 280), (-1, 1)):
        y, x = np.mgrid[:h, :w]
        dx, dy = x - (points[cheek][0] + side * 0.03 * wide), y - points[cheek][1] - 0.01 * wide
        slope = dx * 0.90 - side * dy * 0.44, side * dx * 0.44 + dy * 0.90                               # up towards the ear
        tint(np.exp(-(slope[0] / (0.13 * wide)) ** 2 - (slope[1] / (0.075 * wide)) ** 2).astype(np.float32), blush, blush_much)
        low, high = points[lid], points[brow]
        reach = np.stack([np.interp(np.linspace(0, 1, len(lid)), np.linspace(0, 1, len(brow)), high[:, i]) for i in (0, 1)], axis=1)
        for part, much in ((0.62, 0.55), (0.38, 0.75)):             # stronger near the lashes
            fold = low + (reach - low) * part
            fold[-1] = low[-1] + (side * 0.035 * wide, -0.03 * wide)
            tint(soft(area(np.vstack([low, fold[::-1]])), wide * 0.014) * (1 - eyes), shade, shade_much * much, 0.8)
        # the line sits on the lashes: fine at the nose, thicker outwards
        big = 4
        line = np.zeros((h * big, w * big), np.uint8)
        path = np.stack([np.interp(np.linspace(0, len(low) - 1, 60), np.arange(len(low)), low[:, i]) for i in (0, 1)], axis=1)
        for i in range(8, 59):
            cv2.line(line, *(tuple(int(v * big) for v in path[j]) for j in (i, i + 1)), 1, max(1, round(thick * wide * big * (0.35 + 0.65 * i / 59))), cv2.LINE_8)
        if wing:
            end, half = path[-1], thick * wide * 0.5
            tip = end + (side * wing * wide, -0.55 * wing * wide)
            cv2.fillPoly(line, [np.int32(np.array([path[-9] + (0, -half), tip, end + (0, half)]) * big)], 1)
        line = soft(cv2.resize(np.float32(line), (w, h), interpolation=cv2.INTER_AREA), max(0.5, wide * 0.002))
        out += (np.float32([22, 20, 26]) - out) * (line * liner)[..., None]
        # mascara: curved lashes, thick at the root and fine at the tip, longer and more open outwards
        hairs = np.zeros((h * big, w * big), np.uint8)
        for ids, long, up, count in ((lid, lash, -1, 19), (under, lower, 1, 11)):
            if not long:
                continue
            at = np.linspace(2.4, len(ids) - 1.1, count)
            roots = np.stack([np.interp(at, np.arange(len(ids)), points[ids][:, i]) for i in (0, 1)], axis=1)
            for n, root in enumerate(roots):
                u = n / (count - 1)
                size = long * wide * (0.45 + 0.55 * u ** 0.8) * (0.8, 1.0, 0.88)[n % 3]
                open_ = np.radians(8 + 58 * u + (4, -3, 0)[n % 3])                    # from almost upright by the nose to sideways
                aim, curl = np.array([side * np.sin(open_), up * np.cos(open_)]), np.array([0, up * 0.3 * size])
                steps = [root + aim * size * v + curl * v * v for v in np.linspace(0, 1, 8)]
                for v in range(7):
                    cv2.line(hairs, *(tuple(int(q * big) for q in steps[j]) for j in (v, v + 1)), 1, max(1, round(0.0046 * wide * big * (1 - v / 8))), cv2.LINE_8)
        hairs = cv2.resize(np.float32(hairs), (w, h), interpolation=cv2.INTER_AREA)
        out += (np.float32([18, 16, 20]) - out) * (soft(hairs, max(0.4, wide * 0.0012)) * min(0.9, liner + 0.25))[..., None]
    lips = area(points[LIPS]) * (1 - area(points[MOUTH]))
    tint(soft(lips, wide * 0.006) * (1 - soft(area(points[MOUTH]), wide * 0.003)), lip, lip_much, 0.9)
    done = picture.copy()
    done[..., :3] = np.uint8(out.clip(0, 255).round())
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--level", choices=[*LEVELS, "none"], default="light")
    ap.add_argument("--makeup", choices=MAKEUP)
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
        after = before if a.level == "none" else soften(before, points, a.level)
        if a.makeup:
            after = make_up(after, points, a.makeup)
        write(out / f"{photo.stem}.png", after)
        both = np.hstack([view, flat(after) if after.shape[2] == 4 else after])
        rows.append(cv2.resize(both, (1200, round(both.shape[0] * 1200 / both.shape[1])), interpolation=cv2.INTER_AREA))
    write("softface-check.png", np.vstack(rows))
    print(f"Wrote {len(rows)} pictures ({a.level}{", " + a.makeup + " makeup" if a.makeup else ""}) to {out}, and softface-check.png (before | after): look at it with the user.")


if __name__ == "__main__":
    main()
