"""Clones: two or more of the same person in one shot, talking to each other. Joins takes filmed from the same spot, with the
person in a different place in each, along a line that nobody crosses.

  <face python> -I clones.py left.mov right.mov [third.mov ...] [--out clones.mov]
  <face python> -I clones.py day.mov@4.0-21.5 day.mov@30.2-48.0          stretches of one long recording
  options: --delay 0 0.8 (seconds each take waits, instead of working it out), --keep-order (the takes are given from left to right),
           --no-align, --no-light, --check, --encoder "<in-between encoder from my-setup.md>"

The camera must not move and the clones must not touch or cross. The script finds where each one moves, and draws the line
between them where the takes look the same (the wall, the floor), bending round an elbow if it has to. It writes
clones-check.png: the line over one picture of each take, then the result; look at it with the user (--check stops there).

A dialogue: each take leaves silence where the others talk. The script shifts the takes by up to 3 seconds so they talk over
each other as little as possible, and says when they still do. The pauses left between lines come out in the cut
(cutplan.py), for everyone at once. The first take's sound plays all the time and the others' only while they talk, so the
room's noise doesn't pile up.

Run conform.py on each take after the first. If the camera moved a little or the light changed, it is lined up and evened
out as in the snap change (snapchange.py). Use the result as the main recording: transcribe, cut and caption it as usual. The
face retouch and the background blur follow one face only: do them on each take before joining.

Needs FFmpeg, numpy and OpenCV (the face Python).
"""
import argparse
import os
import re
import shlex
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snapchange import common_zoom, corners, filter_option, light_filter, match_takes, probe, same_format, shared  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

SMALL = 180           # width the takes are compared at
LOOKS = 5             # pictures a second compared
STILL = 9             # a difference of brightness under this is noise, not a person
LEAD = 0.12           # seconds a take's sound opens before a word and closes after it


def parse_take(text):
    """("file", start, end) of "file" or "file@start-end"."""
    m = re.fullmatch(r"(.+)@(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)", text)
    return (m[1], float(m[2]), float(m[3])) if m else (text, 0.0, None)


# ---- who talks when -------------------------------------------------------------------------------------------------

def talking(path, start, end):
    """True for each 10 ms of the take in which the voice is heard."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-af",
                          f"aresample=async=1:first_pts=0,atrim={start}:{end},highpass=f=90", "-ac", "1", "-ar", "16000", "-f", "f32le",
                          "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    m = len(x) // 160
    if m < 10:
        return np.zeros(m, bool)
    db = 10 * np.log10((x[:m * 160].reshape(m, 160) ** 2).mean(axis=1) + 1e-10)
    top, floor = np.percentile(db, 97), np.percentile(db, 5)
    if top - floor < 10:                                           # no difference between talking and not: a silent take
        return np.zeros(m, bool)
    on = db > max(top - 24, floor + 6)
    return close_gaps(on, 25)


def close_gaps(on, most):
    """Fills gaps of up to `most` between True values, and drops True stretches under 5."""
    on = on.copy()
    for value, limit in ((False, most), (True, 5)):
        edges = np.flatnonzero(np.diff(np.concatenate([[not value], on, [not value]]).astype(int)))
        i = 0
        while i + 1 < len(edges):
            a, b = edges[i], edges[i + 1]
            if b <= len(on) and on[a] == value and b - a <= limit and a > 0 and b < len(on):
                on[a:b] = not value
            i += 1
    return on


def stretches(on):
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    return [(a / 100, b / 100) for a, b in zip(edges[::2], edges[1::2])]


def best_delays(voices):
    """How long each take waits (10 ms steps) so that they talk at the same time as little as possible."""
    delays = [0]
    for k in range(1, len(voices)):
        before = np.zeros(max(len(v) + d for v, d in zip(voices, delays)) + 700, bool)
        for v, d in zip(voices, delays):
            before[max(0, d):max(0, d) + len(v[max(0, -d):])] |= v[max(0, -d):]
        best = None
        for d in range(-300, 301, 5):
            mine = np.zeros_like(before)
            part = voices[k][max(0, -d):]
            lost = voices[k][:max(0, -d)].sum()                       # a word cut off at the start costs a lot
            mine[max(0, d):max(0, d) + len(part)] = part[:len(mine) - max(0, d)]
            cost = (before & mine).sum() + 10 * lost + 0.02 * abs(d)
            if best is None or cost < best[0]:
                best = (cost, d)
        delays.append(best[1])
    first = min(delays)
    return [(d - first) / 100 for d in delays]


# ---- the line between two clones ------------------------------------------------------------------------------------

def looks(info, start, seconds, move, zoom, h):
    """The take's picture in brightness, small, LOOKS times a second, lined up with the others."""
    import cv2
    w = SMALL
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-t", f"{seconds:.4f}", "-i", info["file"], "-an", "-vf",
                          f"fps={LOOKS},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w)
    if zoom == 1 and np.allclose(move, np.eye(3)):
        return f.astype(np.float32)
    k = np.diag([w / info["w"], h / info["h"], 1.0])
    grow = np.array([[zoom, 0, info["w"] / 2 * (1 - zoom)], [0, zoom, info["h"] / 2 * (1 - zoom)], [0, 0, 1]])
    m = (k @ grow @ move @ np.linalg.inv(k))[:2]
    return np.stack([cv2.warpAffine(p, m, (w, h), borderMode=cv2.BORDER_REPLICATE) for p in f]).astype(np.float32)


def movement(frames):
    """How much each point of the picture changes during the take: the person, not the room."""
    import cv2
    change = np.percentile(frames, 95, axis=0) - np.percentile(frames, 5, axis=0)
    change = cv2.morphologyEx(np.float32(change > STILL), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return change


def centre(move):
    return float((move.sum(axis=0) * np.arange(move.shape[1])).sum() / max(1e-6, move.sum()))


def seam(a, b, move_a, move_b):
    """(x of the line on each row, share of the rows where it crosses somebody). `a` is the take on the left."""
    n = min(len(a), len(b))
    apart = np.abs(a[:n] - b[:n])
    differs = np.maximum(0, np.percentile(apart, 98, axis=0) - STILL) / 20      # where the takes don't look the same
    h, w = differs.shape
    lost_a = move_a[:, ::-1].cumsum(axis=1)[:, ::-1]                            # what of the left person would be cut away
    lost_b = move_b.cumsum(axis=1) - move_b
    cost = np.minimum(differs, 6) + 0.6 * (lost_a + lost_b) + 1e-4 * np.abs(np.arange(w) - w / 2)
    cost[:, :2] += 1e3
    cost[:, -2:] += 1e3
    total, came = cost.copy(), np.zeros((h, w), int)
    reach = 2
    for y in range(1, h):
        options = np.stack([np.pad(total[y - 1], reach, constant_values=1e9)[reach + d:reach + d + w] + 0.05 * abs(d)
                            for d in range(-reach, reach + 1)])
        pick = options.argmin(axis=0)
        came[y] = np.clip(np.arange(w) + pick - reach, 0, w - 1)
        total[y] += options[pick, np.arange(w)]
    x = np.zeros(h, int)
    x[-1] = total[-1].argmin()
    for y in range(h - 1, 0, -1):
        x[y - 1] = came[y, x[y]]
    touched = apart[:, np.arange(h), x] > STILL * 2.5
    return x, touched


def seam_mask(x, w, h):
    """White to the right of the line, at full size, with a soft edge."""
    import cv2
    rows = np.interp(np.linspace(0, len(x) - 1, h), np.arange(len(x)), cv2.GaussianBlur(np.float32(x)[:, None], (1, 9), 0)[:, 0] + 0.5)
    soft = 0.012 * w
    return np.uint8(np.clip(((np.arange(w)[None, :] + 0.5) - rows[:, None] * w / SMALL) / soft + 0.5, 0, 1) * 255)


# ---- joining --------------------------------------------------------------------------------------------------------

def gate(on, seconds):
    """The volume filter that opens a take's sound only while it talks."""
    parts = [(max(0, a - LEAD), min(seconds, b + LEAD * 2)) for a, b in stretches(on)]
    if not parts:
        return "volume=0"
    ramp = 0.04
    each = "+".join(f"min(1\\,max(0\\,min((t-{a:.2f})/{ramp}\\,({b:.2f}-t)/{ramp})))" for a, b in parts)
    return f"asetnsamples=480,volume='min(1\\,{each})':eval=frame"


def build_filter(infos, starts, seconds, moves, lights, zoom, fps, gates):
    n = len(infos)
    w, h = infos[0]["w"], infos[0]["h"]
    count = round(seconds * fps)
    lines = []
    for k in range(n):
        first = round(starts[k] * fps)
        vf = [f"fps={fps}:start_time=0", f"trim=start_frame={first}:end_frame={first + count}", f"setpts=N/({fps})/TB"]
        if zoom > 1 or not np.allclose(moves[k], np.eye(3)):
            pts = ":".join(f"x{i}={x:.3f}:y{i}={y:.3f}" for i, (x, y) in enumerate(corners(moves[k], zoom, w, h)))
            vf.append(f"format=yuv444p,perspective={pts}:interpolation=cubic:sense=source")
        if lights[k]:
            vf.append(light_filter(lights[k]))
        lines.append(f"[{k}:v]" + ",".join(vf) + f",setsar=1,format=yuv444p[v{k}]")
    last = "v0"
    for k in range(1, n):                                             # each clone covers everything right of its line
        lines.append(f"[{n + k - 1}:v]format=gray,loop=loop=-1:size=1,setpts=N/({fps})/TB,trim=end_frame={count}[m{k}]")
        lines.append(f"[v{k}][m{k}]alphamerge[c{k}]")
        lines.append(f"[{last}][c{k}]overlay=format=yuv444:eof_action=pass[o{k}]")
        last = f"o{k}"
    lines.append(f"[{last}]trim=end_frame={count},format=yuv420p[v]")
    if gates:
        for k in range(n):
            a0 = round(starts[k] * fps) / float(fps)
            lines.append(f"[{k}:a]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,atrim=start={a0:.6f}:"
                         f"end={a0 + count / float(fps):.6f},asetpts=PTS-STARTPTS,{gates[k]}[a{k}]")
        lines.append("".join(f"[a{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0:duration=longest,alimiter=limit=0.95:level=false[a]")
    return ";\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("takes", nargs="+", help='a file, or "file@start-end" for a stretch of it')
    ap.add_argument("--delay", type=float, nargs="+", help="seconds each take waits, one per take")
    ap.add_argument("--keep-order", action="store_true", help="the takes are given from left to right")
    ap.add_argument("--no-align", action="store_true")
    ap.add_argument("--no-light", action="store_true")
    ap.add_argument("--check", action="store_true", help="only write clones-check.png")
    ap.add_argument("--encoder", default="-c:v libx264 -crf 14 -preset medium")
    ap.add_argument("--out", default="clones.mov")
    a = ap.parse_args()
    try:
        import cv2
    except ImportError:
        sys.exit("Needs OpenCV: run this with the face Python.")
    if not 2 <= len(a.takes) <= 4:
        sys.exit("Give two to four takes, one for each clone.")
    parsed = [parse_take(t) for t in a.takes]
    infos = [probe(f) for f, _, _ in parsed]
    if any(os.path.abspath(a.out) == os.path.abspath(f) for f, _, _ in parsed):
        sys.exit("--out can't be one of the takes.")
    same_format(infos)
    fps, w, h = infos[0]["fps"], infos[0]["w"], infos[0]["h"]
    starts = [s for _, s, _ in parsed]
    ends = [min(e or i["length"], i["length"]) for (_, _, e), i in zip(parsed, infos)]
    if any(e - s < 1 for s, e in zip(starts, ends)):
        sys.exit("A take is shorter than a second.")

    # who talks when, and how long each take waits
    sound = all(i["sound"] for i in infos)
    voices = [talking(i["file"], s, e) if sound else np.zeros(1, bool) for i, s, e in zip(infos, starts, ends)]
    if a.delay:
        if len(a.delay) != len(infos) or min(a.delay) < 0:
            sys.exit(f"--delay needs {len(infos)} times of 0 or more, one per take.")
        delays = a.delay
    else:
        delays = best_delays(voices) if sound else [0.0] * len(infos)
    # a take that "waits" can't show anything before it starts, so the others skip that much instead
    longest = max(delays)
    starts = [s + (longest - d) for s, d in zip(starts, delays)]
    skipped = [longest - d for d in delays]
    for k, skip in enumerate(skipped):
        if voices[k][:round(skip * 100)].any():
            print(f"WARN {a.takes[k]}: its first words are left out by the shift of {skip:.2f} s; leave more silence at the start, "
                  "or set --delay.")
    seconds = min(e - s for s, e in zip(starts, ends))
    if seconds < 1:
        sys.exit("Nothing is left with these delays.")
    voices = [v[round(s * 100):round((s + seconds) * 100)] for v, s in zip(voices, skipped)]
    for k, v in enumerate(voices):
        print(f"{os.path.basename(a.takes[k])}: talks at " + (", ".join(f"{x:.1f}-{y:.1f}" for x, y in stretches(v)) or "no moment"))
    size = min(map(len, voices))
    both = np.sum([v[:size] for v in voices], axis=0) > 1
    if both.any():
        print("WARN two of them talk at once at " + ", ".join(f"{x:.1f}-{y:.1f} s" for x, y in stretches(both)) + ".")

    # the same room in every take
    n = len(infos)
    spans = [{"from_frame": round(s * fps), "to_frame": round(s * fps) + 2} for s in starts]
    moves, lights = match_takes(infos, spans, "clones", fps, not a.no_align, not a.no_light)
    zoom = 1.0
    if not all(np.allclose(m, np.eye(3)) for m in moves):
        moves = shared(moves, w, h)
        zoom = common_zoom(moves, w, h)
        print(f"Every take is zoomed {(zoom - 1) * 100:.1f}% so no empty edge shows.")

    sh = round(h * SMALL / w)
    small = [looks(i, s, seconds, m, zoom, sh) for i, s, m in zip(infos, starts, moves)]
    for k in range(n):
        if lights[k]:
            small[k] = (small[k] - 16) * lights[k][0] + 16
    moving = [movement(f) for f in small]
    for k, m in enumerate(moving):
        if m.sum() < 0.002 * m.size:
            sys.exit(f"{a.takes[k]}: nobody moves in it, so there is no clone to place.")
    if not a.keep_order:
        order = sorted(range(n), key=lambda k: centre(moving[k]))
        infos, starts, moves, lights, small, moving, voices = ([x[k] for k in order] for x in
                                                               (infos, starts, moves, lights, small, moving, voices))
        print("From left to right: " + ", ".join(os.path.basename(a.takes[k]) for k in order) + ".")
    names, lines_x = [], []
    for k in range(n - 1):
        x, touched = seam(small[k], small[k + 1], moving[k], moving[k + 1])
        lines_x.append(x)
        when = np.flatnonzero(touched.mean(axis=1) > 0.02) / LOOKS
        if len(when):
            shown = ", ".join(f"{t:.1f}" for t in when[:: max(1, len(when) // 8)])
            print(f"WARN clones {k + 1} and {k + 2} touch or cross the line between them (at {shown} s): somebody will look cut "
                  "there. Leave those moments out, or film them further apart.")
        names.append(os.path.splitext(a.out)[0] + f"-line{k + 1}.png")
        cv2.imwrite(names[-1], seam_mask(x, w, h))

    # the check: each take with the lines on it, then the result
    script = os.path.splitext(a.out)[0] + "-filter.txt"
    gates = ["anull" if k == 0 else gate(v, seconds) for k, v in enumerate(voices)] if sound else None
    open(script, "w", encoding="utf-8").write(build_filter(infos, starts, seconds, moves, lights, zoom, fps, gates))
    middle = min(len(f) for f in small) // 2
    tiles = []
    for f in small:
        tile = cv2.cvtColor(np.uint8(np.clip(f[middle], 0, 255)), cv2.COLOR_GRAY2BGR)
        for x in lines_x:
            tile[np.arange(sh), x] = (80, 80, 255)
        tiles.append(cv2.resize(tile, (360, 2 * sh), interpolation=cv2.INTER_LINEAR))
    mixed = small[0][middle].copy()
    for f, x in zip(small[1:], lines_x):
        side = np.arange(SMALL)[None, :] > x[:, None]
        mixed[side] = f[middle][side]
    tiles.append(cv2.resize(cv2.cvtColor(np.uint8(np.clip(mixed, 0, 255)), cv2.COLOR_GRAY2BGR), (360, 2 * sh)))
    cv2.imwrite("clones-check.png", np.hstack(tiles))
    print("Wrote clones-check.png: each take with the line on it, then the result.")
    if a.check:
        return
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for i in infos:
        cmd += ["-i", i["file"]]
    for name in names:
        cmd += ["-i", name]
    cmd += [filter_option(), script, "-map", "[v]"] + (["-map", "[a]", "-c:a", "pcm_s16le"] if sound else [])
    if subprocess.run(cmd + shlex.split(a.encoder) + [a.out]).returncode:
        sys.exit(f"FFmpeg could not write {a.out}; the filter is in {script}.")
    if not sound:
        print("WARN a take has no sound, so the result has none.")
    print(f"Wrote {a.out}: {n} clones, {seconds:.2f} s. Watch it once whole, looking at the line, then use it as the main recording.")


if __name__ == "__main__":
    main()
