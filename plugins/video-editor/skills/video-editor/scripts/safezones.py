"""Shows where TikTok, Instagram Reels and YouTube Shorts cover a vertical video with their buttons and text, and
checks that captions, titles and tags stay clear of them.

  python -I safezones.py <video or frame.png> [--at <seconds>] [--platforms tiktok,reels,shorts]
                         [--ass captions.ass] [--box "title:x,y,w,h" ...] [--out safezones.png]

Each app lays its interface over the bottom of the picture (the account name, the caption text, the music line), a
column on the right (like, comment, share) and a strip at the top (tabs, and the "Find related content" search bar,
which reaches about 200 px down and covers a handle placed there). The sizes below are for a
1080x1920 video and are scaled to the video's own size; they change a little between app versions and phones, so
treat them as a guide and leave a margin:

  platform   top   bottom   right   (pixels at 1080x1920)
  tiktok     210    320      120
  reels      210    310       85
  shorts     120    300       95

It writes a frame of the video (at --at seconds, default 1/3 of the way in) with the covered area of every platform
asked for shaded red and each platform's edge outlined (TikTok cyan, Reels magenta, Shorts yellow): look at it. The
picture in the clear middle is what every viewer sees.

With --ass it reads the captions' style (font size, MarginV, alignment) and the longest line, estimates where they
sit, and warns when they reach into a covered area. --box checks any other placement (a title, a product tag, the
handle), in pixels of the video: "title:90,300,900,220". Warnings only (exit 0): move what overlaps, for example a
larger --margin-v in captions.py, then check again. Only for vertical video. Needs FFmpeg.
"""
import argparse
import json
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

BASE_W, BASE_H = 1080, 1920
# Covered strips at 1080x1920: top, bottom, right (pixels).
PLATFORMS = {"tiktok": (210, 320, 120), "reels": (210, 310, 85), "shorts": (120, 300, 95)}
COLOURS = {"tiktok": "cyan", "reels": "magenta", "shorts": "yellow"}


def zones(width, height, platforms):
    """[(platform, part, x, y, w, h)] of the covered areas, scaled to the video's size."""
    sx, sy = width / BASE_W, height / BASE_H
    out = []
    for p in platforms:
        top, bottom, right = PLATFORMS[p]
        t, b, r = round(top * sy), round(bottom * sy), round(right * sx)
        out += [(p, "top", 0, 0, width, t), (p, "bottom", 0, height - b, width, b),
                (p, "right", width - r, t, r, height - t - b)]
    return out


def clear_area(width, height, platforms):
    """(x, y, w, h) that no platform asked for covers."""
    sx, sy = width / BASE_W, height / BASE_H
    top = max(round(PLATFORMS[p][0] * sy) for p in platforms)
    bottom = max(round(PLATFORMS[p][1] * sy) for p in platforms)
    right = max(round(PLATFORMS[p][2] * sx) for p in platforms)
    return 0, top, width - right, height - top - bottom


def overlap(box, zone):
    """Pixels of overlap between two (x, y, w, h) boxes, as (w, h), or None."""
    x, y, w, h = box
    zx, zy, zw, zh = zone
    ow = min(x + w, zx + zw) - max(x, zx)
    oh = min(y + h, zy + zh) - max(y, zy)
    return (ow, oh) if ow > 0 and oh > 0 else None


def ass_caption_box(text, width, height):
    """(x, y, w, h) the captions of an .ass file can fill, in pixels of the video, estimated from the style and the
    longest caption. None if the file has no style."""
    res = {k: int(v) for k, v in re.findall(r"^PlayRes([XY]):\s*(\d+)", text, re.M)}
    sx, sy = width / res.get("X", width), height / res.get("Y", height)
    fmt = re.search(r"^Format:\s*(.+)$", text.split("[V4+ Styles]", 1)[-1], re.M)
    style = re.search(r"^Style:\s*(.+)$", text, re.M)
    if not (fmt and style):
        return None
    s = dict(zip([f.strip() for f in fmt.group(1).split(",")], [v.strip() for v in style.group(1).split(",")]))
    size = float(s.get("Fontsize", 64)) * sy
    margin_v = float(s.get("MarginV", 0)) * sy
    margin_l = float(s.get("MarginL", 0)) * sx
    outline = (float(s.get("Outline", 0)) + float(s.get("Shadow", 0))) * sy
    align = int(s.get("Alignment", 2))
    lines, longest = 1, 1
    for d in re.findall(r"^Dialogue:(?:[^,]*,){9}(.*)$", text, re.M):
        plain = re.sub(r"\{[^}]*\}", "", d)
        parts = re.split(r"\\[Nn]", plain)
        lines = max(lines, len(parts))
        longest = max([longest] + [len(p) for p in parts])
    h = lines * size * 1.2 + 2 * outline
    w = min(width - 2 * margin_l, longest * size * 0.6 + 2 * outline)  # an average letter is about 0.6 em wide
    x = (width - w) / 2
    if align in (7, 8, 9):
        y = margin_v
    elif align in (4, 5, 6):
        y = (height - h) / 2
    else:
        y = height - margin_v - h
    return round(x), round(y), round(w), round(h)


def check(boxes, width, height, platforms):
    """Warnings for each named box that reaches into a covered area."""
    out = []
    for name, box in boxes:
        hits = {}
        for p, part, *zone in zones(width, height, platforms):
            o = overlap(box, zone)
            if o:
                hits.setdefault(part, []).append((p, o[1] if part != "right" else o[0]))
        for part, found in hits.items():
            worst = max(px for _, px in found)
            who = ", ".join(p for p, _ in found)
            fix = {"bottom": "raise it", "top": "lower it", "right": "narrow it or move it left"}[part]
            out.append(f"{name}: {worst} px inside the {part} area that {who} cover: {fix}")
    return out


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", path],
                         capture_output=True, text=True).stdout
    info = json.loads(out or "{}")
    st = (info.get("streams") or [{}])[0]
    return int(st.get("width", 0)), int(st.get("height", 0)), float(info.get("format", {}).get("duration") or 0)


def draw(path, at, out, width, height, platforms, boxes):
    filters = [f"drawbox=x={x}:y={y}:w={w}:h={h}:color=red@0.35:t=fill"
               for _, _, x, y, w, h in zones(width, height, platforms)]
    for p in platforms:
        cx, cy, cw, ch = clear_area(width, height, [p])
        filters.append(f"drawbox=x={cx}:y={cy}:w={cw}:h={ch}:color={COLOURS[p]}:t=4")
    for _, (x, y, w, h) in boxes:
        filters.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=white:t=3")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if at is not None:
        cmd += ["-ss", f"{at:.3f}"]
    cmd += ["-i", path, "-frames:v", "1", "-vf", ",".join(filters), out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr.strip() or "FFmpeg could not write the check frame.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="a vertical video, or a frame of one (png or jpg)")
    ap.add_argument("--at", type=float, help="seconds into the video for the check frame (default: a third of the way)")
    ap.add_argument("--platforms", default="tiktok,reels,shorts")
    ap.add_argument("--ass", help="captions.ass to check")
    ap.add_argument("--box", action="append", default=[], help='another placement: "name:x,y,w,h" in pixels')
    ap.add_argument("--out", default="safezones.png")
    a = ap.parse_args()

    platforms = [p.strip().lower() for p in a.platforms.split(",") if p.strip()]
    unknown = [p for p in platforms if p not in PLATFORMS]
    if unknown or not platforms:
        sys.exit(f"Unknown platform {', '.join(unknown)}: choose from {', '.join(PLATFORMS)}.")
    width, height, duration = probe(a.video)
    if not width:
        sys.exit(f"{a.video}: no picture found.")
    if width >= height:
        sys.exit(f"{a.video} is {width}x{height}: these covered areas are for vertical video only.")
    boxes = []
    if a.ass:
        box = ass_caption_box(open(a.ass, encoding="utf-8-sig").read(), width, height)
        if box:
            boxes.append(("the captions", box))
    for spec in a.box:
        name, _, nums = spec.rpartition(":")
        try:
            x, y, w, h = (int(float(v)) for v in nums.split(","))
        except ValueError:
            sys.exit(f'--box "{spec}": write it as "name:x,y,w,h".')
        boxes.append((name or "box", (x, y, w, h)))

    at = a.at if a.at is not None else (duration / 3 if duration > 1 else None)
    draw(a.video, at, a.out, width, height, platforms, boxes)
    cx, cy, cw, ch = clear_area(width, height, platforms)
    print(f"Clear on {', '.join(platforms)}: x {cx} to {cx + cw}, y {cy} to {cy + ch} "
          f"(of {width}x{height}). Keep captions, titles and tags inside it.")
    for name, (x, y, w, h) in boxes:
        print(f"  {name}: x {x} to {x + w}, y {y} to {y + h}")
    warns = check(boxes, width, height, platforms)
    for w in warns:
        print(f"WARN {w}")
    if boxes and not warns:
        print("Everything checked is clear of the apps' buttons and text.")
    print(f"Wrote {a.out}: look at it (red = covered by an app, outlines = each app's clear area).")


if __name__ == "__main__":
    main()
