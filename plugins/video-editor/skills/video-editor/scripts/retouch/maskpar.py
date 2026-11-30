"""Builds the retouch masks on several cores at once: the same masks as mask.py, in a fraction of the time.

  python -I maskpar.py <face_landmarker.task> [clean.mp4] [--jobs N] [--warm 40]
  python -I maskpar.py <face_landmarker.task> [clean.mp4] --verify [--verify-frames 200] [--jobs N]

Run it from the folder with the clean render and retouch.json, like mask.py, and use it instead of mask.py: it writes the
same files (skin.mkv, teeth.mkv, skin_strong.mkv, spots.mkv, and undereye.mkv and eyewhite.mkv when those are on).

mask.py tracks one frame at a time and uses a single core, so a computer with 8 cores leaves 7 idle. This splits the video
into N stretches, runs mask.py on each in its own folder at the same time, and joins the results without re-encoding. Each
stretch is tracked from `--warm` frames before its start (and those frames thrown away), so the smoothing from frame to
frame has settled when its first frame is written: the stretch edges don't show.

--jobs defaults to the number of cores, at most 4 (each one takes some memory), and is lowered so no stretch is shorter
than 100 frames. `--jobs 1` is the same as running mask.py.

--verify checks it on YOUR footage before you trust it: it makes the masks for the first --verify-frames frames both ways
(one core, then N) and compares them frame by frame, printing the times and how much the masks differ. Different
stretches can start tracking from a slightly different face outline, so a few pixels along a mask's edge may differ; that
is expected. If many pixels differ, raise --warm.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_CHUNK = 100
STATS = re.compile(r"frames (\d+), no face (\d+), found at the frame edge (\d+), teeth visible (\d+)")


def frame_count(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                        "-of", "csv=p=0", path], capture_output=True, text=True, encoding="utf-8")
    text = r.stdout.strip()
    if r.returncode or not text.isdigit():       # some containers don't say: count them
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                            "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True, encoding="utf-8")
        text = r.stdout.strip()
    if r.returncode or not text.isdigit():
        sys.exit(f"Can't count the frames of {path}: {r.stderr.strip()}")
    return int(text)


def packets(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True, encoding="utf-8")
    return int(r.stdout.strip()) if r.stdout.strip().isdigit() else -1


def split(start, end, jobs, min_chunk=MIN_CHUNK):
    """Stretches (a, b) covering start..end with no gaps, as equal as whole frames allow."""
    total = end - start
    jobs = max(1, min(jobs, total // min_chunk or 1))
    edges = [start + round(total * i / jobs) for i in range(jobs + 1)]
    return list(zip(edges, edges[1:]))


def run_chunks(model, source, start, end, jobs, warm, worker, folder, min_chunk=MIN_CHUNK):
    """Runs the worker on every stretch at once. Returns (the folders, the summed counts)."""
    cwd = os.getcwd()
    procs = []
    for i, (a, b) in enumerate(split(start, end, jobs, min_chunk)):
        d = os.path.join(folder, f"part{i}")
        os.makedirs(d)
        if os.path.exists(os.path.join(cwd, "retouch.json")):
            shutil.copy(os.path.join(cwd, "retouch.json"), d)
        log = open(os.path.join(d, "log.txt"), "w", encoding="utf-8")
        p = subprocess.Popen([sys.executable, "-I", worker, model, source, "--range", str(a), str(b), "--warm", str(warm)],
                             cwd=d, stdout=log, stderr=subprocess.STDOUT)
        procs.append((d, a, b, p, log))
    counts = [0, 0, 0, 0]
    failed = None
    for d, a, b, p, log in procs:
        p.wait()
        log.close()
        text = open(os.path.join(d, "log.txt"), encoding="utf-8", errors="replace").read()
        if p.returncode:
            failed = failed or f"frames {a}-{b - 1} failed:\n" + "\n".join(text.strip().splitlines()[-6:])
            continue
        m = STATS.search(text)
        if m:
            counts = [x + int(y) for x, y in zip(counts, m.groups())]
    if failed:
        sys.exit(failed)
    return [d for d, *_ in procs], counts


def join(parts, expected):
    """One file per mask name, made from the parts in order. Returns {name: path in the first part's parent folder}."""
    names = sorted(f for f in os.listdir(parts[0]) if f.endswith(".mkv"))
    made = {}
    for name in names:
        listing = os.path.join(os.path.dirname(parts[0]), name + ".txt")
        with open(listing, "w", encoding="utf-8") as f:
            for d in parts:
                f.write("file '" + os.path.join(d, name).replace("\\", "/").replace("'", "'\\''") + "'\n")
        out = os.path.join(os.path.dirname(parts[0]), "joined-" + name)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", out],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            sys.exit(f"Joining {name} failed: {r.stderr.strip()}")
        got = packets(out)
        if got != expected:
            sys.exit(f"{name} has {got} frames after joining, expected {expected}: nothing was written")
        made[name] = out
    return made


def build(model, source, start, end, jobs, warm, worker, folder, min_chunk=MIN_CHUNK):
    t0 = time.perf_counter()
    parts, counts = run_chunks(model, source, start, end, jobs, warm, worker, folder, min_chunk)
    made = join(parts, end - start)
    return made, counts, time.perf_counter() - t0, len(parts)


def gray_frames(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    w, h = (int(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                            "stream=width,height", "-of", "csv=p=0:s=x", path], capture_output=True,
                                           text=True).stdout.strip().split("x"))
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h * w)


def compare(a_path, b_path):
    a, b = gray_frames(a_path), gray_frames(b_path)
    if a.shape != b.shape:
        return None
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return {"max": int(d.max()), "mean": float(d.mean()), "over16": float((d > 16).mean() * 100)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("source", nargs="?", default="clean.mp4")
    ap.add_argument("--jobs", type=int, default=min(os.cpu_count() or 1, 4))
    ap.add_argument("--warm", type=int, default=40)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--verify-frames", type=int, default=200)
    ap.add_argument("--worker", default=os.path.join(HERE, "mask.py"), help=argparse.SUPPRESS)
    a = ap.parse_args()
    source, model = os.path.abspath(a.source), os.path.abspath(a.model)
    a.worker = os.path.abspath(a.worker)       # the workers run in their own folders
    if not os.path.exists(source):
        sys.exit(f"Not found: {a.source}")
    total = frame_count(source)
    folder = tempfile.mkdtemp(prefix=".maskpar-", dir=os.getcwd())
    try:
        if a.verify:
            n = min(a.verify_frames, total)
            one, c1, t1, _ = build(model, source, 0, n, 1, a.warm, a.worker, os.path.join(folder, "one"))
            many, cn, tn, parts = build(model, source, 0, n, a.jobs, a.warm, a.worker, os.path.join(folder, "many"), 40)   # short stretches: more joins to check
            print(f"First {n} frames: one core {t1:.1f} s, {parts} stretches {tn:.1f} s ({t1 / tn:.1f}x faster)")
            worst = 0.0
            for name in sorted(one):
                c = compare(one[name], many[name])
                if c is None:
                    sys.exit(f"{name}: the two runs made different numbers of frames")
                worst = max(worst, c["over16"])
                print(f"  {name}: differs by {c['mean']:.3f} on average (of 255), up to {c['max']}, "
                      f"{c['over16']:.3f}% of pixels by more than 16")
            if parts == 1:
                print("Only one stretch fits in these frames, so this compared a run with itself. Use more frames.")
            elif worst > 0.5:
                print("Result: DIFFERENT. Many pixels differ: raise --warm (80 or 120), or use fewer --jobs.")
                sys.exit(1)
            else:
                print("Result: OK. The masks match to within the tracker's small differences at a stretch's start.")
            return
        os.makedirs(folder, exist_ok=True)
        made, counts, spent, parts = build(model, source, 0, total, a.jobs, a.warm, a.worker, os.path.join(folder, "run"))
        for name, path in made.items():
            os.replace(path, os.path.join(os.getcwd(), name))
        print(f"frames {counts[0]}, no face {counts[1]}, found at the frame edge {counts[2]}, teeth visible {counts[3]}")
        print(f"masks: {spent / max(total, 1) * 1000:.0f} ms a frame, {spent / 60:.1f} min in all ({parts} stretches at once)")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main()
