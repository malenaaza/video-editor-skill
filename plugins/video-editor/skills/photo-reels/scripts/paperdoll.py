"""The paper doll: the presenter's real face, big, on a small drawn body that walks, waves and points (PhotoReel's doll scenes).

  <face python> -I paperdoll.py bodies.jpg --faces cut/ --names talking,surprised,worried,smiling,pointing,laughing
                                --to <remotion project>/public/photoreel [--poses stand,wave,point,walk1,walk2,hips]
                                [--head 0.31] [--chin 0.07] [--skip pointing] [--outfit work] [--reach hang,slip]
                                [--face-model face_landmarker.task]

bodies.jpg is one picture from an image generator: the same headless body and outfit in several poses, well apart, on a plain background
(the prompt is in references/photo-reel.md). --poses names them in reading order; "stand" must be there. The faces are the cut-outs that
photoreel.py uses (cutout.py; same names, same order). --skip leaves out a face that doesn't work alone, such as one with a hand over the hair.

Every body comes out the same height with its collar in the same place, and every head the same size with its chin on the collar, so any
face goes on any pose. The head keeps the face, the ears and the hair down to about the chin; neck, clothes and hands go. Image generators
often draw two walking poses that are almost the same, so the step between them (legs together, one foot up) is put together from "stand".
--head: the width of the face as a part of the body's height. --chin: how far the chin covers the collar (more for a hood).

--outfit adds a second set of clothes to a doll that is already there: run it again with the other bodies' picture and a name for them. The
scenes can then use "outfit", and the doll can change clothes.

--own-faces, with --outfit: these faces (the same expressions, for example with makeup) belong to this outfit only; the others keep theirs.

--reach: the poses that hang by their hands ("hang" with both arms up, "slip" with one). The head is so big that it would hide the hands, so
their arms are made longer until the hands are above the hair; doll.json says where the hands are, for the helicopter scene.

The head stays straight, except in "point" ("tilts" in doll.json, in degrees) and "slip", where it leans away from the raised arm.

Writes doll.json and the pictures to --to, and paperdoll-check.png to look at. Needs OpenCV, NumPy and MediaPipe (the face environment).
"""
import argparse
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

W, H = 760, 1560                    # the canvas of every picture
NECK = (380, 560)                   # the middle of the collar's top edge
TALL = 945                          # from the collar to the soles
LEAN = ("point",)                   # the head leans away from the raised arm in these poses; the others stay straight
HANG = 17                           # the same for "slip": the helicopter scene does it (PhotoReel.tsx), here only for the check picture
LINE = 7                            # the white outline
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132,
        93, 234, 127, 162, 21, 54, 103, 67, 109]


def lab(bgr):
    return cv2.cvtColor(np.float32(bgr) / 255, cv2.COLOR_BGR2LAB)


def far(colours, one):
    return np.sqrt(((colours - np.float32(one)) ** 2).sum(-1))


def pieces(mask):
    """(labels, stats) of the connected parts; part 0 is the rest."""
    _, label, stats, _ = cv2.connectedComponentsWithStats(np.uint8(mask), connectivity=8)
    return label, stats


def soft(mask, size=0.9):
    return cv2.GaussianBlur(np.float32(mask), (0, 0), size)


# ---- the bodies -----------------------------------------------------------------------------------------------------

def cut_bodies(sheet, poses):
    """The bodies on the sheet as BGRA pictures, by pose, in reading order."""
    h, w = sheet.shape[:2]
    colours = lab(cv2.medianBlur(sheet, 3))
    rim = max(4, min(h, w) // 60)
    ring = np.concatenate([colours[:rim].reshape(-1, 3), colours[-rim:].reshape(-1, 3), colours[:, :rim].reshape(-1, 3), colours[:, -rim:].reshape(-1, 3)])
    wall = np.median(ring, axis=0)
    if np.percentile(far(ring, wall), 90) > 12:
        sys.exit("The background of the bodies' picture isn't plain: ask for a plain light background, with no shadows.")
    apart = far(colours, wall)
    label, stats = pieces(apart < 7)
    edge = set(np.unique(np.concatenate([label[0], label[-1], label[:, 0], label[:, -1]]))) - {0}
    back = np.zeros((h, w), bool)
    for i in range(1, len(stats)):                                  # the background, and the gaps between an arm and the body
        x, y, bw, bh, size = stats[i]
        if i in edge or (size > h * w / 60000 and np.median(apart[y:y + bh, x:x + bw][label[y:y + bh, x:x + bw] == i]) < 4.5):
            back |= label == i
    body = cv2.morphologyEx(np.uint8(~back), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    label, stats = pieces(body)
    big = [i for i in range(1, len(stats)) if stats[i][4] > 0.25 * stats[1:, 4].max()]
    if len(big) != len(poses):
        sys.exit(f"{len(big)} bodies found in the picture and {len(poses)} poses named: {', '.join(poses)}. The bodies must not touch; "
                 "name the poses that are there with --poses, in reading order.")
    rows = []                                                       # reading order: rows from the top, each from the left
    for i in sorted(big, key=lambda i: stats[i][1] + stats[i][3] / 2):
        middle = stats[i][1] + stats[i][3] / 2
        if rows and middle - rows[-1][0] < 0.4 * stats[i][3]:
            rows[-1][1].append(i)
        else:
            rows.append((middle, [i]))
    out = {}
    for pose, i in zip(poses, [i for _, row in rows for i in sorted(row, key=lambda i: stats[i][0])]):
        x, y, bw, bh, _ = stats[i]
        x0, y0, x1, y1 = max(0, x - 5), max(0, y - 5), min(w, x + bw + 5), min(h, y + bh + 5)
        shape = cv2.erode(np.uint8(label[y0:y1, x0:x1] == i), np.ones((3, 3), np.uint8))
        out[pose] = np.dstack([sheet[y0:y1, x0:x1], np.uint8(soft(shape, 0.8) * 255)])
    return out


def collar(body):
    """(x, y) of the middle of the collar's top edge: from the chest up along the body's outline, leaving raised arms at the sides."""
    solid = cv2.morphologyEx(np.uint8(body[..., 3] > 128), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    h, w = solid.shape

    def runs(y):
        edge = np.flatnonzero(np.diff(np.concatenate([[0], np.int8(solid[y]), [0]])))
        return list(zip(edge[::2], edge[1::2] - 1))

    y = int(0.3 * h)
    left, right = max(runs(y) or [(0, w - 1)], key=lambda r: r[1] - r[0])
    x, spans = (left + right) / 2, {}
    while y >= 0:
        under = [r for r in runs(y) if r[0] <= right and r[1] >= left]
        if not under:
            break
        left, right = min(under, key=lambda r: 0 if r[0] <= x <= r[1] else min(abs(r[0] - x), abs(r[1] - x)))
        if right - left < 0.6 * w:                                  # with the arms joined, the middle can be anywhere
            x = 0.9 * x + 0.1 * (left + right) / 2
        spans[y] = (left, right)
        y -= 1
    if not spans:
        return None
    top = y + 1
    left, right = spans[min(top + round(0.02 * h), max(spans))]
    return (left + right) / 2, top


def same_collar(body, stand, at, width):
    """(likeness, x, y) of the standing pose's collar in another pose, drawn smaller or leaning: its top edge's middle."""
    half, small = round(0.85 * width), min(1.0, 40 / max(1, width))
    pad = half + 4
    page = lambda b: cv2.copyMakeBorder(flat(b), pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(200, 200, 200))
    x, y = round(at[0]) + pad, round(at[1]) + pad
    crop = page(stand)[y - round(0.3 * width):y + round(1.1 * width), x - half:x + half]
    where = cv2.resize(page(body), None, fx=small, fy=small, interpolation=cv2.INTER_AREA)
    best = (-1.0, 0.0, 0.0)
    for size in (0.7, 0.78, 0.86, 0.93, 1.0, 1.07):
        for turn in range(-24, 25, 8):
            h, w = crop.shape[:2]
            k = small * size
            tw, th = round(w * k), round(h * k)
            move = cv2.getRotationMatrix2D((w / 2, h / 2), -turn, k) + np.float32([[0, 0, tw / 2 - w / 2], [0, 0, th / 2 - h / 2]])
            piece = cv2.warpAffine(crop, move, (tw, th), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
            if tw >= where.shape[1] or th >= where.shape[0]:
                continue
            _, like, _, (px, py) = cv2.minMaxLoc(cv2.matchTemplate(where, piece, cv2.TM_CCOEFF_NORMED))
            if like > best[0]:
                tx, ty = move @ np.float32([half, round(0.3 * width), 1])
                best = float(like), float((px + tx) / small - pad), float((py + ty) / small - pad)
    return best


def place(body, at, scale):
    move = np.float32([[scale, 0, NECK[0] - at[0] * scale], [0, scale, NECK[1] - at[1] * scale]])
    ready = np.float32(body)
    ready[..., :3] *= ready[..., 3:] / 255                          # so the old background doesn't bleed into the edge
    out = cv2.warpAffine(ready, move, (W, H), flags=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC).clip(0, 255)
    out[..., :3] = (out[..., :3] / np.maximum(out[..., 3:], 1) * 255).clip(0, 255)
    return np.uint8(out)


def waist(body, line=False):
    """(y, x0, x1, colour) where the lower garment starts under the upper one, or None (a dress, a jumpsuit).
    line: when both have the same colour (pyjamas, a tracksuit), it is the drawn line of the jacket's lower edge."""
    colours, x = lab(body[..., :3]), NECK[0]
    solid = body[..., 3] > 128

    def column(a, b):                                               # its colour down the middle; None between two open legs
        on = solid[a:b, x - 25:x + 26]
        return np.median(colours[a:b, x - 25:x + 26][on], axis=0) if on.mean() > 0.7 else None

    def change(above, below):
        return 0.0 if above is None or below is None else float(np.linalg.norm(below - above))

    ys = range(NECK[1] + int(0.2 * TALL), NECK[1] + int(0.6 * TALL), 3)
    jump = [change(column(y - 60, y - 20), column(y + 8, y + 40)) for y in ys]
    if line:
        grey = cv2.cvtColor(flat(body), cv2.COLOR_BGR2GRAY).astype(np.float32)
        dark = cv2.GaussianBlur(grey, (0, 0), 12) - grey > 14
        rows = {y: dark[y - 10:y + 11, x - 55:x + 56].any(axis=0).mean() for y in range(ys[0], ys[-1])}
        best = max(rows.values())
        if best < 0.8:
            return None
        found = [y for y, much in rows.items() if much > best - 0.03]
        y = round(float(np.mean([q for q in found if q > found[-1] - 20]))) + 4
        colour = column(y + 8, y + 40)
        if colour is None:
            return None
    elif max(jump) < 22:
        return None
    else:
        y = [y for y, j in zip(ys, jump) if j > 0.8 * max(jump)][-1]
        colour = column(y + 8, y + 40)
    under = solid & (far(colours, colour) < 30)
    wide = under[:, x - 60:x + 61].mean(axis=1) > 0.6
    if not line:
        y = next((q for q in range(y - 60, y + 60) if wide[q:q + 6].all()), y)
    row = cv2.morphologyEx(np.uint8(under[y + 6:y + 18].mean(axis=0) > 0.5)[None], cv2.MORPH_CLOSE, np.ones((1, 13), np.uint8))
    label, _ = pieces(row)                                          # the part in the middle, without the hands beside it
    xs = np.flatnonzero((label[0] == label[0, x]) & (row[0] > 0))
    return (y, int(xs[0]), int(xs[-1]), colour) if len(xs) > 40 else None


def middle_step(walk, stand, line=False):
    """The step between two strides: the walking pose above the waist, the standing legs below, one foot up. None if it can't be done."""
    a, b = waist(walk, line), waist(stand, line)
    if a is None or b is None:
        return None
    (y, x0, x1, _), (sy, sx0, sx1, cloth) = a, b
    if line:                                                        # the cuffs beside the hips have the trousers' colour: measure under the hands
        xs = np.flatnonzero(stand[sy + int(0.16 * TALL), :, 3] > 128)
        sx0, sx1 = max(sx0, int(xs[0])), min(sx1, int(xs[-1]))
    middle, k = (sx0 + sx1) // 2, (x1 - x0) / (sx1 - sx0)
    if not 0.6 < k < 1.5:
        return None
    legs = stand.copy()
    legs[:sy + 14] = 0
    rows, cols = np.mgrid[:H, :W]
    # beside the hips there are hands: up there keep only the garment, with its drawn line
    hips = (legs[..., 3] > 128) & (far(lab(legs[..., :3]), cloth) < 30) & (np.abs(cols - middle) < 0.2 * TALL)
    if line:
        # everything between the outer edges, side stripes too; a little wider at the waist
        spare = 3 + 5 * np.clip(1 - (rows - sy) / (0.16 * TALL), 0, 1)
        band = (cols > sx0 - spare) & (cols < sx1 + spare)
        hips = (legs[..., 3] > 128) & band
    label, stats = pieces(cv2.morphologyEx(np.uint8(hips), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
    hips = cv2.morphologyEx(np.uint8(np.isin(label, 1 + np.flatnonzero(stats[1:, 4] > 0.2 * stats[1:, 4].max()))), cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    hips = cv2.dilate(hips, np.ones((9, 9), np.uint8)) > 0
    if line:
        hips &= band
    legs[(rows < sy + 0.27 * TALL) & ~hips] = 0
    tall = (NECK[1] + TALL - y + 24) / (NECK[1] + TALL - sy)
    out = np.zeros((H, W, 4), np.float32)

    def over(top):
        nonlocal out
        alpha = np.float32(top[..., 3:]) / 255
        out = np.dstack([top[..., :3] * alpha + out[..., :3] * (1 - alpha), 255 * (alpha + out[..., 3:] / 255 * (1 - alpha))])

    for left, angle, side, up in ((True, 2.5, 7, 0.058 * TALL), (False, -2.5, -7, 24)):
        leg = legs.copy()
        leg[:, middle:] = leg[:, middle:] if not left else 0
        if not left:
            leg[:, :middle] = 0
        turn = np.deg2rad(angle)
        c, s = np.cos(turn), np.sin(turn)
        cx, cy = (x0 + x1) / 2 + side, y - up
        move = np.float32([[c * k, -s * tall, cx - c * k * middle + s * tall * sy], [s * k, c * tall, cy - s * k * middle - c * tall * sy]])
        over(cv2.warpAffine(leg, move, (W, H), flags=cv2.INTER_LINEAR))
    top = walk.copy()
    if not line:
        top[y + 1:, max(0, x0 - 7):x1 + 8] = 0
    else:                                                           # along the jacket's edge, which curves
        grey = cv2.cvtColor(flat(walk), cv2.COLOR_BGR2GRAY).astype(np.float32)
        dark = np.clip(cv2.GaussianBlur(grey, (0, 0), 8) - grey, 0, 40)[y - 24:y + 15, x0:x1 + 1]
        best, back = dark[:, 0].copy(), np.zeros(dark.shape, int)    # the darkest path from side to side, one pixel up or down at a time
        for c in range(1, dark.shape[1]):
            steps = np.stack([np.r_[-1e9, best[:-1]] - 2, best, np.r_[best[1:], -1e9] - 2])
            back[:, c] = np.argmax(steps, axis=0) - 1
            best = steps.max(axis=0) + dark[:, c]
        last = np.zeros(dark.shape[1])
        r = int(np.argmax(best))
        for c in range(dark.shape[1] - 1, -1, -1):
            last[c] = y - 24 + r + 2
            r = int(np.clip(r + back[r, c], 0, len(dark) - 1))
        last = np.pad(last, (min(7, x0), 7), mode="edge")
        part = top[:, max(0, x0 - 7):x1 + 8]
        part[rows[:, :part.shape[1]] > last[None] + 1] = 0
    label, stats = pieces(top[..., 3] > 128)                        # what is left of the old legs
    colours = lab(top[..., :3])
    for i in range(1, len(stats)):
        if stats[i][4] < 800 or (stats[i][1] > y + 0.12 * TALL) or (stats[i][1] >= y and far(np.median(colours[label == i], axis=0), a[3]) < 20):
            top[label == i] = 0
    top[(rows > y + 0.2 * TALL)] = 0
    over(top)
    rgb, alpha = out[..., :3], out[..., 3:]
    return np.uint8(np.dstack([(rgb * 255 / np.maximum(alpha, 1)).clip(0, 255), alpha]))


def skirt(body):
    """(its lowest row in each column, -1 outside it; its left and right edge) for a dress or a skirt with bare legs below, or None."""
    solid, at = body[..., 3] > 128, NECK[1] + int(0.45 * TALL)
    patch = solid[at - 30:at + 30, NECK[0] - 25:NECK[0] + 26]
    if patch.mean() < 0.7:
        return None
    colours = lab(body[..., :3])
    cloth = np.median(colours[at - 30:at + 30, NECK[0] - 25:NECK[0] + 26][patch], axis=0)
    on = cv2.morphologyEx(np.uint8(solid & (far(colours, cloth) < 30)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    on[:at - 30] = 0
    label, _ = pieces(cv2.morphologyEx(on, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    if not label[at, NECK[0]]:
        return None
    on = label == label[at, NECK[0]]
    low = np.where(on.any(axis=0), H - 1 - on[::-1].argmax(axis=0), -1)
    end = int(low.max())
    low[low < end - 0.08 * TALL] = -1                               # a sleeve beside it
    xs = np.flatnonzero(low > 0)
    if not NECK[1] + 0.5 * TALL < end < NECK[1] + 0.88 * TALL or len(xs) < 40:
        return None
    return low, int(xs[0]), int(xs[-1])


def skirt_step(walk):
    """The same step for a dress: the walking pose with its own legs brought together from the knees, the back foot up. None if it can't be done."""
    found = skirt(walk)
    if found is None:
        return None
    low, x0, x1 = found
    on = np.flatnonzero(low > 0)                                    # a leg's dark line touching the hem isn't the hem
    smooth = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(low[on], 15, mode="edge"), 31), axis=1)
    low = low.copy()
    low[on] = np.minimum(low[on], smooth)
    rows, cols = np.mgrid[:H, :W]
    first, hem = int(low[low > 0].min()), int(low.max()) + 6
    edge = np.where(low > 0, low + 5, first - 0.03 * TALL)          # with the drawn line of the hem
    solid = (walk[..., 3] > 128) & (rows > edge[None]) & (cols > x0 - 0.3 * TALL) & (cols < x1 + 0.3 * TALL)
    split, apart = np.full(H, -1.0), 0                              # between the legs, row by row
    foot = int(np.flatnonzero(solid.any(axis=1))[-1])
    for y in range(hem, foot - int(0.13 * TALL)):
        xs = np.flatnonzero(solid[y])
        gaps = np.flatnonzero(np.diff(xs) > 2) if len(xs) else []
        if len(gaps) == 1:
            split[y] = xs[gaps[0] + 1] - 2                          # the front leg's edge
            apart = apart or y
    if not apart or apart > hem + 0.12 * TALL:
        return None
    grey = cv2.cvtColor(flat(walk), cv2.COLOR_BGR2GRAY).astype(np.float32)
    dark, at = cv2.GaussianBlur(grey, (0, 0), 8) - grey, int(split[apart])
    for y in range(apart - 1, -1, -1):                              # higher up the front leg is over the back one: follow its drawn line
        near = dark[y, at - 3:at + 4] - 2 * np.abs(np.arange(-3, 4))
        if y > first and near.max() > 12:
            at += int(np.argmax(near)) - 3
        split[y] = at
    split[:apart] = cv2.GaussianBlur(np.float32(split[:apart])[:, None], (1, 9), 0)[:, 0] - 2
    label, _ = pieces(solid & (rows >= apart))
    row = np.flatnonzero(solid[apart])
    back, front = label == label[apart, row[0]], label == label[apart, row[-1]]
    if (back & front).any():
        return None
    above = solid & (rows < apart)
    clear = rows > edge[None] + 9                                   # without the hem's line, which would move with the leg
    near = (rows < apart + 16) & (cols >= split[:, None] - 5)  # nor the front leg's
    back, front = (back | (above & (cols < split[:, None]))) & clear & ~near, front | (above & (cols >= split[:, None]))
    out = np.zeros((H, W, 4), np.float32)
    for leg, up, over in ((back, 0.04 * TALL, 0.022 * TALL), (front, 0, 0)):
        soles = int(np.flatnonzero(leg.any(axis=1))[-1])
        ankle = soles - int(0.13 * TALL)
        centre = lambda y: float(np.flatnonzero(leg[y]).mean())
        goal = 0.85 * (centre(apart + 6) - centre(ankle))           # the ankle goes under its knee; the foot keeps its shape
        shift = over + goal * np.clip((rows + up - apart) / (ankle - apart), 0, 1)
        part = np.float32(walk) * (cv2.dilate(np.uint8(leg), np.ones((5, 5), np.uint8)) > 0)[..., None]
        part[..., :3] *= part[..., 3:] / 255
        part = cv2.remap(part, np.float32(cols - shift), np.float32(rows + up), cv2.INTER_LINEAR)
        out = part + out * (1 - part[..., 3:] / 255)
    body = np.float32(walk)
    body[..., 3] *= np.clip(edge[None] - rows + 0.5, 0, 1)
    under = ((out[..., 3] > 128) & (rows > edge[None]) & (rows < edge[None] + 16)).sum(axis=0) > 5
    scraps = ~(cv2.erode(np.uint8(under)[None], np.ones((1, 3), np.uint8))[0] > 0) & (low > 0)
    old = ((walk[..., 3] > 128) & (rows > edge[None] + 3) & (rows < edge[None] + 12)).sum(axis=0) > 5
    scraps &= cv2.dilate(np.uint8(old)[None], np.ones((1, 7), np.uint8))[0] > 0  # only where there was a leg
    line = cv2.erode(np.uint8(grey < 90), np.ones((2, 5), np.uint8))            # where no leg goes on below, keep only the hem's drawn line
    line = cv2.dilate(line, np.ones((2, 5), np.uint8)) > 0
    body[..., 3][scraps[None] & (rows > low[None] + 1) & ~line] = 0
    body[..., :3] *= body[..., 3:] / 255
    out = body + out * (1 - body[..., 3:] / 255)
    label, stats = pieces(out[..., 3] > 40)
    out[label != 1 + int(np.argmax(stats[1:, 4]))] = 0              # crumbs
    return np.uint8(np.dstack([out[..., :3] * 255 / np.maximum(out[..., 3:], 1), out[..., 3]]).clip(0, 255))


def reach(body):
    """Lengthens the raised arms of a hanging pose until the hands are above the hair: (picture, [[x, y] of each hand])."""
    arms = np.uint8(body[:NECK[1] + 6, :, 3] > 60)
    arms[:, NECK[0] - 30:NECK[0] + 31] = 0                          # the collar joins the two arms
    label, stats = pieces(arms)
    out, grips = body.copy(), []
    out[:NECK[1]] = 0
    far_up, side = 0.45 * TALL, 0.235 * TALL                        # where a hand goes, from the collar
    for i in range(1, len(stats)):
        x, y, bw, bh, _ = stats[i]
        if NECK[1] - y < 0.12 * TALL:
            out[:NECK[1]][label[:NECK[1]] == i] = body[:NECK[1]][label[:NECK[1]] == i]                 # the collar's edge
            continue
        part = np.zeros_like(body)
        part[:NECK[1] + 6][label == i] = body[:NECK[1] + 6][label == i]
        fist = y + 0.034 * TALL
        middle = lambda row: float(np.flatnonzero(label[int(row)] == i).mean())
        root, hand = np.float32([middle(NECK[1] - 3), NECK[1]]), np.float32([middle(fist), fist])
        wrist = root + (hand - root) * (1 - 0.052 * TALL / np.linalg.norm(hand - root))
        goal = np.float32([NECK[0] + (side if hand[0] > NECK[0] else -side), NECK[1] - far_up])
        way, new = (hand - root) / np.linalg.norm(hand - root), (goal - root) / np.linalg.norm(goal - root)
        end = goal - new * np.linalg.norm(hand - wrist)
        long = np.linalg.norm(end - root) / np.linalg.norm(wrist - root)
        frame = lambda d: np.float32([[d[0], -d[1]], [d[1], d[0]]])    # columns: along the arm, across it
        for stretch, start, at, keep in ((long, root, root, -1), (1, wrist, end, 1)):
            m = frame(new) @ np.diag(np.float32([stretch, 1])) @ frame(way).T
            rows, cols = np.mgrid[:H, :W]
            along = (cols - wrist[0]) * way[0] + (rows - wrist[1]) * way[1]
            half = np.float32(part)
            half[(along * keep) < -2] = 0
            half[..., :3] *= half[..., 3:] / 255
            moved = cv2.warpAffine(half, np.float32(np.column_stack([m, at - m @ start])), (W, H), flags=cv2.INTER_LINEAR)
            alpha = moved[..., 3:] / 255
            old = np.float32(out)
            whole = alpha + old[..., 3:] / 255 * (1 - alpha)
            colour = (moved[..., :3] + old[..., :3] * old[..., 3:] / 255 * (1 - alpha)) / np.maximum(whole, 1e-4)
            out = np.uint8(np.dstack([colour, whole * 255]).clip(0, 255))
        grips.append([round(float(goal[0]), 1), round(float(goal[1]), 1)])
    return out, sorted(grips)


# ---- the heads ------------------------------------------------------------------------------------------------------

def find_face(bgr, model):
    """The 478 face points in pixels, or None."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python.vision import FaceLandmarker, FaceLandmarkerOptions
    with FaceLandmarker.create_from_options(FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(model)))) as lm:
        found = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).copy())).face_landmarks
    return np.float32([[p.x * bgr.shape[1], p.y * bgr.shape[0]] for p in found[0]]) if found else None


def only_head(cut, points):
    """The cut-out with the face, the ears and the hair to about the chin: (picture, middle of the face, chin's height, face's width)."""
    h, w = cut.shape[:2]
    oval, chin = points[OVAL], points[152]
    ear, wide = (points[234][1] + points[454][1]) / 2, float(np.ptp(oval[:, 0]))
    middle, person = float(oval[:, 0].mean()), cut[..., 3] > 128
    face = np.zeros((h, w), np.uint8)
    cv2.fillPoly(face, [np.int32(oval)], 1)
    colours = cv2.GaussianBlur(lab(cut[..., :3]), (0, 0), 1.5)
    y, x = np.mgrid[:h, :w]
    crown = person & (y < oval[:, 1].min() - 0.04 * wide) & (np.abs(x - middle) < 0.45 * wide)
    skin = np.median(colours[(face > 0) & person], axis=0)
    clothes = colours[person & (y > h - 0.1 * (h - chin[1]) - 3) & (np.abs(x - middle) < 0.6 * wide)]
    keep = person & ((face > 0) | (y < ear + 0.02 * wide))
    skinny = far(colours, skin) < 17                                # neck
    away = np.abs(x - middle) / wide
    end = chin[1] + 0.30 * wide                                     # where the hair ends
    down = np.clip((y - ear) / (end - ear), 0, 1)
    start = chin[1] - 0.12 * wide                                   # from here down each side is one round lock
    outer = np.full_like(away, 0.80)
    inner = np.zeros_like(away)
    tip = np.where(y < start, h, start + 0.46 * wide * np.sqrt(np.clip(1 - ((away - 0.56) / 0.235) ** 2, 0, 1)))
    side = (x < points[150][0]) | (x > points[379][0])
    keep |= person & side & (away > inner) & (y < tip) & ~(skinny & (away < 0.5) & (y > chin[1] - 0.25 * wide))
    keep |= person & (y < ear + 0.28 * wide) & (y > ear) & (away < 0.56)
    keep &= away < outer
    n = max(5, round(wide / 14)) | 1
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    keep = cv2.morphologyEx(cv2.morphologyEx(np.uint8(keep), cv2.MORPH_CLOSE, disc), cv2.MORPH_OPEN, disc) & np.uint8(person)
    keep = cv2.morphologyEx(np.uint8(keep), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) | (face & np.uint8(person))
    label, _ = pieces(keep)
    keep = label == label[int(points[1][1]), int(points[1][0])]
    label, stats = pieces(~keep)
    for i in range(1, len(stats)):                                  # pinholes
        if stats[i][4] < 0.01 * wide * wide:
            keep |= label == i
    line = soft(soft(keep, max(1.0, wide / 90)) > 0.5, 1.1)
    return np.dstack([cut[..., :3], np.uint8(np.minimum(line, cut[..., 3] / 255) * 255)]), middle, float(chin[1]), wide


PAINT = {"lips": (61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185),
         "mouth": (78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191),
         "lidA": (33, 246, 161, 160, 159, 158, 157, 173, 133), "browA": (55, 65, 52, 53, 46), "lowA": (155, 154, 153, 145, 144, 163, 7),
         "lidB": (263, 466, 388, 387, 386, 385, 384, 398, 362), "browB": (285, 295, 282, 283, 276), "lowB": (382, 381, 380, 374, 373, 390, 249)}


def paint_places(points, put):
    """Where makeup goes on this head, for the scenes that try colours on: the lips, the mouth inside them, the lids up to near the brows, the
    open eyes, the cheeks and the whole face. `put` takes a point of the photo to the doll's picture."""
    at = lambda ids: [put(points[i]) for i in ids]
    lids = []
    for side in "AB":
        lid, brow = np.float32(at(PAINT["lid" + side])), np.float32(at(PAINT["brow" + side]))
        near = np.float32([lid[np.argmin(np.abs(lid[:, 0] - x))] for x in brow[:, 0]])
        lids.append(np.round(np.vstack([lid, near + 0.62 * (brow - near)]), 1).tolist())
    return {"lips": at(PAINT["lips"]), "mouth": at(PAINT["mouth"]), "lids": lids, "eyes": [at(PAINT["lid" + side] + PAINT["low" + side]) for side in "AB"],
            "cheeks": at((50, 280)), "skin": at(OVAL)}


def turned(alpha, tilt):
    """The head's shape, tilted as PhotoReel does it (degrees, clockwise, round the neck)."""
    return cv2.warpAffine(alpha, cv2.getRotationMatrix2D((NECK[0], NECK[1] + 20), -tilt, 1), (W, H))


def head_tilt(body, most=12):
    """The degrees the head leans in this pose: away from the one raised arm, so the hair doesn't cover it; 0 with none or both raised."""
    arms = body[:NECK[1] + int(0.12 * TALL), :, 3] > 128
    left, right = arms[:, :NECK[0] - int(0.2 * TALL)].sum() > 400, arms[:, NECK[0] + int(0.2 * TALL):].sum() > 400
    return 0 if left == right else most if left else -most


# ---- the pictures ---------------------------------------------------------------------------------------------------

def outline(alpha):
    """The white sticker edge with a soft shadow, to go behind everything."""
    away = cv2.distanceTransform(np.uint8(alpha < 128), cv2.DIST_L2, 5)
    edge = np.clip(LINE + 0.5 - away, 0, 1)
    dark = cv2.warpAffine(soft(edge, 9), np.float32([[1, 0, 7], [0, 1, 6]]), (W, H)) * 0.3
    whole = edge + dark * (1 - edge)
    colour = (255 * edge[..., None] + np.float32([60, 20, 40]) * (dark * (1 - edge))[..., None]) / np.maximum(whole, 1e-4)[..., None]
    return np.uint8(np.dstack([colour, whole * 255]).clip(0, 255))


def write(path, picture):
    ok, data = cv2.imencode(".png", picture)
    Path(path).write_bytes(data.tobytes())


def read(path):
    try:
        picture = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    except OSError:
        picture = None
    if picture is None:
        sys.exit(f"Can't read the picture {path}.")
    return picture


def flat(picture, below=(200, 200, 200)):
    alpha = np.float32(picture[..., 3:]) / 255
    return np.uint8(picture[..., :3] * alpha + np.float32(below) * (1 - alpha))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bodies")
    ap.add_argument("--faces", required=True, help="the folder with the faces' cut-outs")
    ap.add_argument("--names", required=True, help="a name for each cut-out, in order, with commas")
    ap.add_argument("--to", required=True, help="the folder photoreel.py prepare wrote")
    ap.add_argument("--poses", default="stand,wave,point,walk1,walk2,hips")
    ap.add_argument("--head", type=float, default=0.31)
    ap.add_argument("--chin", type=float, default=0.07)
    ap.add_argument("--outfit", default="", help="a name for a second set of clothes, added to the doll in --to")
    ap.add_argument("--reach", default="hang,slip", help="poses hanging by their hands: the arms are made long enough to pass the hair")
    ap.add_argument("--own-faces", action="store_true", help="with --outfit: use these faces, for example with makeup, only with this outfit")
    ap.add_argument("--skip", default="", help="names of faces to leave out")
    ap.add_argument("--face-model", default=str(Path.home() / ".video-editor/models/face_landmarker.task"))
    a = ap.parse_args()
    split = lambda text: [n.strip() for n in text.split(",") if n.strip()]
    poses, names, skip = split(a.poses), split(a.names), split(a.skip)
    if "stand" not in poses or len(set(poses)) != len(poses):
        sys.exit('--poses needs a different name for each body, and one of them is "stand".')
    if not all(re.fullmatch(r"[\w-]+", n) for n in poses + names):
        sys.exit("A name can have only letters, numbers, - and _.")
    if a.outfit and not re.fullmatch(r"[a-zA-Z][\w]*", a.outfit):
        sys.exit("The name of an outfit can have only letters, numbers and _.")
    if a.own_faces and not a.outfit:
        sys.exit("--own-faces goes with --outfit: the first clothes always have the doll's own faces.")
    if a.outfit and not (Path(a.to) / "doll.json").is_file():
        sys.exit(f"There is no doll in {a.to} yet: make it first without --outfit.")
    order = lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.stem)]
    files = sorted(Path(a.faces).glob("*.png"), key=order)
    if len(files) != len(names):
        sys.exit(f"{len(files)} cut-outs in {a.faces} and {len(names)} names: give one name per cut-out, in order.")
    out = Path(a.to)
    out.mkdir(parents=True, exist_ok=True)

    bodies = cut_bodies(read(a.bodies)[..., :3], poses)
    stand = bodies["stand"]
    h, w = stand.shape[:2]
    # the arms are down in "stand", so its top is the collar, whatever its colours or trimmings
    wide = (stand[..., 3] > 128).sum(axis=1)
    top = int(np.flatnonzero(wide > 0.06 * w)[0])
    neck = float(np.flatnonzero(stand[min(top + round(0.02 * h), h - 1), :, 3] > 128).mean()), top
    row = np.flatnonzero(stand[min(neck[1] + round(0.02 * h), h - 1), :, 3] > 128)
    collars = {}
    for p, b in bodies.items():
        if p != "stand":                                   # the same drawing: look for the standing pose's collar
            like, x, y = same_collar(b, stand, neck, np.ptp(row))
            if like > 0.8:
                collars[p] = (x, y)
                continue
        collars[p] = neck if p == "stand" else collar(b)
        if not collars[p]:
            sys.exit(f'The collar of the pose "{p}" wasn\'t found: is it the same outfit in every pose?')
    scale = TALL / (h - 5 - collars["stand"][1])
    bodies = {p: place(b, collars[p], scale) for p, b in bodies.items()}
    walk = [p for p in poses if p.startswith("walk")]
    if len(walk) == 2:
        step = middle_step(bodies[walk[1]], bodies["stand"])
        if step is None:
            step = skirt_step(bodies[walk[1]])
        if step is None:
            step = middle_step(bodies[walk[1]], bodies["stand"], line=True)
        if step is None:
            print("WARN the clothes have no clear waist or hem, so there is no step between the two strides: look at the walk.")
        else:
            bodies["step"] = step
            walk = [walk[0], "step", walk[1], "step"]
    grips = {}
    for p in split(a.reach):
        if p in bodies:
            bodies[p], grips[p] = reach(bodies[p])
            if not grips[p]:
                sys.exit(f'The pose "{p}" has no hand above the collar: it needs one or both arms stretched up.')
    tag = a.outfit + "-" if a.outfit else ""
    for p, b in bodies.items():
        write(out / f"doll-{tag}{p}.png", b)
        write(out / f"doll-{tag}{p}-edge.png", outline(b[..., 3]))
        # a raised hand goes over the hair
        both = all((b[:NECK[1] - int(0.06 * TALL), side, 3] > 128).sum() > 400 for side in (slice(0, NECK[0] - int(0.1 * TALL)), slice(NECK[0] + int(0.1 * TALL), W)))
        hand = b.copy()
        hand[NECK[1] + int(0.3 * TALL):] = 0
        hand[:, NECK[0] - int(0.12 * TALL):] = 0
        for deep in (0.08, 0.05, 0.02):                             # a raised hand is apart from the body there; a shoulder isn't
            label, stats = pieces(b[:NECK[1] + int(deep * TALL), :, 3] > 128)
            trunk = set(np.unique(label[NECK[1]:, NECK[0] - 20:NECK[0] + 21]))
            up = np.isin(label, [i for i in range(1, len(stats)) if i not in trunk and stats[i][4] > 400 and stats[i][0] < NECK[0] and stats[i][1] < NECK[1] + 0.04 * TALL])
            if up.any():
                break
        raised = up.any() and not both and p not in grips
        if raised:                                                  # nor the shoulder the arm hangs from
            hand[:, int(np.flatnonzero(up.any(axis=0))[-1]) + 12:] = 0
        if raised:
            write(out / f"doll-{tag}{p}-hand.png", hand)
        bodies[p] = (b, hand if raised else None)

    heads, eyes, paint, mine = {}, {}, {}, f"{a.outfit}-" if a.own_faces else ""
    if mine and len(names) == 1:                                    # one photo (a towel on the head, a hat) stands in for every expression
        names, skip = json.loads((out / "doll.json").read_text("utf-8"))["faces"], []
        files = files * len(names)
    if mine and set(names) - set(skip) != set(json.loads((out / "doll.json").read_text("utf-8"))["faces"]):
        sys.exit("--own-faces needs the same expressions as the doll's first faces (the same --names and --skip), or just one photo for all of them.")
    for name, file in zip(names, files):
        if name in skip:
            continue
        cut = read(file)
        if cut.ndim != 3 or cut.shape[2] != 4:
            sys.exit(f"{file} has no transparent background: cut it out first (cutout.py).")
        points = find_face(flat(cut), a.face_model)
        if points is None:
            sys.exit(f"{file}: no face found. Leave it out with --skip {name}.")
        head, middle, chin, wide = only_head(cut, points)
        k = a.head * TALL / wide
        ready = np.float32(head)
        head = cv2.resize(np.uint8(ready), None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        page = cv2.warpAffine(head, np.float32([[1, 0, NECK[0] - middle * k], [0, 1, NECK[1] + a.chin * TALL - chin * k]]), (W, H))
        if page[0, :, 3].max() > 128:
            print(f"WARN {name}: the hair leaves the picture at the top: use a smaller --head.")
        heads[name] = page
        put = lambda p: [round(float(NECK[0] + (p[0] - middle) * k), 1), round(float(NECK[1] + a.chin * TALL + (p[1] - chin) * k), 1)]
        eyes[name] = [put(points[i]) for i in (145, 374)]           # the lower lids, for the tears
        paint[mine + name] = paint_places(points, put)
        write(out / f"head-{mine}{name}.png", page)
        write(out / f"head-{mine}{name}-edge.png", outline(page[..., 3]))
        shade = np.zeros((H, W, 4), np.uint8)
        shade[..., 3] = np.uint8(cv2.warpAffine(soft(page[..., 3] / 255, 9), np.float32([[1, 0, 0], [0, 1, 11]]), (W, H)) * 110)
        write(out / f"head-{mine}{name}-shade.png", shade)
    if not heads:
        sys.exit("No faces left.")
    tilts = {p: tilt for p, (b, _) in bodies.items() if p in LEAN and (tilt := head_tilt(b))}
    clothes = {"poses": list(bodies), "hands": [p for p, (_, hand) in bodies.items() if hand is not None], "walk": walk, "grips": grips, "tilts": tilts,
               "feet": {p: int(np.flatnonzero((b[..., 3] > 128).any(axis=1))[-1]) for p, (b, _) in bodies.items()}}
    if mine:
        clothes["ownFaces"] = True
    if a.outfit:
        info = json.loads((out / "doll.json").read_text("utf-8"))
        info.setdefault("outfits", {})[a.outfit] = clothes
        if not mine:
            info["faces"], info["eyes"] = list(heads), eyes
        info["paint"] = {**info.get("paint", {}), **paint}
    else:
        info = {"size": [W, H], "neck": list(NECK), "foot": NECK[1] + TALL, "faces": list(heads), "eyes": eyes, "paint": paint, **clothes}
    (out / "doll.json").write_text(json.dumps(info), "utf-8")

    small, shown = (W // 2, H // 2), list(heads)
    sheet = np.full((H // 2, small[0] * len(bodies), 3), (232, 183, 203), np.uint8)
    for i, (p, (b, hand)) in enumerate(bodies.items()):
        head = heads[shown[i % len(shown)]]
        head = turned(head, HANG if p == "slip" else tilts.get(p, 0))
        page = np.full((H, W, 3), (232, 183, 203), np.uint8)
        for layer in (outline(b[..., 3]), outline(head[..., 3]), b, head, hand):
            if layer is not None:
                page = flat(layer, 0) + np.uint8(page * (1 - np.float32(layer[..., 3:]) / 255))
        sheet[:, i * small[0]:(i + 1) * small[0]] = cv2.resize(page, small, interpolation=cv2.INTER_AREA)
    write("paperdoll-check.png", sheet)
    print(f"Wrote {len(bodies)} poses ({', '.join(bodies)}) and {len(heads)} heads to {out}, and paperdoll-check.png: look at the hair, "
          "the hands and the join under the chin with the user.")


if __name__ == "__main__":
    main()
