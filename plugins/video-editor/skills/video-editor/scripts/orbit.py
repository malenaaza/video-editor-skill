"""Makes things circle the speaker (the orbit effect): product cut-outs, logos, emojis or short words go round them,
passing in front of the chest and then behind the head, using the background-blur mask (bgmask.mkv) to know where the
speaker is.

  python -I orbit.py serum.png cream.png "✨" --say "mis tres favoritos" [--until "y ahora"]
  python -I orbit.py "text:IA" logo.png --at 3.0 --until-at 7.0 --font <brand font .ttf/.otf>
  options: --video retouched.mp4, --mask bgmask.mkv, --captions captions.json, --turn 4, --reverse, --size 0.2,
           --caption-top <px>, --head x0,y0,x1,y1, --accent-color "#FF4F8B", --edge 2.0,
           --encoder "<in-between encoder from my-setup.md>", --out orbit.mp4

One to six items, evenly spaced. An item is a picture file (a transparent cut-out is used as it is; a photo with no
transparency becomes a rounded card), an emoji, or "text:WORDS" (a pill in the accent colour; needs --font).

Times are seconds in the video, like captions.json. --say finds a phrase there: the items pop in from its first word
and leave by the end of that caption, or of the --until phrase. Give it 3 s or more, or nobody sees a whole turn.

The path is a flat ellipse round the head, measured on the mask over that stretch: behind the upper head, in front
below the chin, so nothing crosses the face. Items grow and brighten as they come forward. --head gives the head's box
in pixels when the measure is wrong (a raised hand above the head, a very wide hat). --caption-top keeps the front of
the path above the captions.

It writes orbit-back.mov and orbit-front.mov (the items behind and in front, transparent), orbit.txt (the FFmpeg
filter) and orbit-check.png (six moments of the real result: look at it with the user before the render), and prints the
command that renders <out>, sound copied. Needs FFmpeg, numpy and Pillow.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from behindtext import times_from_captions  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

NEAR, FAR = 1.0, 0.62        # an item's size at the front and at the back of the circle, as a share of --size
DIM = 0.72                   # brightness at the back
POP = 0.4                    # seconds an item takes to pop in, and to leave
EMOJI_FONTS = ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", "C:/Windows/Fonts/seguiemj.ttf",
               "/System/Library/Fonts/Apple Color Emoji.ttc"]


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"Can't read {path}: {out.stderr.strip()}")
    info = json.loads(out.stdout)
    s = info["streams"][0]
    return int(s["width"]), int(s["height"]), Fraction(s["r_frame_rate"]), float(info["format"].get("duration", 0))


# ---- the items -----------------------------------------------------------------------------------------------------

def load_item(spec, size, font, accent):
    """The item as an RGBA picture whose longer side is `size` pixels."""
    from PIL import Image, ImageDraw, ImageFont
    if spec.startswith("text:"):
        words = spec[5:].strip()
        if not words:
            sys.exit('"text:" needs words after it, for example "text:IA".')
        if not font:
            sys.exit(f'"{spec}" needs --font <the brand font file>.')
        face = ImageFont.truetype(str(font), 120)
        box = face.getbbox(words)
        w, h = box[2] - box[0], box[3] - box[1]
        img = Image.new("RGBA", (w + 120, h + 90), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=img.height // 2, fill=accent)
        d.text((60 - box[0], 45 - box[1]), words, font=face, fill="#FFFFFF")
    elif os.path.isfile(spec):
        img = Image.open(spec).convert("RGBA")
        solid = img.getextrema()[3][0] == 255
        if not solid and img.getchannel("A").getbbox() is None:
            sys.exit(f"{spec} is completely transparent.")
        if not solid:
            img = img.crop(img.getchannel("A").getbbox())
        else:                                                   # a photo: a rounded card with a white edge
            img.thumbnail((800, 800), Image.LANCZOS)
            side = max(img.size)
            edge, radius = max(2, side // 40), side // 10
            shape = Image.new("L", img.size, 0)
            ImageDraw.Draw(shape).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=radius, fill=255)
            img.putalpha(shape)
            card = Image.new("RGBA", (img.width + 2 * edge, img.height + 2 * edge), (0, 0, 0, 0))
            ImageDraw.Draw(card).rounded_rectangle((0, 0, card.width - 1, card.height - 1), radius=radius + edge,
                                                   fill="#FFFFFF")
            card.alpha_composite(img, (edge, edge))
            img = card
    elif any(c.isalnum() and c.isascii() for c in spec) or "." in spec:
        sys.exit(f'"{spec}" is not a file. Words are written "text:{spec}".')
    else:
        path = next((p for p in EMOJI_FONTS if os.path.exists(p)), None)
        if not path:
            sys.exit(f'No emoji font found for "{spec}": give a picture of it instead.')
        img = None
        for px in (109, 160, 137):                             # colour emoji fonts exist only at their own sizes
            try:
                face = ImageFont.truetype(path, px)
                img = Image.new("RGBA", (px * 3, px * 3), (0, 0, 0, 0))
                ImageDraw.Draw(img).text((px // 2, px // 2), spec, font=face, embedded_color=True)
                break
            except OSError:
                img = None
        if img is None or img.getchannel("A").getbbox() is None:
            sys.exit(f'The emoji "{spec}" could not be drawn: give a picture of it instead.')
        img = img.crop(img.getchannel("A").getbbox())
    k = size / max(img.size)
    return img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)


# ---- the path ------------------------------------------------------------------------------------------------------

def speaker_shape(mask, start, end, width=180):
    """(frames x h x w of True where the speaker is, scale back to the mask's own pixels), about 4 looks a second."""
    mw, mh, _, _ = probe(mask)
    h = max(2, round(mh * width / mw))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(mask),
                          "-vf", f"fps=4,scale={width}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, width) < 128


def measure_head(shape):
    """(x0, y0, x1, y1) of the head in the shape's pixels, or None. The top is where the speaker starts; the width is
    taken over the band where a head is, above the shoulders; a head is about 1.35 times as tall as it is wide."""
    h, w = shape.shape
    rows = np.flatnonzero(shape.sum(axis=1) >= max(3, 0.05 * w))
    if not len(rows):
        return None
    top = int(rows[0])
    spans = []
    for y in range(top, h):
        xs = np.flatnonzero(shape[y])
        if len(xs):
            spans.append((xs[0], xs[-1] + 1))
        seen = np.array(spans)
        head_w = float(np.percentile(seen[:, 1] - seen[:, 0], 75))
        if y - top >= 0.8 * head_w:                            # far enough down to have seen the widest part
            break
    seen = seen[len(seen) // 3:]
    x0, x1 = float(np.median(seen[:, 0])), float(np.median(seen[:, 1]))
    return x0, float(top), x1, top + 1.35 * (x1 - x0)


def plan_path(head, width, height, size, caption_top=None):
    """({cx, cy, rx, ry}, notes). Behind: the upper head. In front: under the chin, above the captions."""
    x0, y0, x1, y1 = head
    head_w, head_h = x1 - x0, y1 - y0
    notes = []
    cx = (x0 + x1) / 2
    back = max(y0 + 0.2 * head_h, size * FAR / 2)
    front = y1 + size * NEAR * 0.55
    floor = (caption_top if caption_top else 0.70 * height) - size * NEAR * 0.55
    if front > floor:
        front = floor
        notes.append("the captions are close under the chin, so the front of the circle passes nearer the face: check it, "
                     "or use a smaller --size")
    if front - back < size * 0.5 or front - size * NEAR * 0.5 < y0 + 0.75 * head_h:   # it would cross the mouth
        return None, ["there is no room between the head and the captions for a circle: use a smaller --size, or skip it "
                      "here (a close-up)"]
    rx = head_w / 2 + size * 0.75
    most = max(width - cx, cx)                                 # the item's centre may touch the frame's side, not leave
    if rx > most:
        rx = most
        notes.append("the speaker fills the width, so items leave the frame a little at the sides")
    return {"cx": cx, "cy": (back + front) / 2, "rx": rx, "ry": (front - back) / 2}, notes


def item_at(path, k, count, t, length, turn, reverse):
    """(x, y, size share, depth -1..1, in front?) of item k, `t` seconds into the stretch; None before it is in."""
    begin = k * min(0.15, length * 0.06)
    p = min((t - begin) / POP, (length - t) / POP, 1.0)
    if p <= 0:
        return None
    pop = 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2 if t - begin < POP else p   # overshoots a little on the way in
    angle = math.pi / 2 + 2 * math.pi * (k / count + (-1 if reverse else 1) * t / turn)
    depth = math.sin(angle)
    share = (FAR + (NEAR - FAR) * (depth + 1) / 2) * pop
    return path["cx"] + path["rx"] * math.cos(angle), path["cy"] + path["ry"] * depth, share, depth, depth >= 0


def swap_overlap(shape, scale, path, size):
    """Share of an item's box that lies on the speaker where it changes from front to back (the two ends of the path)."""
    h, w = shape.shape
    half = size * (NEAR + FAR) / 4 / scale
    y = path["cy"] / scale
    worst = 0.0
    for x in ((path["cx"] - path["rx"]) / scale, (path["cx"] + path["rx"]) / scale):
        part = shape[max(0, int(y - half)):min(h, int(y + half) + 1), max(0, int(x - half)):min(w, int(x + half) + 1)]
        if part.size:
            worst = max(worst, float(part.mean()))
    return worst


def draw(items, path, box, frame, fps, length, turn, reverse):
    """(back layer, front layer) of one frame, both RGBA pictures of `box` (x, y, w, h)."""
    from PIL import Image, ImageEnhance
    layers = [Image.new("RGBA", box[2:], (0, 0, 0, 0)) for _ in range(2)]
    placed = []
    for k, img in enumerate(items):
        at = item_at(path, k, len(items), float(frame / fps), length, turn, reverse)
        if at:
            placed.append((at, img))
    for (x, y, share, depth, front), img in sorted(placed, key=lambda p: p[0][3]):   # the nearest last, on top
        w, h = img.width * share, img.height * share
        left, top = x - w / 2 - box[0], y - h / 2 - box[1]
        ox, oy = math.floor(left) - 1, math.floor(top) - 1
        out = (math.ceil(w) + 4, math.ceil(h) + 4)
        # placed between pixels, not on whole ones: a slow item would tremble
        piece = img.transform(out, Image.AFFINE, (1 / share, 0, (ox - left) / share, 0, 1 / share, (oy - top) / share),
                              Image.BICUBIC)
        light = DIM + (1 - DIM) * (depth + 1) / 2
        if light < 0.995:
            piece = ImageEnhance.Brightness(piece).enhance(light)
        layer = layers[1 if front else 0]
        cut = (max(0, -ox), max(0, -oy))
        if cut[0] < piece.width and cut[1] < piece.height:
            layer.alpha_composite(piece, (max(0, ox), max(0, oy)), cut)
    return layers


def area(items, path, width, height):
    """The part of the frame the items ever touch, (x, y, w, h) with even numbers."""
    half = max(max(i.size) for i in items) * 1.15 / 2 + 4
    x0 = max(0, int(path["cx"] - path["rx"] - half)) // 2 * 2
    y0 = max(0, int(path["cy"] - path["ry"] - half)) // 2 * 2
    x1 = min(width, int(path["cx"] + path["rx"] + half) + 2) // 2 * 2
    y1 = min(height, int(path["cy"] + path["ry"] + half) + 2) // 2 * 2
    return x0, y0, x1 - x0, y1 - y0


# ---- FFmpeg --------------------------------------------------------------------------------------------------------

def build_filter(width, height, fps, first, count, box, edge):
    """[0] video, [1] mask, [2] items behind, [3] items in front."""
    begin, end = float(first / fps), float((first + count) / fps)
    alpha = f"[1:v]format=gray,scale={width}:{height},negate"
    if edge and abs(edge - 1) > 1e-6:
        alpha += f",lut=y='clip((val-128)*{edge:g}+128,0,255)'"
    layer = f"setpts=PTS-STARTPTS+{begin:.6f}/TB,scale=out_color_matrix=bt709:out_range=tv,format=yuva444p"
    half = 0.5 / float(fps)
    on = f"enable='between(t,{begin - half:.4f},{end - half:.4f})'"
    return ";\n".join([
        "[0:v]split[base][top]",
        alpha + "[a]",
        "[top][a]alphamerge[speaker]",
        f"[2:v]{layer}[behind]",
        f"[3:v]{layer}[front]",
        f"[base][behind]overlay=x={box[0]}:y={box[1]}:eof_action=pass:{on}[v1]",
        f"[v1][speaker]overlay=x=0:y=0:eof_action=pass:{on}[v2]",
        f"[v2][front]overlay=x={box[0]}:y={box[1]}:eof_action=pass:{on},format=yuv420p[v]",
    ]) + "\n"


def write_layers(items, path, box, fps, count, length, turn, reverse):
    writers = [subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s",
                                 f"{box[2]}x{box[3]}", "-r", str(fps), "-i", "-", "-c:v", "qtrle", name],
                                stdin=subprocess.PIPE) for name in ("orbit-back.mov", "orbit-front.mov")]
    for n in range(count):
        for writer, layer in zip(writers, draw(items, path, box, n, fps, length, turn, reverse)):
            writer.stdin.write(layer.tobytes())
    for writer in writers:
        writer.stdin.close()
        if writer.wait():
            sys.exit("FFmpeg could not write the items' layers.")


def check_sheet(video, mask, items, path, box, width, height, fps, first, count, length, turn, reverse, edge, out):
    """Six moments of the real result, put together here from the same layers and mask."""
    from PIL import Image

    def still(source, t, vf, mode):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", str(source), "-frames:v", "1", "-vf",
                              f"scale={width}:{height}", "-pix_fmt", vf, "-f", "rawvideo", "-"], capture_output=True).stdout
        return Image.frombytes(mode, (width, height), raw) if raw else None

    tiles = []
    for i in range(6):
        n = min(count - 1, round(count * (i + 0.5) / 6))
        t = float((first + n) / fps)
        shot, bg = still(video, t, "rgb24", "RGB"), still(mask, t, "gray", "L")
        if shot is None or bg is None:
            continue
        back, front = draw(items, path, box, n, fps, length, turn, reverse)
        firm = bg.point(lambda v: max(0, min(255, round((255 - v - 128) * (edge or 1) + 128))))
        done = shot.convert("RGBA")
        done.alpha_composite(back, box[:2])
        done.paste(shot, (0, 0), firm)
        done.alpha_composite(front, box[:2])
        tiles.append(done.convert("RGB").resize((360, round(360 * height / width))))
    if not tiles:
        return False
    sheet = Image.new("RGB", (360 * 3, tiles[0].height * 2))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (360 * (i % 3), tile.height * (i // 3)))
    sheet.save(out)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="+", help='picture files, emojis, or "text:WORDS" (one to six)')
    ap.add_argument("--say", help="a phrase from captions.json where the items appear")
    ap.add_argument("--until", help="with --say: the phrase where they go (default: the end of that caption)")
    ap.add_argument("--at", type=float, help="seconds where they appear (instead of --say)")
    ap.add_argument("--until-at", type=float, help="seconds where they go (also works with --say)")
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--video", default="retouched.mp4")
    ap.add_argument("--mask", default="bgmask.mkv")
    ap.add_argument("--font", help="the brand font file, for text: items")
    ap.add_argument("--accent-color", default="#FF4F8B", help="the pill behind text: items")
    ap.add_argument("--size", type=float, default=0.2, help="an item's longer side at the front, as a share of the "
                    "frame's shorter side")
    ap.add_argument("--turn", type=float, default=4.0, help="seconds for one full circle (under 3 is hard to look at)")
    ap.add_argument("--reverse", action="store_true", help="circle the other way")
    ap.add_argument("--head", help="the head's box in pixels, x0,y0,x1,y1, when the measure is wrong")
    ap.add_argument("--caption-top", type=float, help="where the caption area starts, in pixels (my-setup.md)")
    ap.add_argument("--edge", type=float, default=2.0, help="how much firmer the mask's edge is made (1: as built)")
    ap.add_argument("--encoder", default="-c:v libx264 -preset medium -crf 10 -pix_fmt yuv420p",
                    help="the in-between encoder line from my-setup.md")
    ap.add_argument("--out", default="orbit.mp4")
    a = ap.parse_args()

    if len(a.items) > 6:
        sys.exit(f"{len(a.items)} items are too many to follow: six at most, three or four look best.")
    if a.turn <= 0 or not 0.05 <= a.size <= 0.5:
        sys.exit("--turn must be more than 0, and --size between 0.05 and 0.5.")
    for f in (a.video, a.mask):
        if not Path(f).is_file():
            sys.exit(f"Not found: {f}" + (" (build it with the background-blur step, references/retouch.md)"
                                          if f == a.mask else ""))
    if a.say:
        start, end = times_from_captions(a.captions, a.say, a.until, "items circling")
        end = a.until_at if a.until_at is not None else end
    elif a.at is not None and a.until_at is not None:
        start, end = a.at, a.until_at
    else:
        sys.exit("Give --say (and optionally --until), or --at and --until-at.")
    width, height, fps, total = probe(a.video)
    if total and end > total + 0.05:
        sys.exit(f"The items leave at {end:.2f} s, after the video ends ({total:.2f} s).")
    if end - start < 1.5:
        sys.exit(f"{end - start:.2f} s is too short for a circle: give 3 s or more (--until or --until-at).")
    if end - start < a.turn * 0.75:
        print(f"WARN {end - start:.1f} s shows less than a full turn ({a.turn:g} s): a longer stretch looks better.")
    mask_length = probe(a.mask)[3]
    if total and mask_length and abs(total - mask_length) > 0.2:
        print(f"WARN {a.mask} lasts {mask_length:.2f} s and {a.video} {total:.2f} s. The mask must be built on the same cut, "
              "or the speaker and the mask drift apart.")

    first, last = round(start * fps), round(end * fps)
    count = last - first
    length = float(count / fps)
    size = a.size * min(width, height)
    shapes = speaker_shape(a.mask, start, end)
    if not len(shapes) or not shapes.any():
        sys.exit(f"The mask shows no speaker from {start:.2f} to {end:.2f} s.")
    shape = shapes.mean(axis=0) >= 0.5
    scale = width / shape.shape[1]
    if a.head:
        try:
            head = tuple(float(v) for v in a.head.split(","))
            x0, y0, x1, y1 = head
        except ValueError:
            sys.exit('--head is "x0,y0,x1,y1" in pixels.')
        if x1 <= x0 or y1 <= y0:
            sys.exit('--head is "x0,y0,x1,y1", left and top first.')
    else:
        small = measure_head(shape)
        if small is None:
            sys.exit("No head found in the mask: give its box with --head x0,y0,x1,y1.")
        head = tuple(v * scale for v in small)
        centres = [(m[0] + m[2]) / 2 for m in map(measure_head, shapes) if m]
        if centres and (max(centres) - min(centres)) > 0.1 * shape.shape[1]:
            print("WARN the speaker moves sideways in this stretch and the circle stays still: choose a calmer one.")
    print("Head: " + ", ".join(f"{v:.0f}" for v in head) + " (x0, y0, x1, y1 in pixels).")
    path, notes = plan_path(head, width, height, size, a.caption_top)
    if path is None:
        sys.exit(notes[0][0].upper() + notes[0][1:] + ".")
    if swap_overlap(shape, scale, path, size) > 0.15:
        notes.append("where items change from front to back they still touch the speaker (shoulders, a raised arm), so they "
                     "may jump there: look at orbit-check.png, and try a smaller --size")
    for note in notes:
        print(f"WARN {note}.")

    items = [load_item(spec, size, a.font, a.accent_color) for spec in a.items]
    box = area(items, path, width, height)
    write_layers(items, path, box, fps, count, length, a.turn, a.reverse)
    Path("orbit.txt").write_text(build_filter(width, height, fps, first, count, box, a.edge), "utf-8")
    print(f"Wrote orbit-back.mov, orbit-front.mov and orbit.txt: {len(items)} item(s) from {start:.2f} to {end:.2f} s, "
          f"a turn every {a.turn:g} s.")
    if check_sheet(a.video, a.mask, items, path, box, width, height, fps, first, count, length, a.turn, a.reverse, a.edge,
                   "orbit-check.png"):
        print("Wrote orbit-check.png: look at it with the user before the render. Nothing may cross the face, and the "
              "items behind must be hidden by the head.")
    print("Render with (FFmpeg 6 or older: -filter_complex_script instead of -/filter_complex):")
    print(f'  ffmpeg -i "{a.video}" -i "{a.mask}" -i orbit-back.mov -i orbit-front.mov -/filter_complex orbit.txt '
          f'-map "[v]" -map 0:a? {a.encoder} -c:a copy "{a.out}"')


if __name__ == "__main__":
    main()
