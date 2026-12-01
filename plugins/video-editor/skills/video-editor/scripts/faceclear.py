"""Checks that graphics don't cover the speaker's face, from the real pictures and not from a guess about where they sit.

  <face python> -I faceclear.py <base video> --model face_landmarker.task --overlay title.mov@2.5 [--overlay tag.mov@14 ...]
                                [--every 0.25] [--fail 4] [--warn 1]
  python -I faceclear.py <base video> --boxes faces.json --overlay title.mov@2.5          (face boxes you already have)

<base video> is the picture the graphics go on (retouched.mp4, or clean.mp4 with no retouch). Each --overlay is a transparent
full-frame graphic (the .mov Remotion rendered) and the second of the video where it starts: the same pair section.py takes.
For each graphic it takes a picture every --every seconds (0.25) while it is on screen, finds the face in the base video at
that moment, and measures how much of the face the graphic's visible pixels cover. The face area is the landmarks' outline plus
a margin, and room above it for the hair.

  FAIL (exit 1)  a graphic covers --fail percent or more of a face (4 by default): move it, with which way;
  WARN           it covers --warn percent or more (1): look at that frame.
A frame with no face is skipped (and said). An overlay with no transparency can't be measured, and is said too.
Don't run it on the letters behind the speaker (they are meant to sit behind the face) or on the captions (the caption
position is checked as its own thing: Rule 10). Needs numpy and FFmpeg, and MediaPipe with the face model for the faces
(the face Python in my-setup.md); --boxes needs neither the model nor MediaPipe:
  {"3.5": [x0, y0, x1, y1], "3.75": [...]}   boxes as fractions of the picture (0 to 1), for each time you give.
"""
import argparse
import json
import re
import subprocess
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

WIDTH = 540            # the pictures are looked at this wide: enough to find a face, fast on a long graphic
SIDE = 0.08            # margin to the sides of the face outline, as a share of the face's width
HAIR = 0.25            # room above the outline for hair, as a share of the face's height
CHIN = 0.05
ALPHA = 32             # a pixel counts as covered when its transparency is above this (of 255)
MAX_SAMPLES = 60


def stamp(seconds):
    return f"{int(seconds // 60)}:{seconds % 60:05.2f}"


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,pix_fmt,duration:format=duration", "-of", "json", path],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"Can't read {path}: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    stream = info["streams"][0]
    duration = float(stream.get("duration") or info["format"]["duration"])
    return int(stream["width"]), int(stream["height"]), stream.get("pix_fmt", ""), duration


def frames(path, start, length, every, width, height, pix_fmt):
    """The picture every `every` seconds from `start` for `length` seconds, as (n, height, width, channels) uint8."""
    channels = 4 if pix_fmt == "rgba" else 3
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-i", path, "-vf",
                        f"fps=1/{every},scale={width}:{height},format={pix_fmt}", "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"ffmpeg could not read {path}: {r.stderr.decode('utf-8', 'replace').strip()}")
    data = np.frombuffer(r.stdout, np.uint8)
    n = len(data) // (width * height * channels)
    return data[: n * width * height * channels].reshape(n, height, width, channels)


def padded(box, width, height):
    """(x0, y0, x1, y1) in pixels from a face outline's (x0, y0, x1, y1), with room for the hair, the sides and the chin."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    return (max(0, int(x0 - SIDE * w)), max(0, int(y0 - HAIR * h)), min(width, int(x1 + SIDE * w)), min(height, int(y1 + CHIN * h)))


def covered(alpha, box):
    """The share (0 to 1) of the box where the graphic is visible."""
    x0, y0, x1, y1 = box
    area = alpha[y0:y1, x0:x1]
    return float((area > ALPHA).mean()) if area.size else 0.0


def advice(alpha, box):
    """Which way to move the graphic to get off the face: from where its visible pixels are, relative to the face."""
    ys, xs = np.nonzero(alpha > ALPHA)
    if not len(xs):
        return "move it"
    x0, y0, x1, y1 = box
    dx = (xs.mean() - (x0 + x1) / 2) / max(x1 - x0, 1)
    dy = (ys.mean() - (y0 + y1) / 2) / max(y1 - y0, 1)
    if abs(dy) >= abs(dx):
        return "move it " + ("up" if dy < 0 else "down")
    return "move it to the " + ("left" if dx < 0 else "right")


def detect(base_frames, model):
    """[[(x0, y0, x1, y1) in pixels for every face]] for each frame. Needs MediaPipe and the face model."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python.vision import FaceLandmarker, FaceLandmarkerOptions, RunningMode
    out = []
    options = FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=model), running_mode=RunningMode.IMAGE, num_faces=2)
    with FaceLandmarker.create_from_options(options) as tracker:
        for frame in base_frames:
            h, w = frame.shape[:2]
            result = tracker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(frame)))
            boxes = []
            for face in result.face_landmarks:
                xs = [p.x * w for p in face]
                ys = [p.y * h for p in face]
                boxes.append((min(xs), min(ys), max(xs), max(ys)))
            out.append(boxes)
    return out


def check(overlay, start, base, args, faces_for):
    """(worst share, time, box, advice) for one overlay, plus notes about frames it could not use."""
    width, height, pix, duration = probe(overlay)
    notes = []
    if "a" not in pix:
        return None, [f"{overlay} has no transparency, so it can't be measured: look at it on a frame"]
    bw, bh, _, total = probe(base)
    h = max(2, round(WIDTH * bh / bw / 2) * 2)
    length = min(duration, total - start)
    every = args.every
    if length / every > MAX_SAMPLES:
        every = length / MAX_SAMPLES
    over = frames(overlay, 0, length, every, WIDTH, h, "rgba")
    under = frames(base, start, length, every, WIDTH, h, "rgb24")
    n = min(len(over), len(under))
    if not n:
        return None, [f"{overlay} at {stamp(start)}: no frames to look at"]
    boxes = faces_for(under[:n], [start + i * every for i in range(n)], WIDTH, h)
    worst, skipped = None, 0
    for i in range(n):
        if not boxes[i]:
            skipped += 1
            continue
        alpha = over[i, :, :, 3]
        for face in boxes[i]:
            box = padded(face, WIDTH, h)
            share = covered(alpha, box)
            if worst is None or share > worst[0]:
                worst = (share, start + i * every, box, advice(alpha, box))
    if skipped:
        notes.append(f"{overlay}: no face found in {skipped} of {n} pictures (skipped)")
    return worst, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("--overlay", action="append", required=True, help="graphic.mov@seconds")
    ap.add_argument("--model", help="face_landmarker.task")
    ap.add_argument("--boxes", help="faces.json: face boxes by time, as fractions of the picture")
    ap.add_argument("--every", type=float, default=0.25)
    ap.add_argument("--fail", type=float, default=4.0)
    ap.add_argument("--warn", type=float, default=1.0)
    a = ap.parse_args()
    if not a.model and not a.boxes:
        sys.exit("Give --model (the face model, with MediaPipe) or --boxes (face boxes you already have).")
    given = json.load(open(a.boxes, encoding="utf-8")) if a.boxes else None

    def faces_for(pictures, times, w, h):
        if given is not None:
            keys = sorted(given, key=float)
            out = []
            for t in times:
                near = min(keys, key=lambda k: abs(float(k) - t)) if keys else None
                box = given[near] if near is not None and abs(float(near) - t) <= a.every else None
                out.append([(box[0] * w, box[1] * h, box[2] * w, box[3] * h)] if box else [])
            return out
        return detect(pictures, a.model)

    fails, warns, notes = [], [], []
    for spec in a.overlay:
        m = re.fullmatch(r"(.+)@(\d+(?:\.\d+)?)", spec)
        if not m:
            sys.exit(f"'{spec}': write it as file@seconds, for example title.mov@2.5")
        worst, more = check(m.group(1), float(m.group(2)), a.base, a, faces_for)
        notes += more
        if worst is None:
            continue
        share, at, box, move = worst
        line = f"{m.group(1)} (from {stamp(float(m.group(2)))}) covers {share * 100:.0f}% of the face at {stamp(at)}: {move}"
        if share * 100 >= a.fail:
            fails.append(line)
        elif share * 100 >= a.warn:
            warns.append(line)
    print(f"Face clearance of {len(a.overlay)} graphic(s) on {a.base}:")
    for x in fails:
        print(f"FAIL: {x}")
    for x in warns:
        print(f"WARN: {x}")
    for x in notes:
        print(f"Note: {x}")
    print("Result: " + ("FAIL: move these off the face and render again" if fails else "OK" + (", with the warnings above" if warns else "")))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
