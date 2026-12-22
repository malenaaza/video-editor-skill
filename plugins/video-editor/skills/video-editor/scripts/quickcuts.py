"""A video with no voice, made of many short takes ("Get Ready With Me"): every take is cut down to 3 seconds at most.

  python -I quickcuts.py plan <take> <take> ... [--max 3] [--opener 2] [--opener-from <seconds>] [--out quickcuts.json]
  python -I quickcuts.py build quickcuts.json [--out quickcuts.mp4]

Give the takes in the order they appear (the last one is the finished look). `plan` looks at each take and keeps one
stretch of at most --max seconds (default 3): the stretch with the most movement, where the hand, brush or product is
doing something, and not a still or empty one. A take already that short stays whole. Because the finished look is
the hook, the video also opens with the last --opener seconds (default 2) of the last take, ahead of everything
else; --opener-from <seconds> picks another start in that take, and --opener 0 leaves the opener out. The plan
(quickcuts.json) lists every take with the part kept and its length, and says when a take was cut.

Movement is a guess about what is interesting, not a judgement of the makeup: look at the plan (and at a frame of each
stretch) and change a start in quickcuts.json if a take kept the wrong moment. `build` joins the stretches into one
draft with each take's own sound (a take with none gets silence), upright as the phone shows it, at the frame rate of
the first stretch (at most 60), with HDR takes (iPhones record HDR by default) converted to normal colour; text on screen, captions and the final export
follow as in the rest of the skill. It refuses a plan with a take over --max. Needs FFmpeg.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conform import HDR, has_filter, hdr_to_sdr  # noqa: E402
from conform import probe  # noqa: E402  (the size is the upright one: phones store vertical video sideways)

sys.stdout.reconfigure(encoding="utf-8")

SAMPLE_FPS = 4          # frames looked at per second, to find the stretch with the most movement
SIZE = (32, 18)         # each is shrunk to this many pixels first: movement of the whole picture, quick to compare
TOLERANCE = 0.05        # seconds a frame may overshoot the limit


def movement(path):
    """Movement between neighbouring sampled frames: a list with one number per frame after the first."""
    w, h = SIZE
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"fps={SAMPLE_FPS},scale={w}:{h},format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"Can't read {path}: {r.stderr.decode('utf-8', 'replace').strip()}")
    data, n = r.stdout, w * h
    frames = [data[i:i + n] for i in range(0, len(data) - n + 1, n)]
    return [sum(abs(a - b) for a, b in zip(frames[i], frames[i - 1])) / n for i in range(1, len(frames))]


def busiest(path, duration, limit):
    """Start of the stretch of `limit` seconds with the most movement (0 for a take that already fits)."""
    if duration <= limit + TOLERANCE:
        return 0.0
    diffs = movement(path)
    span = max(1, round(limit * SAMPLE_FPS) - 1)           # differences inside a window of `limit` seconds
    last_start = max(0.0, duration - limit)
    best, start = -1.0, 0.0
    for i in range(0, max(1, len(diffs) - span + 1)):
        t = i / SAMPLE_FPS
        if t > last_start + 1e-9:
            break
        score = sum(diffs[i:i + span])
        if score > best + 1e-9:                             # on a tie the earlier stretch wins
            best, start = score, t
    return round(min(start, last_start), 3)


def entry(path, role, start, length, info):
    return {"file": path, "role": role, "start": round(start, 3), "length": round(length, 3),
            "source_length": round(info["duration"], 3), "audio": info["rate"] is not None,
            "cut": info["duration"] - length > TOLERANCE}


def plan(a):
    if a.max <= 0:
        sys.exit("--max must be more than 0.")
    infos = {p: probe(p) for p in dict.fromkeys(a.takes)}
    takes = []
    for p in a.takes:
        info = infos[p]
        start = busiest(p, info["duration"], a.max)
        takes.append(entry(p, "take", start, min(info["duration"], a.max), info))
    if a.opener > 0:
        last = takes[-1]
        info = infos[last["file"]]
        length = min(a.opener, last["length"], a.max)
        if a.opener_from is not None:
            start = a.opener_from
            if start < 0 or start >= info["duration"]:
                sys.exit(f"--opener-from {start} is outside the last take ({info['duration']:.1f} s).")
            length = min(length, info["duration"] - start)
        else:
            start = last["start"] + last["length"] - length    # the end of the kept stretch: the finished look
        takes.insert(0, entry(last["file"], "opener", start, length, info))
    result = {"max": a.max, "takes": takes}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"{len(takes)} takes, {sum(t['length'] for t in takes):.1f} s in all, none over {a.max:g} s. Wrote {a.out}.")
    for i, t in enumerate(takes, 1):
        note = f"cut from {t['source_length']:.1f} s" if t["cut"] else "kept whole"
        what = "opener " if t["role"] == "opener" else ""
        print(f"  {i:>2}. {what}{t['file']}: {t['start']:.2f} to {t['start'] + t['length']:.2f} s "
              f"({t['length']:.2f} s, {note})")
    print("Movement is only a guess at the interesting moment: look at each stretch, and change a take's \"start\" in "
          f"{a.out} if it kept the wrong one.")


def build(a):
    with open(a.plan, encoding="utf-8") as f:
        data = json.load(f)
    limit, takes = data["max"], data["takes"]
    over = [t for t in takes if t["length"] > limit + TOLERANCE]
    if over:
        sys.exit("These takes are longer than " + f"{limit:g} s: " +
                 ", ".join(f"{t['file']} ({t['length']:.1f} s)" for t in over) + ". Shorten them in the plan.")
    first = probe(takes[0]["file"])
    width, height = first["width"] // 2 * 2, first["height"] // 2 * 2
    fps = min(first["fps"], 60)
    zscale = has_filter("zscale")
    cmd, parts, unconverted = ["ffmpeg", "-v", "error", "-y"], [], []
    infos = [probe(t["file"]) for t in takes]
    # The joined video takes its colour tags from the first stretch, so once one is converted they are all tagged alike.
    tags = (",setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
            if zscale and any(i["transfer"] in HDR for i in infos) else "")
    for i, (t, info) in enumerate(zip(takes, infos)):
        cmd += ["-i", t["file"]]
        colour = ""
        if info["transfer"] in HDR:
            if zscale:
                colour = hdr_to_sdr(info) + ","
            else:
                unconverted.append(t["file"])
        span = f"start={t['start']:.3f}:end={t['start'] + t['length']:.3f}"
        parts.append(f"[{i}:v]trim={span},setpts=PTS-STARTPTS,{colour}fps={fps},scale={width}:{height}:"
                     f"force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
                     f"{tags}[v{i}]")
        if info["rate"] is not None:
            parts.append(f"[{i}:a]atrim={span},asetpts=PTS-STARTPTS,aresample=48000,"
                         f"aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
        else:
            parts.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={t['length']:.3f},asetpts=PTS-STARTPTS[a{i}]")
    joined = "".join(f"[v{i}][a{i}]" for i in range(len(takes)))
    parts.append(f"{joined}concat=n={len(takes)}:v=1:a=1[v][a]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
            "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(r.stderr.strip())
    print(f"Wrote {a.out}: {len(takes)} takes, {sum(t['length'] for t in takes):.1f} s.")
    if unconverted:
        print("HDR NOT converted (this FFmpeg has no zscale filter), so these will look washed out: "
              f"{', '.join(dict.fromkeys(unconverted))}. Install a full FFmpeg build, or turn HDR Video off on the phone.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="choose the part of each take to keep")
    p.add_argument("takes", nargs="+", help="the takes, in the order they appear; the last is the finished look")
    p.add_argument("--max", type=float, default=3.0, help="longest a take may be, in seconds (default 3)")
    p.add_argument("--opener", type=float, default=2.0, help="seconds of the last take to open the video with "
                   "(default 2; 0 for none)")
    p.add_argument("--opener-from", type=float, help="second of the last take where the opener starts")
    p.add_argument("--out", default="quickcuts.json")
    b = sub.add_parser("build", help="join the plan into one draft video")
    b.add_argument("plan")
    b.add_argument("--out", default="quickcuts.mp4")
    a = ap.parse_args()
    plan(a) if a.cmd == "plan" else build(a)


if __name__ == "__main__":
    main()
