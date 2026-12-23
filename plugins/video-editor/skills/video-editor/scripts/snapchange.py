"""The snap change: you snap your fingers (or cover the lens) and on that exact frame your look, outfit or product
changes. Joins two or more takes filmed from the same spot into one recording that switches on the snap.

  <face python> -I snapchange.py find before.mov after.mov [third.mov ...] [--by snap|cover] [--at 12.30 0.84]
      Finds the snap in the sound of each take (the last clear one in a take that ends on it, the first in a take that
      starts on it), or with --by cover the moment the lens is covered. Writes snaps.json and snap-check.png: the frames
      around each change. Look at it. --at gives the times by hand, in order: where the 1st take ends, the 2nd starts,
      the 2nd ends, the 3rd starts...
  <face python> -I snapchange.py build [--snaps snaps.json] [--out snapped.mov] [--no-align] [--no-light]
         [--encoder "<in-between encoder from my-setup.md>"]
      Writes the joined recording. Use it as the main recording from then on: transcribe, cut, retouch and captions
      work on it unchanged. It adds each change to "protect" in cuts.json, so the pause remover keeps the snap.

Run conform.py on each take after the first (same steady frame rate and size, no HDR): find refuses takes that differ.

The background has to stay still for the trick to work, so build compares it on both sides of the change: a camera that
moved a little (up to about 8% of the frame, 4 degrees) is lined up again, at the cost of a small zoom on every take, and
a small change of light is evened out. It says what it did, and warns when the difference is too big to hide. The snap
is heard once: the sound switches on the same instant as the picture.

Needs FFmpeg and numpy; OpenCV (the face Python has it) for lining up the background.
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cutplan import steady_rate  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

RATE = 16000
HOP = 80              # samples: 5 ms
CLEAR_DB = 18         # how far a snap stands over the moment before it, and over what follows it
MAX_SHIFT, MAX_TURN, MAX_SCALE = 0.08, 4.0, 0.08   # a camera that moved more than this can't be lined up
MAX_LIGHT = 0.18      # the largest change of brightness that is evened out


def fail(text):
    sys.exit(text)


def probe(path):
    if not os.path.isfile(path):
        fail(f"Not found: {path}")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        fail(f"Can't read {path}: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        fail(f"{path} has no picture.")
    w, h = int(v["width"]), int(v["height"])
    turn = next((abs(int(d.get("rotation", 0))) for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if turn % 180 == 90:
        w, h = h, w
    return {"file": path, "w": w, "h": h, "fps": steady_rate(v.get("avg_frame_rate"), v.get("r_frame_rate")),
            "length": float(info["format"].get("duration", 0)), "transfer": v.get("color_transfer"),
            "sound": any(s["codec_type"] == "audio" for s in info["streams"])}


def same_format(infos):
    """Stops when takes can't be joined as they are."""
    first = infos[0]
    for i in infos:
        if i["transfer"] in ("arib-std-b67", "smpte2084"):
            fail(f"{i['file']} is HDR: run conform.py on it first.")
        if (i["w"], i["h"]) != (first["w"], first["h"]) or i["fps"] != first["fps"]:
            fail(f"{i['file']} is {i['w']}x{i['h']} at {float(i['fps']):.3f} fps and {first['file']} {first['w']}x{first['h']} at "
                 f"{float(first['fps']):.3f}: run conform.py {i['file']} --like {first['file']} first.")


# ---- finding the moment ---------------------------------------------------------------------------------------------

def snaps_in(samples, rate=RATE):
    """[(seconds, clearness in dB)]: short sharp sounds that start at once and are gone at once, in order of time.
    Speech has sharp starts too, but it goes on; the difference of the samples keeps what is high-pitched."""
    x = np.diff(samples, prepend=samples[:1])
    m = len(x) // HOP
    if m < 10:
        return []
    e = np.sqrt((x[:m * HOP].reshape(m, HOP) ** 2).mean(axis=1)) + 1e-5
    found = []
    loudest = e.max()
    for i in np.argsort(e)[::-1][:400]:
        if e[i] < 0.08 * loudest or any(abs(i - j) < 40 for j, _ in found):
            continue
        before, after = e[max(0, i - 34):max(1, i - 4)], e[i + 24:i + 60]
        rise = 20 * np.log10(e[i] / np.median(before)) if len(before) else 40.0
        drop = 20 * np.log10(e[i] / after.mean()) if len(after) else 40.0
        found.append((int(i), float(min(rise, drop))))
    out = []
    for i, clear in sorted(found):
        if clear >= CLEAR_DB:
            start = i
            while start > 0 and i - start < 6 and e[start - 1] > 0.25 * e[i]:    # back to where it begins
                start -= 1
            out.append((start * HOP / rate, clear))
    return out


def read_sound(info):
    if not info["sound"]:
        fail(f"{info['file']} has no sound to find the snap in: use --by cover, or give the times with --at.")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", info["file"], "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0",
                        "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)


def brightness(info):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", info["file"], "-an", "-vf",
                        f"fps={info['fps']}:start_time=0,scale=32:32,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, 1024).mean(axis=1)


def covers_in(light, fps):
    """[(first, last)] darkest frames of each stretch where the lens is covered."""
    normal = np.percentile(light, 70)
    dark = np.append(light < 0.4 * normal, False)
    out, start = [], None
    for i, d in enumerate(dark):
        if d and start is None:
            start = i
        elif not d and start is not None:
            part = light[start:i]
            full = np.flatnonzero(part <= part.min() + 0.06 * normal)
            out.append(((start + full[0]) / float(fps), (start + full[-1]) / float(fps)))
            start = None
    return out


def moments_of(info, by, ends, starts):
    """(start or None, end or None) of the part of this take that is used, with the choices printed."""
    name = os.path.basename(info["file"])
    if by == "cover":
        found = covers_in(brightness(info), info["fps"])
        if not found:
            fail(f"{name}: the lens is never covered. Use --by snap, or give the times with --at.")
        print(f"{name}: lens covered at " + ", ".join(f"{a:.2f}-{b:.2f} s" for a, b in found))
        begin, end = found[0][1], found[-1][0]
    else:
        found = snaps_in(read_sound(info))
        if not found:
            fail(f"{name}: no clear snap in the sound. Give the times with --at, or use --by cover.")
        best = max(c for _, c in found)
        clear = [(t, c) for t, c in found if c >= best - 8]
        print(f"{name}: snaps at " + ", ".join(f"{t:.2f} s" for t, _ in clear) +
              (" (several: check the picked one)" if len(clear) > 1 else ""))
        begin, end = clear[0][0], clear[-1][0]
    if starts and ends and end - begin < 0.5:
        fail(f"{name}: a take in the middle needs a snap where it starts and another where it ends.")
    return (begin if starts else None), (end if ends else None)


def find(a):
    if len(a.takes) < 2:
        fail("Give two takes or more: before the change and after it.")
    infos = [probe(t) for t in a.takes]
    first = infos[0]
    same_format(infos)
    n = len(infos)
    if a.at:
        if len(a.at) != 2 * (n - 1):
            fail(f"--at needs {2 * (n - 1)} times for {n} takes: where the 1st ends, where the 2nd starts, and so on.")
        parts = [[None, None] for _ in infos]
        for k in range(n - 1):
            parts[k][1], parts[k + 1][0] = a.at[2 * k], a.at[2 * k + 1]
    else:
        parts = [moments_of(i, a.by, ends=k < n - 1, starts=k > 0) for k, i in enumerate(infos)]
    takes = []
    for i, (begin, end) in zip(infos, parts):
        if (begin or 0) >= i["length"] or (end or 0) > i["length"] + 0.05 or (begin is not None and end is not None and begin >= end):
            fail(f"{i['file']}: the times {begin} and {end} don't fit in its {i['length']:.2f} s.")
        fps = i["fps"]
        # the frame on screen when the snap starts is the first one of the next look
        f0 = 0 if begin is None else int(begin * fps + 1e-6)
        f1 = None if end is None else int(end * fps + 1e-6)
        if f1 is not None and f1 - f0 < 1:
            fail(f"{i['file']}: the change is on its first frame, so nothing of this take would show.")
        takes.append({"file": i["file"], "from_frame": f0, "to_frame": f1})
    json.dump({"by": a.by, "fps": str(first["fps"]), "takes": takes}, open(a.out, "w", encoding="utf-8"), indent=1)
    for k in range(n - 1):
        print(f"Change {k + 1}: {os.path.basename(takes[k]['file'])} up to {takes[k]['to_frame'] / float(first['fps']):.2f} s, then "
              f"{os.path.basename(takes[k + 1]['file'])} from {takes[k + 1]['from_frame'] / float(first['fps']):.2f} s.")
    check_sheet(infos, takes, first["fps"], a.check)
    print(f"Wrote {a.out} and {a.check} (the three frames before each change and the three after it): look at it.")


def frame(info, number, pix="yuv444p"):
    """One frame of the steady grid as planes x height x width."""
    t = max(0.0, (number + 0.5) / float(info["fps"]))
    seek = max(0.0, t - 2)
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{seek:.5f}", "-i", info["file"], "-an", "-vf",
                        f"select='gte(t,{t - seek - 0.5 / float(info['fps']) - 0.001:.5f})',scale={info['w']}:{info['h']},format={pix}",
                        "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True)
    size = info["w"] * info["h"] * 3
    if len(r.stdout) < size:
        return None
    if pix == "rgb24":
        return np.frombuffer(r.stdout[:size], np.uint8).reshape(info["h"], info["w"], 3)
    return np.frombuffer(r.stdout[:size], np.uint8).reshape(3, info["h"], info["w"])


def check_sheet(infos, takes, fps, out):
    rows = []
    for k in range(len(takes) - 1):
        shots = [frame(infos[k], takes[k]["to_frame"] - d, "rgb24") for d in (3, 2, 1)]
        shots += [frame(infos[k + 1], takes[k + 1]["from_frame"] + d, "rgb24") for d in (0, 1, 2)]
        step = max(1, infos[0]["w"] // 270)
        shots = [s if s is not None else np.zeros((infos[0]["h"], infos[0]["w"], 3), np.uint8) for s in shots]
        rows.append(np.hstack([s[::step, ::step] for s in shots]))
    sheet = np.vstack(rows)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                    f"{sheet.shape[1]}x{sheet.shape[0]}", "-i", "-", "-frames:v", "1", out], input=sheet.tobytes(), check=True)


# ---- matching the background ----------------------------------------------------------------------------------------

def background_move(a, b):
    """(3x3 matrix taking a point of picture b to its place in picture a, matches it rests on), or (None, matches).
    The background gives most of the matches, and the speaker, who moves, is left out as the odd ones."""
    import cv2
    k = 1000 / max(a.shape)
    small = [cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else p for p in (a, b)]
    k = min(k, 1)
    orb = cv2.ORB_create(4000, fastThreshold=8)
    (ka, da), (kb, db) = (orb.detectAndCompute(p, None) for p in small)
    if da is None or db is None or len(ka) < 20 or len(kb) < 20:
        return None, 0
    pairs = [m for m, *rest in cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(db, da, k=2) if rest and m.distance < 0.8 * rest[0].distance]
    if len(pairs) < 20:
        return None, len(pairs)
    src = np.float32([kb[m.queryIdx].pt for m in pairs]) / k
    dst = np.float32([ka[m.trainIdx].pt for m in pairs]) / k
    cv2.setRNGSeed(1)
    move, good = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0 / k, maxIters=5000)
    if move is None or good.sum() < max(20, 0.25 * len(pairs)):
        return None, 0 if move is None else int(good.sum())
    return np.vstack([move, [0, 0, 1]]), int(good.sum())


def describe(move, w, h):
    """(shift as a share of the frame, turn in degrees, change of size) of a move, measured at the frame's centre."""
    centre = np.array([w / 2, h / 2, 1.0])
    shift = np.hypot(*(move @ centre - centre)[:2]) / max(w, h)
    return shift, abs(np.degrees(np.arctan2(move[1, 0], move[0, 0]))), abs(np.hypot(move[0, 0], move[1, 0]) - 1)


def corners(move, zoom, w, h):
    """Where in a take the four corners of the final picture come from."""
    back = np.linalg.inv(move)
    pts = []
    for x, y in ((0, 0), (w, 0), (0, h), (w, h)):
        p = np.array([w / 2 + (x - w / 2) / zoom, h / 2 + (y - h / 2) / zoom, 1.0])
        pts.append((back @ p)[:2])
    return pts


def common_zoom(moves, w, h):
    """The smallest zoom that leaves no empty edge in any take."""
    zoom = 1.0
    while zoom < 1.35:
        if all(-0.01 <= x <= w + 0.01 and -0.01 <= y <= h + 0.01 for m in moves for x, y in corners(m, zoom, w, h)):
            return zoom
        zoom += 0.002
    return zoom


def shared(moves, w, h):
    """The same moves with the correction shared between the takes, so they all need less zoom than one doing it alone."""
    centre = np.array([w / 2, h / 2, 1.0])
    middle = lambda v: (min(v) + max(v)) / 2
    turn = middle([np.arctan2(m[1, 0], m[0, 0]) for m in moves])
    size = np.exp(middle([np.log(np.hypot(m[0, 0], m[1, 0])) for m in moves]))
    to = [middle([(m @ centre)[i] for m in moves]) for i in (0, 1)]
    c, d = size * np.cos(turn), size * np.sin(turn)
    mean = np.array([[c, -d, to[0] - c * w / 2 + d * h / 2], [d, c, to[1] - d * w / 2 - c * h / 2], [0, 0, 1]])
    return [np.linalg.inv(mean) @ m for m in moves]


def light_change(a, b, move, middle=True):
    """(brightness factor, blue shift, red shift) that takes picture b to picture a, from the parts of the background that
    are the same in both. None when too little of it is."""
    import cv2
    h, w = a.shape[1:]
    b = np.stack([cv2.warpAffine(p, move[:2], (w, h), borderValue=0) for p in b])
    size = (max(1, w // 8), max(1, h // 8))
    a, b = (np.stack([cv2.resize(p, size, interpolation=cv2.INTER_AREA) for p in s]).astype(float) for s in (a, b))
    good = (a[0] > 40) & (a[0] < 225) & (b[0] > 40) & (b[0] < 225)
    if middle:
        good[:, int(size[0] * 0.25):int(size[0] * 0.75)] = False   # the speaker is in the middle
    if good.sum() < 0.05 * good.size:
        return None
    ratio = (a[0][good] - 16) / (b[0][good] - 16)
    factor = float(np.median(ratio))
    same = np.abs(ratio - factor) < 0.06
    if same.mean() < 0.5:
        return None
    return factor, *(float(np.median((a[c] - 128 - factor * (b[c] - 128))[good][same])) for c in (1, 2))


def match_takes(infos, takes, by, fps, align, light):
    """For each take: its move onto the first take, and its light correction."""
    n = len(takes)
    moves, lights = [np.eye(3) for _ in range(n)], [None] * n
    if not (align or light):
        return moves, lights
    try:
        import cv2  # noqa: F401
    except ImportError:
        print("WARN no OpenCV in this Python, so the background was not lined up: run this with the face Python.")
        return moves, lights
    w, h = infos[0]["w"], infos[0]["h"]
    away = round(float(fps)) if by == "cover" else 1                       # a covered lens shows no background
    total = (1.0, 0.0, 0.0)
    for k in range(1, n):
        a = frame(infos[k - 1], max(takes[k - 1]["from_frame"], takes[k - 1]["to_frame"] - away))
        b = frame(infos[k], takes[k]["from_frame"] + (away if by == "cover" else 0))
        moves[k], lights[k] = moves[k - 1], None if total == (1.0, 0.0, 0.0) else total
        if a is None or b is None:
            continue
        move, matches = background_move(a[0], b[0])
        if move is None:
            print(f"WARN change {k}: the backgrounds don't match ({matches} points in common), so nothing was lined up. A plain "
                  "wall gives little to compare: look at the change. If the camera moved, film the second take again.")
            continue
        shift, turn, size = describe(move, w, h)
        said = f"{shift * 100:.1f}% of the frame, {turn:.1f} degrees, {size * 100:.1f}% in size"
        if shift > MAX_SHIFT or turn > MAX_TURN or size > MAX_SCALE:
            print(f"WARN change {k}: the camera moved too much to hide ({said}). Not lined up: film the second take again with the "
                  "phone fixed, or cover the lens to hide the change.")
            continue
        if shift < 0.0007 and turn < 0.04 and size < 0.0007:
            move = np.eye(3)
            print(f"Change {k}: the camera didn't move.")
        elif align:
            print(f"Change {k}: the camera moved {said}; lined up.")
            moves[k] = moves[k - 1] @ move
        if not light:
            continue
        change = light_change(a, b, move, middle=by != "clones")
        if change is None:
            print(f"WARN change {k}: the light could not be compared; look at the background at the change.")
        elif abs(change[0] - 1) > MAX_LIGHT or max(abs(change[1]), abs(change[2])) > 12:
            print(f"WARN change {k}: the light is too different to even out (brightness {(1 / change[0] - 1) * 100:+.0f}%): the "
                  "change will show on the wall. Film both takes in the same light.")
        elif abs(change[0] - 1) > 0.01 or max(abs(change[1]), abs(change[2])) > 0.8:
            print(f"Change {k}: the light changed ({(1 / change[0] - 1) * 100:+.0f}% brightness); evened out.")
            total = (total[0] * change[0], total[1] * change[0] + change[1], total[2] * change[0] + change[2])
            lights[k] = total
    return moves, lights


# ---- joining --------------------------------------------------------------------------------------------------------

def light_filter(change):
    """Colour scales with brightness (or skin turns pale or yellow), round the middle of its range."""
    f, u, v = change
    colour = lambda move: f"clip((val-(maxval+minval)/2)*{f:.4f}+(maxval+minval)/2+{move / 224:.5f}*(maxval-minval),minval,maxval)"
    return f"lutyuv=y='clip((val-minval)*{f:.4f}+minval,minval,maxval)':u='{colour(u)}':v='{colour(v)}'"


def build_filter(infos, takes, moves, lights, zoom, fps, sound):
    lines = []
    w, h = infos[0]["w"], infos[0]["h"]
    for k, t in enumerate(takes):
        end = "" if t["to_frame"] is None else f":end_frame={t['to_frame']}"
        vf = [f"fps={fps}:start_time=0", f"trim=start_frame={t['from_frame']}{end}", "setpts=PTS-STARTPTS"]
        if zoom > 1 or not np.allclose(moves[k], np.eye(3)):
            pts = ":".join(f"x{i}={x:.3f}:y{i}={y:.3f}" for i, (x, y) in enumerate(corners(moves[k], zoom, w, h)))
            vf.append(f"format=yuv444p,perspective={pts}:interpolation=cubic:sense=source")
        if lights[k]:
            vf.append(light_filter(lights[k]))
        lines.append(f"[{k}:v]" + ",".join(vf) + f",setsar=1,format=yuv420p[v{k}]")
        if sound:
            a0, a1 = t["from_frame"] / float(fps), None if t["to_frame"] is None else t["to_frame"] / float(fps)
            cut = f"atrim=start={a0:.6f}" + ("" if a1 is None else f":end={a1:.6f}")
            # 3 ms at the join: long enough for no click, short enough to leave the snap's attack
            fades = ("afade=t=in:d=0.003" if k else "anull") + ("" if a1 is None else f",afade=t=out:st={a1 - a0 - 0.003:.6f}:d=0.003")
            lines.append(f"[{k}:a]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,{cut},asetpts=PTS-STARTPTS,"
                         f"{fades}[a{k}]")
    each = "".join(f"[v{k}]" + (f"[a{k}]" if sound else "") for k in range(len(takes)))
    lines.append(each + f"concat=n={len(takes)}:v=1:a={int(sound)}[v]" + ("[a]" if sound else ""))
    return ";\n".join(lines) + "\n"


def filter_option():
    first = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.split()
    number = first[2].lstrip("nN").split(".")[0] if len(first) > 2 else ""
    return "-filter_complex_script" if number.isdigit() and int(number) < 7 else "-/filter_complex"


def protect(times, path):
    """Adds the changes to cuts.json, keeping what is there."""
    cuts = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    kept = [p for p in cuts.get("protect", []) if not (len(p) > 2 and p[2] == "snap change")]
    cuts["protect"] = kept + [[round(max(0, t - 0.4), 3), round(t + 0.6, 3), "snap change"] for t in times]
    cuts.setdefault("remove", [])
    json.dump(cuts, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def build(a):
    if not os.path.exists(a.snaps):
        fail(f"{a.snaps} not found: run find first.")
    plan = json.load(open(a.snaps, encoding="utf-8"))
    takes, fps = plan["takes"], Fraction(plan["fps"])
    infos = [probe(t["file"]) for t in takes]
    if any(os.path.abspath(a.out) == os.path.abspath(t["file"]) for t in takes):
        fail("--out can't be one of the takes.")
    moves, lights = match_takes(infos, takes, plan.get("by"), fps, not a.no_align, not a.no_light)
    w, h = infos[0]["w"], infos[0]["h"]
    zoom = 1.0
    if not all(np.allclose(m, np.eye(3)) for m in moves):
        moves = shared(moves, w, h)
        zoom = common_zoom(moves, w, h)
    if zoom > 1:
        print(f"Every take is zoomed {(zoom - 1) * 100:.1f}% so no empty edge shows.")
    sound = all(i["sound"] for i in infos)
    if not sound:
        print("WARN a take has no sound, so the result has none.")
    script = os.path.splitext(a.out)[0] + "-filter.txt"
    open(script, "w", encoding="utf-8").write(build_filter(infos, takes, moves, lights, zoom, fps, sound))
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for i in infos:
        cmd += ["-i", i["file"]]
    cmd += [filter_option(), script, "-map", "[v]"] + (["-map", "[a]", "-c:a", "pcm_s16le"] if sound else [])
    subprocess.run(cmd + shlex.split(a.encoder) + [a.out], check=True)
    times, at = [], 0
    for t in takes[:-1]:
        at += t["to_frame"] - t["from_frame"]
        times.append(at / float(fps))
    protect(times, a.cuts)
    print(f"Wrote {a.out}: the look changes at " + ", ".join(f"{t:.2f} s" for t in times) + f". Protected in {a.cuts}.")
    print("Play a second on each side of the change, then use this file as the main recording.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("takes", nargs="+")
    f.add_argument("--by", choices=["snap", "cover"], default="snap")
    f.add_argument("--at", type=float, nargs="+", help="the times by hand, in order")
    f.add_argument("--out", default="snaps.json")
    f.add_argument("--check", default="snap-check.png")
    b = sub.add_parser("build")
    b.add_argument("--snaps", default="snaps.json")
    b.add_argument("--out", default="snapped.mov")
    b.add_argument("--cuts", default="cuts.json")
    b.add_argument("--no-align", action="store_true", help="leave the camera's movement between takes")
    b.add_argument("--no-light", action="store_true", help="leave the change of light between takes")
    b.add_argument("--encoder", default="-c:v libx264 -crf 14 -preset medium")
    a = ap.parse_args()
    find(a) if a.cmd == "find" else build(a)


if __name__ == "__main__":
    main()
