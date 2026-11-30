"""Measures how fast a video moves, so "edit it like this one" can be checked with numbers and not by eye.

  python -I pace.py measure <video> [--transcript <transcript.json>] [--out pace.json]
  python -I pace.py compare <reference-pace.json> <your-pace.json> [--tolerance 0.2]

measure prints, and saves as JSON:
  - length in seconds;
  - changes per second: how often the picture visibly changes (a cut, a zoom, a graphic or a layout switch coming in).
    Small movements of the speaker don't count. It is measured on a tiny, grey copy of the picture, ten frames a second;
    --threshold (default 6, on a scale of 0 to 255) is how big a change must be, and changes less than 0.3 s apart count once;
  - longest still stretch: the longest time with no change, in seconds (the start and the end of the video count);
  - words per second and first word: only with --transcript (transcribe.py's JSON, or Whisper's), because the picture
    alone can't tell them;

compare sets the reference beside your video and says, metric by metric, whether yours is within the tolerance
(20% by default; the first word may differ by 0.3 s). Exit 0: all within. Exit 1: something differs, with the numbers.
These are the pace of the picture and the voice, not a judgement of quality: a calm video is not wrong. The point is that
a reference "like this" and the edit made from it don't end up at two different speeds without anyone noticing.

Needs Python with numpy (the speech Python has it) and FFmpeg.
"""
import argparse
import json
import subprocess
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

FPS = 10              # frames a second looked at: enough to see a change, fast on a long video
SIZE = (64, 36)       # width, height of the grey copy
MERGE = 0.3           # changes closer than this count as one
FIRST_WORD_SLACK = 0.3


def probe_length(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"Can't read {path}: {r.stderr.strip()}")
    return float(json.loads(r.stdout)["format"]["duration"])


def small_frames(path):
    w, h = SIZE
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"fps={FPS},scale={w}:{h},format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"ffmpeg could not read {path}: {r.stderr.decode('utf-8', 'replace').strip()}")
    data = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(data) // (w * h)
    return data[: n * w * h].reshape(n, h * w).astype(np.int16)


def changes(frames, threshold):
    """Times (seconds) where the picture visibly changed, merged when closer than MERGE."""
    if len(frames) < 2:
        return []
    diff = np.abs(np.diff(frames, axis=0)).mean(axis=1)
    times = [(i + 1) / FPS for i, d in enumerate(diff) if d > threshold]
    merged = []
    for t in times:
        if not merged or t - merged[-1] >= MERGE:
            merged.append(round(t, 2))
    return merged


def words_of(transcript):
    out = []
    for seg in transcript.get("segments", []):
        for w in seg.get("words", []):
            if str(w.get("word", "")).strip():
                out.append(float(w["start"]))
    return out


def measure(video, transcript=None, threshold=6.0):
    length = probe_length(video)
    hits = changes(small_frames(video), threshold)
    marks = [0.0] + hits + [length]
    longest = max(b - a for a, b in zip(marks, marks[1:]))
    result = {"video": video.replace("\\", "/").split("/")[-1], "seconds": round(length, 2),
              "changes": len(hits), "changes_per_second": round(len(hits) / length, 2) if length else 0,
              "longest_still_seconds": round(longest, 2), "threshold": threshold}
    if transcript is not None:
        starts = words_of(transcript)
        if starts:
            result["words"] = len(starts)
            result["first_word_seconds"] = round(starts[0], 2)
            if len(starts) > 1:        # n words make n - 1 gaps between the first word and the last
                result["words_per_second"] = round((len(starts) - 1) / max(starts[-1] - starts[0], 1e-6), 2)
    return result


def show(m):
    print(f"{m['video']}: {m['seconds']:.1f} s")
    print(f"  picture changes: {m['changes']} ({m['changes_per_second']:.2f} a second), longest still stretch {m['longest_still_seconds']:.1f} s")
    if "words_per_second" in m:
        print(f"  voice: {m['words']} words, {m['words_per_second']:.2f} words a second, first word at {m['first_word_seconds']:.2f} s")
    else:
        print("  voice: no transcript given, so no words a second (add --transcript)")


# the numbers compared: JSON key, and its name for the user
METRICS = [("changes_per_second", "picture changes a second"),
           ("longest_still_seconds", "longest still stretch (s)"),
           ("words_per_second", "words a second")]


def compare(ref, mine, tolerance):
    problems, lines = [], []
    for key, label in METRICS:
        if key not in ref or key not in mine:
            lines.append(f"  {label}: not compared (missing in one of the two)")
            continue
        r, m = ref[key], mine[key]
        off = abs(m - r) / r if r else (0 if m == 0 else 1)
        ok = off <= tolerance
        lines.append(f"  {'OK  ' if ok else 'DIFF'} {label}: reference {r:g}, yours {m:g} ({(m - r) / r:+.0%})" if r else
                     f"  {'OK  ' if ok else 'DIFF'} {label}: reference {r:g}, yours {m:g}")
        if not ok:
            if key == "changes_per_second":
                problems.append("The picture changes " + ("less" if m < r else "more") + " often than in the reference: "
                                + ("add changes on stressed words (a zoom, a graphic, a layout switch)" if m < r else "calm it down"))
            elif key == "longest_still_seconds":
                problems.append("Your longest still stretch is " + ("longer" if m > r else "shorter")
                                + " than the reference's: " + ("put something on screen inside it" if m > r else "let a shot breathe"))
            else:
                problems.append("The voice is " + ("slower" if m < r else "faster") + " than the reference's"
                                + (" (a little speed-up or tighter pauses)" if m < r else ""))
    if "first_word_seconds" in ref and "first_word_seconds" in mine:
        d = mine["first_word_seconds"] - ref["first_word_seconds"]
        ok = abs(d) <= FIRST_WORD_SLACK
        lines.append(f"  {'OK  ' if ok else 'DIFF'} first word: reference {ref['first_word_seconds']:g} s, yours {mine['first_word_seconds']:g} s")
        if not ok:
            problems.append("The first word comes " + ("later" if d > 0 else "earlier") + " than in the reference")
    return lines, problems


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"Can't read {path}: {e}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("video")
    m.add_argument("--transcript")
    m.add_argument("--out")
    m.add_argument("--threshold", type=float, default=6.0)
    c = sub.add_parser("compare")
    c.add_argument("reference")
    c.add_argument("yours")
    c.add_argument("--tolerance", type=float, default=0.2)
    a = p.parse_args()
    if a.cmd == "measure":
        result = measure(a.video, load(a.transcript) if a.transcript else None, a.threshold)
        show(result)
        out = a.out or (a.video.rsplit(".", 1)[0] + "-pace.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1)
            f.write("\n")
        print(f"  saved {out}")
        return
    ref, mine = load(a.reference), load(a.yours)
    lines, problems = compare(ref, mine, a.tolerance)
    print(f"Pace: {mine.get('video', 'yours')} against {ref.get('video', 'the reference')} (within {a.tolerance:.0%})")
    print("\n".join(lines))
    if problems:
        print("\nDiffers:")
        print("\n".join(f"  - {x}" for x in problems))
        sys.exit(1)
    print("\nWithin the tolerance.")


if __name__ == "__main__":
    main()
