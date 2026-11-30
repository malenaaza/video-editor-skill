"""A quick look at one stretch of an edit, without making the whole video again.

  python -I section.py <base video> --from <seconds> --to <seconds> [--overlay <file>@<seconds> ...]
                       [--ass captions.ass] [--fontsdir fonts] [--audio <mixed audio>] [--scale 0.5] [--out preview.mp4]

It puts together only that stretch (half a second either side) from the pieces the final video is made of:
  - <base video>: the picture the graphics go on (retouched.mp4, or clean.mp4 with no retouch), with its sound unless
    --audio gives the mixed sound of the whole video;
  - --overlay <file>@<seconds>: a transparent full-frame graphic (a .mov from Remotion) and the second of the video where
    it starts. Repeat it for every graphic that is in or near the stretch, in the layer order of the skill (title, product
    tags, emojis, then captions); one that started before the stretch is picked up where it is;
  - --ass: the captions file, burned in on top of the graphics (give it as it is; the path may be anywhere).
The result is small (half size by default, `--scale 1` for full size) and made quickly, for judging timing, position and
sound. It is NOT the deliverable: the final export is always made in full (Rule 6) and checked with checkexport.py.
Prints where the file is and the real range it shows. Needs FFmpeg.
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

PAD = 0.5


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"Can't read {path}: {r.stderr.strip()}")
    return json.loads(r.stdout)


def overlay_arg(text):
    m = re.fullmatch(r"(.+)@(\d+(?:\.\d+)?)", text)
    if not m:
        raise argparse.ArgumentTypeError(f"'{text}': write it as file@seconds, for example title.mov@2.5")
    return m.group(1), float(m.group(2))


def build(base, start, end, overlays, ass, fontsdir, audio, scale, out, has_audio):
    """The ffmpeg command for the stretch start..end (seconds of the finished video)."""
    length = end - start
    cmd = ["ffmpeg", "-v", "error", "-y"]
    # -copyts keeps every stream on the finished video's own clock, so a graphic that starts at 12.4 s and a caption at
    # 13.0 s land where they would in the full render; the clock is moved back to zero at the end of the chain.
    cmd += ["-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-copyts", "-i", base]
    for path, _ in overlays:
        cmd += ["-i", path]
    if audio:
        cmd += ["-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-copyts", "-i", audio]
    parts = ["[0:v]format=rgba[v0]"]
    last = "v0"
    for i, (_, at) in enumerate(overlays, 1):
        parts.append(f"[{i}:v]format=rgba,setpts=PTS-STARTPTS+{at}/TB[o{i}]")
        parts.append(f"[{last}][o{i}]overlay=0:0:format=rgb:eof_action=pass[v{i}]")
        last = f"v{i}"
    tail = ["format=yuv420p"]
    if ass:
        tail.append(f"ass={os.path.basename(ass)}" + (f":fontsdir={fontsdir}" if fontsdir else ""))
    if scale != 1:
        tail.append(f"scale=trunc(iw*{scale}/2)*2:trunc(ih*{scale}/2)*2")
    tail.append("setpts=PTS-STARTPTS")
    parts.append(f"[{last}]{','.join(tail)}[vout]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[vout]"]
    if audio:
        cmd += ["-map", f"{len(overlays) + 1}:a", "-af", "asetpts=PTS-STARTPTS"]
    elif has_audio:
        cmd += ["-map", "0:a", "-af", "asetpts=PTS-STARTPTS"]
    cmd += ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", out]
    return cmd


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("base")
    p.add_argument("--from", dest="start", type=float, required=True)
    p.add_argument("--to", dest="end", type=float, required=True)
    p.add_argument("--overlay", type=overlay_arg, action="append", default=[])
    p.add_argument("--ass")
    p.add_argument("--fontsdir")
    p.add_argument("--audio")
    p.add_argument("--scale", type=float, default=0.5)
    p.add_argument("--out")
    a = p.parse_args()

    for path in [a.base, a.audio, a.ass, *[o[0] for o in a.overlay]]:
        if path and not os.path.exists(path):
            sys.exit(f"Not found: {path}")
    if not 0 < a.scale <= 1:
        sys.exit("--scale is between 0 and 1 (0.5 is half size)")
    info = probe(a.base)
    total = float(info["format"]["duration"])
    if a.end <= a.start:
        sys.exit("--to must be after --from")
    if a.start >= total:
        sys.exit(f"The video is {total:.1f} s long: --from {a.start} is after its end")
    start, end = max(0.0, a.start - PAD), min(total, a.end + PAD)
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.base)), f"preview-{a.start:g}-{a.end:g}.mp4")
    out = os.path.abspath(out)
    base = os.path.abspath(a.base)
    overlays = [(os.path.abspath(path), at) for path, at in a.overlay]
    ass = os.path.abspath(a.ass) if a.ass else None
    fontsdir = a.fontsdir
    cmd = build(base, start, end, overlays, ass, fontsdir, os.path.abspath(a.audio) if a.audio else None, a.scale, out, has_audio)
    # ass wants a plain relative file name (Windows paths break the filter), so run from the folder that holds it
    r = subprocess.run(cmd, cwd=os.path.dirname(ass) if ass else None, capture_output=True, text=True, encoding="utf-8")
    if r.returncode or not os.path.exists(out):
        sys.exit(f"ffmpeg failed:\n{r.stderr.strip()}")
    shown = float(probe(out)["format"]["duration"])
    print(f"Preview of {start:.1f} to {end:.1f} s ({shown:.1f} s long, {'full' if a.scale == 1 else f'{a.scale:g}x'} size): {out}")
    print("Judge timing, position and sound. It is not the deliverable: the final export is made in full.")


if __name__ == "__main__":
    main()
