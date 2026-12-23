"""Floating screens: small, slightly see-through screens fly out of the speaker's laptop (or phone, or hands) on the
words they say, float beside their head and change places in front of them, then go back in.

  python -I screens.py timeline.mp4@cortar chat.png@subtítulos "reel.mp4@buscar música" --until "se lo pido a Claude"
  python -I screens.py folders.png@2.4 chat.png@3.6 --until-at 9 --laptop 540,1250
  options: --video retouched.mp4, --mask bgmask.mkv, --captions captions.json, --swap 2.0, --no-swap, --behind, --opacity 0.8,
           --size 1.0, --stay, --caption-top <px>, --head x0,y0,x1,y1, --edge 2.0,
           --encoder "<in-between encoder from my-setup.md>", --out screens.mp4

One to four screens, each a picture or a video (it plays, and repeats if it is short), then "@" and when it comes out: a
phrase from captions.json, or seconds in the video. --until (a phrase) or --until-at (seconds) is when they are all
sucked back in; with --stay they fade out instead. Every --swap seconds they glide to each other's places, in front
of the chest and under the chin, growing or shrinking on the way; with --behind they pass behind the head instead. --laptop is the point they come out of, in pixels (default: in front of the chest).

They are placed from the head, measured on the background-blur mask (bgmask.mkv): beside it, inside what Instagram
shows. A close-up has no room, and it says so.

It writes screens-back.mov and screens-front.mov (behind and in front of the speaker, transparent), screens.txt (the
FFmpeg filter) and screens-check.png (six moments of the real result: look at it with the user before the render), and
prints the times for a soft whoosh and the command that renders <out>, sound copied. Needs FFmpeg, numpy and Pillow.
"""
import argparse
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from behindtext import times_from_captions  # noqa: E402
from orbit import build_filter, check_sheet, measure_head, probe, speaker_shape, write_layers  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

FLY, SWAP, LEAVE = 0.75, 1.0, 0.55      # seconds to come out, to change places, to go back in
SIDE, TOP = 0.055, 0.125                # shares of the frame that phones and Instagram's menu hide
STILLS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


# ---- the screens' pictures -----------------------------------------------------------------------------------------

def split_item(text):
    """("file", seconds or None, phrase or None) from "file@when"."""
    name, at, when = text.rpartition("@")
    if not at or not name or not when.strip():
        sys.exit(f'"{text}": say when it comes out, for example "{name or text}@3.5" or "{name or text}@the phrase".')
    if not os.path.isfile(name):
        sys.exit(f'"{name}" is not a file.')
    try:
        return name, float(when.replace(",", ".")), None
    except ValueError:
        return name, None, when.strip()


def frame_of(w, h):
    """(glass, light): the rounded shape of a w x h screen, and its bright edge with a soft glow, `pad` px larger."""
    from PIL import Image, ImageDraw, ImageFilter
    pad, radius, line = max(10, w // 16), max(6, min(w, h) // 16), max(2, min(w, h) // 90)
    glass = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glass).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    edge = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(edge).rounded_rectangle((pad - line, pad - line, pad + w + line - 1, pad + h + line - 1),
                                           radius=radius + line, outline=255, width=line)
    glow = edge.filter(ImageFilter.GaussianBlur(pad / 3)).point(lambda v: min(255, int(v * 2.2)))
    light = Image.fromarray(np.maximum(np.asarray(edge) * 0.85, np.asarray(glow) * 0.6).astype(np.uint8))
    return glass, light, pad


class Screen:
    def __init__(self, name, box, fps, seconds, opacity):
        from PIL import Image
        w, h, _, _ = probe(name)
        k = min(box[0] / w, box[1] / h)
        self.w, self.h = max(8, round(w * k)), max(8, round(h * k))
        still = name.lower().endswith(STILLS)
        cmd = ["ffmpeg", "-v", "error"] + ([] if still else ["-stream_loop", "-1"]) + ["-i", name]
        cmd += ["-frames:v", "1"] if still else ["-t", f"{seconds:.3f}"]
        vf = f"scale={self.w}:{self.h}:flags=area" + ("" if still else f",fps={fps}")
        raw = subprocess.run(cmd + ["-vf", vf, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
        self.frames = np.frombuffer(raw, np.uint8).reshape(-1, self.h, self.w, 3)
        if not len(self.frames):
            sys.exit(f"Can't read any picture from {name}.")
        glass, light, self.pad = frame_of(self.w, self.h)
        self.glass = glass.point(lambda v: round(v * opacity))
        self.light = Image.merge("RGBA", [Image.new("L", light.size, 255)] * 3 + [light])

    def picture(self, n):
        from PIL import Image
        glass = Image.fromarray(self.frames[max(0, min(n, len(self.frames) - 1))]).convert("RGBA")
        glass.putalpha(self.glass)
        img = Image.new("RGBA", self.light.size, (255, 255, 255, 0))
        img.paste(glass, (self.pad, self.pad))
        return Image.alpha_composite(img, self.light)


# ---- where and when ------------------------------------------------------------------------------------------------

def places(head, width, height, count, size=1.0, caption_top=None, behind=False):
    """([(x, y, turn, size)], (width, height) of the largest screen), or (None, why). The places have different sizes, so a
    screen grows or shrinks when it moves to another."""
    x0, y0, x1, y1 = head
    head_w, head_h = x1 - x0, y1 - y0
    left, right, top = SIDE * width, (1 - SIDE) * width, TOP * height
    tuck = 0.12 * head_w if behind else -0.02 * width       # behind, its inner side may go a little under the hair
    room = [x0 + tuck - left, right - x1 + tuck]
    if min(room) < 0.2 * width:
        return None, "the head fills the picture: there is no room beside it for screens. Use a wider shot"
    bw = min(min(room), 0.42 * width) * size
    lx, rx, mid = left + room[0] / 2, right - room[1] / 2, y0 + 0.35 * head_h
    floor = min(caption_top or height, 0.84 * height)
    if count <= 2:
        bh = min(0.26 * height, 2 * (mid - top)) * size
        spots = [(lx, mid + 0.04 * bh, 1, 1.0), (rx, mid - 0.12 * bh, -1, 0.72)]
    elif count == 3 and y0 - top > 0.13 * height:           # room over the head for the third
        bh = min(0.22 * height, y0 - top) * size
        spots = [(lx, mid + 0.3 * bh, 1, 1.0), (rx, mid + 0.15 * bh, -1, 0.78), ((x0 + x1) / 2, top + (y0 - top) / 2, 0, 0.9)]
    else:
        span = min(floor, y1 + 0.75 * head_h) - top
        bh = min(0.2 * height, span / 2 - 0.02 * height) * size
        up, down = top + span * 0.25, top + span * 0.75
        spots = [(lx, up, 1, 1.0), (rx, up, -1, 0.74), (rx, down, -1, 1.0), (lx, down, 1, 0.74)][:count]
    if bh < 0.08 * height:
        return None, "there is too little height for the screens here: use fewer of them, or a wider shot"
    return spots, (round(bw), round(bh))


def plan(starts, end, swap):
    """For each screen its moves [(from s, to s, place it leaves or None, place it goes to)]. Swaps keep clear of a
    screen that is coming out, and of the end."""
    order = sorted(range(len(starts)), key=lambda i: starts[i])
    moves, place, t = {}, {}, None
    for n, i in enumerate(order):
        after = starts[order[n + 1]] if n + 1 < len(order) else end - 0.25
        free = next(p for p in range(len(starts)) if p not in place.values())
        moves[i], place[i] = [(starts[i], starts[i] + FLY, None, free)], free
        t = starts[i] + FLY + 0.5
        while swap and len(place) > 1 and t + SWAP <= after:
            ring = sorted(place, key=lambda k: place[k])
            goes = {k: place[ring[(j + 1) % len(ring)]] for j, k in enumerate(ring)}
            for k in ring:
                moves[k].append((t, t + SWAP, place[k], goes[k]))
            place.update(goes)
            t += max(swap, SWAP + 0.3)
    return [moves[i] for i in range(len(starts))]


def ease(p):
    p = min(1.0, max(0.0, p))
    return p * p * p * (p * (6 * p - 15) + 10)


def where(moves, k, spots, laptop, t, end, stay, chest=None, aside=0.0):
    """(x, y, scale, turn, opacity, in front?) of screen k at `t`, or None when it isn't there. `chest` is the (y, y) where
    screens cross in front, to the right and to the left; None: they pass behind the head. `aside` is how
    far to the right a screen goes round the face to or from the place over the head."""
    begin = moves[0][0]
    if t < begin or t >= end + LEAVE:
        return None
    x = y = turn = 0.0
    scale, light, front = 1.0, 1.0, False
    for a, b, leaves, goes in moves:
        if t < a:
            break
        tx, ty, tt, tz = spots[goes]
        p = min(1.0, (t - a) / (b - a))
        if leaves is None:                                  # out of the laptop: sideways first, so it goes round the face
            q = 1 - (1 - p) ** 3
            x = laptop[0] + (tx - laptop[0]) * (1 - (1 - q) ** 1.7)
            y = laptop[1] + (ty - laptop[1]) * q ** 1.7
            x += 0 if tt else aside * math.sin(math.pi * q) ** 0.6
            scale, light, turn, front = tz * (0.12 + 0.88 * q), min(1.0, p * 5), tt * (3 - 2 * q), bool(chest) or p < 0.55
        else:                                               # to another place, bowing up or down so that two don't collide
            sx, sy, st, sz = spots[leaves]
            q, bow, arch = ease(p), (-1 if k % 2 else 1) * 0.16 * abs(tx - sx), 1.0
            if chest and st * tt < 0:                       # from side to side: down, across the chest, and up again
                q = ease(p * 1.2 if tx > sx else p * 1.2 - 0.2)     # one a little before the other
                bow, arch = chest[0 if tx > sx else 1] - (sy + ty) / 2, 0.55
            elif chest:
                bow = 0.0
            across, along = q, q
            if chest and st * tt == 0 and st != tt:         # to or from over the head: round the corner, not over the eyes
                across, along = (q ** 2.5, 1 - (1 - q) ** 2.5) if tt == 0 else (1 - (1 - q) ** 2.5, q ** 2.5)
            x, y = sx + (tx - sx) * across, sy + (ty - sy) * along + bow * max(0.0, math.sin(math.pi * q)) ** arch
            scale, turn, front = (sz + (tz - sz) * q) * (1 - 0.1 * math.sin(math.pi * q)), st + (tt - st) * q, bool(chest)
    drift = min(1.0, max(0.0, t - begin - FLY))
    y += drift * laptop[1] * 0.006 * math.sin(1.9 * t + 2.1 * k)
    if t > end:
        p = (t - end) / LEAVE
        if stay:
            return x, y, scale, turn, light * (1 - p), front
        q = p ** 2
        x, y = x + (laptop[0] - x) * q ** 1.7 + (0 if turn else aside * math.sin(math.pi * q) ** 0.6), y + (laptop[1] - y) * (1 - (1 - q) ** 1.7)
        scale, light, front = scale * (1 - 0.88 * q), min(1.0, (1 - p) * 5), bool(chest) or p > 0.45
    return x, y, scale, turn, light, front


# ---- drawing -------------------------------------------------------------------------------------------------------

def tilted(img, x, y, scale, turn, light, box):
    """(picture, left, top) of a screen seen a little from the side: the edge nearer the speaker is farther away."""
    from PIL import Image
    w, h = img.size
    dx, dy = w * scale / 2 * (1 - 0.06 * min(1.5, abs(turn))), h * scale / 2
    far, near = dy * (1 - 0.07 * abs(turn)), dy * (1 + 0.04 * abs(turn))
    lh, rh = (near, far) if turn > 0 else (far, near)
    left, top = math.floor(x - dx) - 2, math.floor(y - max(lh, rh)) - 2
    size = (math.ceil(2 * dx) + 5, math.ceil(2 * max(lh, rh)) + 5)
    ox, oy = x - left, y - top
    to = [(ox - dx, oy - lh), (ox + dx, oy - rh), (ox + dx, oy + rh), (ox - dx, oy + lh)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    rows, want = [], []
    for (u, v), (s, r) in zip(to, src):
        rows += [[u, v, 1, 0, 0, 0, -s * u, -s * v], [0, 0, 0, u, v, 1, -r * u, -r * v]]
        want += [s, r]
    if scale < 0.6:                                         # made smaller first, or thin lines sparkle
        k = max(0.1, scale * 1.4)
        img = img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.BILINEAR)
        kx, ky = img.width / w, img.height / h
        rows = [[*r[:6], r[6] * (kx if i % 2 == 0 else ky), r[7] * (kx if i % 2 == 0 else ky)] for i, r in enumerate(rows)]
        want = [v * (kx if i % 2 == 0 else ky) for i, v in enumerate(want)]
    out = img.transform(size, Image.PERSPECTIVE, tuple(np.linalg.solve(np.array(rows, float), np.array(want, float))),
                        Image.BICUBIC, fillcolor=(255, 255, 255, 0))
    if light < 0.999:
        out.putalpha(out.getchannel("A").point(lambda v: round(v * light)))
    return out, left - box[0], top - box[1]


def put(layer, piece, left, top):
    cut = (max(0, -left), max(0, -top))
    if cut[0] < piece.width and cut[1] < piece.height and left < layer.width and top < layer.height:
        layer.alpha_composite(piece, (max(0, left), max(0, top)), cut)


def blurred(img, now, before, box):
    """The screen smeared along the way it moved during half a frame, as a camera sees it."""
    from PIL import Image
    steps = 5
    seen = [tilted(img, *(b + (a - b) * (0.5 + 0.5 * i / (steps - 1)) for a, b in zip(now[:4], before[:4])), now[4], box)
            for i in range(steps)]
    x0, y0 = min(s[1] for s in seen), min(s[2] for s in seen)
    x1, y1 = max(s[1] + s[0].width for s in seen), max(s[2] + s[0].height for s in seen)
    total = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    for pic, x, y in seen:
        a = np.asarray(pic, np.float32)
        part = total[y - y0:y - y0 + pic.height, x - x0:x - x0 + pic.width]
        part[..., 3] += a[..., 3]
        part[..., :3] += a[..., :3] * a[..., 3:]
    total[..., :3] /= np.maximum(total[..., 3:], 1e-3)
    total[..., 3] /= steps
    return Image.fromarray(np.clip(total + 0.5, 0, 255).astype(np.uint8), "RGBA"), x0, y0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("screens", nargs="+", help='"file@phrase" or "file@seconds" (one to four pictures or videos)')
    ap.add_argument("--until", help="the phrase from captions.json where they go back in")
    ap.add_argument("--until-at", type=float, help="seconds where they go back in")
    ap.add_argument("--laptop", help="x,y in pixels: where they come out of")
    ap.add_argument("--stay", action="store_true", help="fade out in place instead of going back in")
    ap.add_argument("--swap", type=float, default=2.0, help="seconds between changes of place (1.2 or more)")
    ap.add_argument("--no-swap", action="store_true", help="they float but keep their places")
    ap.add_argument("--behind", action="store_true", help="they change places behind the head, not in front of the chest")
    ap.add_argument("--opacity", type=float, default=0.8, help="0.5 (very see-through) to 1 (solid)")
    ap.add_argument("--size", type=float, default=1.0, help="0.6 to 1: smaller screens")
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--video", default="retouched.mp4")
    ap.add_argument("--mask", default="bgmask.mkv")
    ap.add_argument("--head", help="the head's box in pixels, x0,y0,x1,y1, when the measure is wrong")
    ap.add_argument("--caption-top", type=float, help="where the caption area starts, in pixels (my-setup.md)")
    ap.add_argument("--edge", type=float, default=2.0, help="how much firmer the mask's edge is made (1: as built)")
    ap.add_argument("--encoder", default="-c:v libx264 -preset medium -crf 10 -pix_fmt yuv420p",
                    help="the in-between encoder line from my-setup.md")
    ap.add_argument("--out", default="screens.mp4")
    a = ap.parse_args()

    if len(a.screens) > 4:
        sys.exit(f"{len(a.screens)} screens are too many to look at: four at most, two or three look best.")
    if not 0.5 <= a.opacity <= 1 or not 0.6 <= a.size <= 1 or a.swap < 1.2:
        sys.exit("--opacity goes from 0.5 to 1, --size from 0.6 to 1, and --swap is 1.2 or more.")
    for f in (a.video, a.mask):
        if not Path(f).is_file():
            sys.exit(f"Not found: {f}" + (" (build it with the background-blur step, references/retouch.md)"
                                          if f == a.mask else ""))
    items = [split_item(s) for s in a.screens]
    starts = [at if at is not None else times_from_captions(a.captions, say, None, "a screen")[0] for _, at, say in items]
    if a.until:
        end = times_from_captions(a.captions, a.until, None, "the screens leaving")[0]
    elif a.until_at is not None:
        end = a.until_at
    else:
        sys.exit("Say when they go back in: --until <phrase> or --until-at <seconds>.")
    width, height, fps, total = probe(a.video)
    if total and end + LEAVE > total + 0.05:
        sys.exit(f"The screens are gone at {end + LEAVE:.2f} s, after the video ends ({total:.2f} s): use an earlier --until.")
    if end - max(starts) < FLY + 0.3:
        sys.exit(f"The last screen comes out at {max(starts):.2f} s and they all leave at {end:.2f} s: leave 1.1 s or more.")
    ordered = sorted(starts)
    if any(y - x < 0.3 for x, y in zip(ordered, ordered[1:])):
        print("WARN two screens come out less than 0.3 s apart: they cover each other. Use words farther apart.")
    mask_length = probe(a.mask)[3]
    if total and mask_length and abs(total - mask_length) > 0.2:
        print(f"WARN {a.mask} lasts {mask_length:.2f} s and {a.video} {total:.2f} s. The mask must be built on the same cut, "
              "or the speaker and the mask drift apart.")

    first, last = round(min(starts) * fps), round((end + LEAVE) * fps)
    count = last - first
    shapes = speaker_shape(a.mask, min(starts), end + LEAVE)
    if not len(shapes) or not shapes.any():
        sys.exit(f"The mask shows no speaker from {min(starts):.2f} to {end:.2f} s.")
    shape = shapes.mean(axis=0) >= 0.5
    if a.head:
        try:
            x0, y0, x1, y1 = head = tuple(float(v) for v in a.head.split(","))
        except ValueError:
            sys.exit('--head is "x0,y0,x1,y1" in pixels.')
        if x1 <= x0 or y1 <= y0:
            sys.exit('--head is "x0,y0,x1,y1", left and top first.')
    else:
        small = measure_head(shape)
        if small is None:
            sys.exit("No head found in the mask: give its box with --head x0,y0,x1,y1.")
        head = tuple(v * width / shape.shape[1] for v in small)
    print("Head: " + ", ".join(f"{v:.0f}" for v in head) + " (x0, y0, x1, y1 in pixels).")
    spots, big = places(head, width, height, len(items), a.size, a.caption_top, a.behind)
    if spots is None:
        sys.exit(big[0].upper() + big[1:] + ".")
    if a.laptop:
        try:
            lx, ly = laptop = tuple(float(v) for v in a.laptop.split(","))
        except ValueError:
            sys.exit('--laptop is "x,y" in pixels.')
    else:
        laptop = ((head[0] + head[2]) / 2, min(0.8 * height, head[3] + 0.6 * (head[3] - head[1])))

    under = head[3] + 0.02 * height + 0.42 * big[1]         # a crossing screen's top stays under the chin
    chest = None if a.behind else (under, under + 0.25 * big[1])
    aside = 0.0 if a.behind else (head[2] - head[0]) / 2 + 0.3 * big[0]
    moves = plan(starts, end, 0 if a.no_swap else a.swap)
    screens = [Screen(name, big, fps, end + LEAVE - s + 0.1, a.opacity) for (name, _, _), s in zip(items, starts)]
    if not a.no_swap and len(items) > 1 and not any(len(m) > 1 for m in moves):
        print("WARN there is no time for them to change places: leave more seconds before --until.")
    box = (0, 0, width // 2 * 2, height // 2 * 2)
    step = 1 / float(fps)

    def frame_layers(n):
        from PIL import Image
        t = (first + n) * step
        layers = [Image.new("RGBA", box[2:], (0, 0, 0, 0)) for _ in range(2)]
        for k, screen in enumerate(screens):
            now = where(moves[k], k, spots, laptop, t, end, a.stay, chest, aside)
            if not now or now[4] <= 0:
                continue
            before = where(moves[k], k, spots, laptop, t - step, end, a.stay, chest, aside) or now
            img = screen.picture(round((t - starts[k]) / step))
            fast = math.hypot(now[0] - before[0], now[1] - before[1]) > 0.008 * width
            put(layers[now[5]], *(blurred(img, now, before, box) if fast else tilted(img, *now[:5], box)))
        return layers

    write_layers(frame_layers, box, fps, count, ("screens-back.mov", "screens-front.mov"))
    Path("screens.txt").write_text(build_filter(width, height, fps, first, count, box, a.edge), "utf-8")
    swaps = sorted({m[0] for ms in moves for m in ms[1:]})
    print(f"Wrote screens-back.mov, screens-front.mov and screens.txt: {len(items)} screen(s) from {min(starts):.2f} to "
          f"{end + LEAVE:.2f} s, {len(swaps)} change(s) of place.")
    print("Soft whoosh, if wanted (references/sound.md): " + ", ".join(f"{s:.2f}" for s in ordered + ([] if a.stay else [end])) + " s.")
    if check_sheet(a.video, a.mask, frame_layers, box, width, height, fps, first, count, a.edge, "screens-check.png"):
        print("Wrote screens-check.png: look at it with the user before the render. No screen may cover the eyes or the mouth.")
    print("Render with (FFmpeg 6 or older: -filter_complex_script instead of -/filter_complex):")
    print(f'  ffmpeg -i "{a.video}" -i "{a.mask}" -i screens-back.mov -i screens-front.mov -/filter_complex screens.txt '
          f'-map "[v]" -map 0:a? {a.encoder} -c:a copy "{a.out}"')


if __name__ == "__main__":
    main()
