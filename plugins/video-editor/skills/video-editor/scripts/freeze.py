"""Freeze and pop-out: the video stops on a gesture, the room goes dark and grey, the speaker becomes a cut-out with a white
outline and a name (or a product and its price) slams in; then everything moves again. Like the introduction of a film.

  <face python> -I freeze.py retouched.mp4 --at 6.2 --title "SOFÍA" [--line "Makeup & IA"] --font <brand font .ttf/.otf>
  <face python> -I freeze.py retouched.mp4 --say "soy Sofía" --title "SÉRUM" --line "24,90 €" --font <font> [...]
  options: --mask bgmask.mkv or --cutout person.png, --hold 2.2, --accent-color "#FF4F8B", --side auto|left|right|below|above,
           --caption-top <px>, --voice voice.wav, --transcript cut-voice.json, --sound sfx|none, --edge 2.0,
           --encoder "<in-between encoder from my-setup.md>", --out freeze.mp4

The frozen part is added to the video: everything after it comes --hold seconds later. --voice and --transcript are moved
with it (voice-fz.wav, cut-voice-fz.json) and freeze.json says from when and how much ("at", "shift"). --say freezes just
after that phrase (looked up in captions.json, times of this same video); with --at, choose a moment between two words.

The cut-out comes from the background-blur mask of this video, or from --cutout: the frozen frame cut out by cutout.py,
same size, which is finer round the hair. "still" writes that frame:  freeze.py still retouched.mp4 --at 6.2

It writes freeze-check.png first (four moments): look at it with the user. --check stops there. Needs FFmpeg, numpy and Pillow.
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orbit import measure_head, probe  # noqa: E402
from snapchange import filter_option  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

SFX = Path(__file__).resolve().parent / "sfx"
IN, OUT, LABEL_AT = 0.28, 0.22, 0.16     # seconds: the pop-out, the way back, and when the label starts to come in
GROW = 1.07                              # how much bigger the cut-out gets
TO_RGB = "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"
TO_YUV = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"


def still(path, number, fps, w, h, vf, channels):
    seek = max(0.0, float(number / fps) - 1)
    first = float(number / fps) - seek - 0.5 / float(fps)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{seek:.5f}", "-i", str(path), "-an", "-vf",
                          f"select='gte(t,{first:.5f})',{vf}", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True).stdout
    size = w * h * channels
    if len(raw) < size:
        sys.exit(f"Can't read frame {number} of {path}.")
    return np.frombuffer(raw[:size], np.uint8).reshape((h, w, channels) if channels > 1 else (h, w))


def after_phrase(captions, say):
    from behindtext import find, words_of
    flat = [(s, e, w, c["end"]) for c in json.load(open(captions, encoding="utf-8")) for s, e, text in c["words"] for w in words_of(text)]
    hit = find(flat, say)
    if not hit:
        sys.exit(f'"{say}" is not in {captions}.')
    end = flat[hit[1]][1]
    follows = flat[hit[1] + 1][0] if hit[1] + 1 < len(flat) else end + 1
    at = end + min(0.06, max(0.0, (follows - end) / 2))
    print(f'"{say}" ends at {end:.2f} s; the picture freezes at {at:.2f} s.')
    return at


# ---- drawing --------------------------------------------------------------------------------------------------------

def label(title, line, font, accent, width, height):
    """The name in big white letters with a dark edge, and the second line in a pill: a picture at most width x height."""
    from PIL import Image, ImageDraw, ImageFont
    big, small = ImageFont.truetype(str(font), 200), ImageFont.truetype(str(font), 78)
    b = big.getbbox(title, stroke_width=10)
    s = small.getbbox(line) if line else (0, 0, 0, 0)
    pill = (s[2] - s[0] + 90, s[3] - s[1] + 56) if line else (0, 0)
    w, h = max(b[2] - b[0], pill[0]) + 20, (b[3] - b[1]) + (pill[1] + 26 if line else 0) + 20
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text(((w - b[2] + b[0]) / 2 - b[0], 10 - b[1]), title, font=big, fill="#FFFFFF", stroke_width=10, stroke_fill="#141414")
    if line:
        x, y = (w - pill[0]) / 2, h - pill[1] - 10
        d.rounded_rectangle((x, y, x + pill[0], y + pill[1]), radius=pill[1] / 2, fill=accent)
        r, g, bl = Image.new("RGB", (1, 1), accent).getpixel((0, 0))
        dark = 0.299 * r + 0.587 * g + 0.114 * bl > 170
        d.text((x + 45 - s[0], y + 28 - s[1]), line, font=small, fill="#141414" if dark else "#FFFFFF")
    k = min(width / w, height / h)
    return img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)


def place(alpha, w, h, side, caption_top):
    """(x, y, width, height, from which side) of the label's box: beside the head when there is room, else under the
    chin, else (a face that fills the picture) over the head."""
    small = alpha[:: max(1, w // 180), :: max(1, w // 180)] > 127
    k = w / small.shape[1]
    head = measure_head(small)
    if head is None:
        sys.exit("The mask shows nobody in that frame.")
    x0, y0, x1, y1 = (v * k for v in head)
    floor = caption_top or 0.74 * h
    body = small[int(y0 / k):int(min(floor, y1 + (y1 - y0)) / k)]
    cols = np.flatnonzero(body.mean(axis=0) > 0.15)
    left, right = cols[0] * k, w - (cols[-1] + 1) * k
    margin = 0.05 * w
    # over the head: under Instagram's own buttons in a vertical video, and clear of the head once it has grown
    high = (0.11 if h > 1.5 * w else 0.04) * h
    over = h - (h - y0) * (GROW + 0.035) - 0.015 * h - high
    if side == "auto":
        if max(left, right) >= 0.34 * w:
            side = "left" if left > right else "right"
        else:
            side = "above" if floor - (y1 + 0.03 * h) < 0.12 * h <= over else "below"
    if side == "above":
        if over < 0.08 * h:
            sys.exit("There is no room over the head: use --side below, or a moment with more wall above it.")
        return margin, high + max(0, over - 0.26 * h), w - 2 * margin, min(0.26 * h, over), "left"
    if side == "below":
        top = min(y1 + 0.03 * h, floor - 0.14 * h)
        if top < y0 + 0.8 * (y1 - y0):
            print("WARN there is little room between the chin and the captions: check that the label doesn't touch the mouth.")
        return margin, top, w - 2 * margin, min(0.26 * h, floor - top), "left"
    room = (left if side == "left" else right) - 1.5 * margin
    if room < 0.2 * w:
        sys.exit(f"There is no room on the {side}: use --side below or the other side.")
    x = margin if side == "left" else w - margin - room
    return x, max(0.08 * h, y0), room, min(0.45 * h, floor - max(0.08 * h, y0)), side


def ease_back(p):
    """0 to 1, going a little past 1 before it settles."""
    p = min(1.0, max(0.0, p)) - 1
    return 1 + 2.4 * p ** 3 + 1.4 * p ** 2


def smooth(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


class Scene:
    """Everything that stays the same during the freeze, and one frame of it at a time."""

    def __init__(self, shot, alpha, text, box, accent):
        from PIL import Image, ImageFilter
        self.h, self.w = shot.shape[:2]
        w, h = self.w, self.h
        unit = min(w, h)
        self.shot = Image.fromarray(shot)
        grey = self.shot.convert("L").filter(ImageFilter.GaussianBlur(unit / 90))
        tone = np.asarray(grey, np.float32)[..., None] / 255
        tint = np.float32(Image.new("RGB", (1, 1), accent).getpixel((0, 0)))
        self.room = Image.fromarray(np.uint8(np.clip(tone * (120 + 0.10 * tint) + 0.05 * tint, 0, 255)))
        # the outline: the shape grown by a blur and made firm again; the picture is padded so it can grow past the frame
        r = max(4, unit / 85)
        shape = Image.fromarray(alpha)
        grown = np.asarray(shape.filter(ImageFilter.GaussianBlur(r)), np.float32)
        edge = Image.fromarray(np.uint8(np.clip((grown - 14) * 9, 0, 255)))
        self.sticker = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        self.sticker.paste((255, 255, 255, 255), (0, 0), edge)
        person = self.shot.convert("RGBA")
        person.putalpha(shape)
        self.sticker.alpha_composite(person)
        self.shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.shadow.paste((0, 0, 0, 170), (0, 0), edge.filter(ImageFilter.GaussianBlur(unit / 40)))
        self.plain = person
        ys, xs = np.nonzero(alpha > 127)
        self.foot = (float(xs.mean()), float(h))              # grows from the bottom, so no gap opens under the speaker
        self.text, self.box = text, box

    def grown(self, img, k, dx=0.0, dy=0.0, fine=False):
        from PIL import Image
        fx, fy = self.foot
        return img.transform(img.size, Image.AFFINE, (1 / k, 0, fx - (fx + dx) / k, 0, 1 / k, fy - (fy + dy) / k), Image.BICUBIC if fine else Image.BILINEAR)

    def frame(self, t, hold):
        from PIL import Image
        back = smooth((t - (hold - OUT)) / OUT)
        out = 1 - back
        dark = smooth(t / IN) * out
        # a slow push in on the room and a slower one on the cut-out: the two layers drift apart
        k_room = 1 + (0.05 * t / hold) * out
        room = self.shot if dark <= 0 else Image.blend(self.shot, self.room, dark)
        img = self.grown(room, k_room).convert("RGBA")
        lift = ease_back(t / IN) * out
        k = 1 + (GROW - 1) * lift + 0.025 * (t / hold) * out
        show = (1 - smooth((back - 0.8) * 5)) if t > 0 else 0        # whole from the first moment, under the flash
        if show > 0:
            for layer, d in ((self.shadow, self.w * 0.018), (self.sticker, 0)):
                piece = self.grown(layer, k, d, d * 0.6, fine=d == 0)
                seen = min(show, (1 - back) ** 2) if d else show      # the shadow is gone first, or it darkens the face
                if seen < 1:
                    piece.putalpha(piece.getchannel("A").point(lambda v: int(v * seen)))
                img.alpha_composite(piece)
        enter = ease_back((t - LABEL_AT) / 0.3) if t > LABEL_AT else 0
        if enter > 0 and back < 1:
            x, y, bw, bh, side = self.box
            away = (1 - enter) * self.w * (-1 if side == "left" else 1)
            slide = back * self.w * (-1 if side == "left" else 1)      # out the way it came, never across the face
            piece = self.text.rotate(4, Image.BICUBIC, expand=True)
            px = round(x + (bw - piece.width) / 2 + away + slide + 0.012 * self.w * t / hold * (1 if side == "left" else -1))
            py = round(y + (bh - piece.height) / 2)
            cut = (max(0, -px), max(0, -py))
            if cut[0] < piece.width and px < img.width:
                img.alpha_composite(piece, (max(0, px), max(0, py)), cut)
        flash = max(0.0, 1 - t / 0.10) * 0.75
        img = img.convert("RGB")
        return np.asarray(Image.blend(img, Image.new("RGB", img.size, "#FFFFFF"), flash) if flash else img)


# ---- sound and transcript -------------------------------------------------------------------------------------------

def sound_filter(source, at, hold, sfx):
    """The sound with a gap of `hold` at `at`, and the shutter and the pop in it (inputs `sfx`)."""
    lines = [f"[{source}]aresample=48000,asplit=2[s1][s2]",
             f"[s1]atrim=end={at:.6f},afade=t=out:st={max(0, at - 0.01):.6f}:d=0.01,apad,atrim=end={at + hold:.6f},asetpts=PTS-STARTPTS[s3]",
             f"[s2]atrim=start={at:.6f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01[s4]", "[s3][s4]concat=n=2:v=0:a=1[s5]"]
    if not sfx:
        return lines + ["[s5]anull[a]"]
    # each effect is loudest when its cause is on screen: the shutter (0.12 s in) on the freeze, the pop as the label lands
    for i, (number, peak, when, volume) in enumerate(sfx):
        ms = max(0, round((at + when - peak) * 1000))
        lines.append(f"[{number}:a]aresample=48000,volume={volume},adelay={ms}:all=1[e{i}]")
    mix = "".join(f"[e{i}]" for i in range(len(sfx)))
    return lines + [f"[s5]{mix}amix=inputs={len(sfx) + 1}:normalize=0:duration=first,alimiter=limit=0.95:level=false[a]"]


def moved_after(data, at, shift):
    """A transcript with the times after `at` moved; a word that runs over it keeps its start and its length."""
    if isinstance(data, dict):
        start = data.get("start")
        late = isinstance(start, (int, float)) and start >= at - 0.02
        out = {}
        for k, v in data.items():
            if k == "end" and "words" in data and isinstance(v, (int, float)):
                out[k] = round(v + (shift if v > at + 0.1 else 0), 3)            # a sentence with the freeze inside it
            elif k in ("start", "end") and isinstance(v, (int, float)):
                out[k] = round(v + (shift if late else 0), 3)
            else:
                out[k] = moved_after(v, at, shift)
        return out
    return [moved_after(v, at, shift) for v in data] if isinstance(data, list) else data


def beside(path, suffix=None):
    p = Path(path)
    return p.with_name(p.stem + "-fz" + (suffix or p.suffix))


def run_filter(inputs, lines, maps, out):
    script = Path(out).with_suffix(".filter.txt")
    script.write_text(";\n".join(lines) + "\n", "utf-8")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for i in inputs:
        cmd += ["-i", str(i)]
    if subprocess.run(cmd + [filter_option(), str(script)] + maps + [str(out)]).returncode:
        sys.exit(f"FFmpeg could not write {out}; the filter is in {script}.")
    script.unlink()


def main():
    if sys.argv[1:2] == ["still"]:
        ap = argparse.ArgumentParser(prog="freeze.py still")
        ap.add_argument("video")
        ap.add_argument("--at", type=float, required=True)
        ap.add_argument("--out", default="freeze-still.png")
        a = ap.parse_args(sys.argv[2:])
        from PIL import Image
        w, h, fps, _ = probe(a.video)
        Image.fromarray(still(a.video, round(a.at * fps), fps, w, h, TO_RGB, 3)).save(a.out)
        print(f"Wrote {a.out}. Cut it out with cutout.py and give the result with --cutout.")
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--at", type=float, help="seconds where the picture freezes")
    ap.add_argument("--say", help="or the phrase it freezes after, looked up in captions.json")
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--title", required=True, help="the big words: a name, a product")
    ap.add_argument("--line", default="", help="the second line: what you do, the price")
    ap.add_argument("--font", required=True, help="the brand font file")
    ap.add_argument("--accent-color", default="#FF4F8B")
    ap.add_argument("--mask", default="bgmask.mkv")
    ap.add_argument("--cutout", help="the frozen frame with the person cut out (PNG, same size), instead of the mask")
    ap.add_argument("--hold", type=float, default=2.2)
    ap.add_argument("--side", choices=["auto", "left", "right", "below", "above"], default="auto")
    ap.add_argument("--caption-top", type=float, help="where the caption area starts, in pixels (my-setup.md)")
    ap.add_argument("--edge", type=float, default=2.0, help="how much firmer the mask's edge is made (1: as built)")
    ap.add_argument("--voice", help="the separate voice track, to move with the picture")
    ap.add_argument("--transcript", help="the transcript of the cut voice, to move with the picture")
    ap.add_argument("--sound", choices=["sfx", "none"], default="sfx", help="a camera shutter and a soft pop, or nothing")
    ap.add_argument("--check", action="store_true", help="only write freeze-check.png")
    ap.add_argument("--encoder", default="-c:v libx264 -preset medium -crf 10 -pix_fmt yuv420p")
    ap.add_argument("--out", default="freeze.mp4")
    a = ap.parse_args()
    from PIL import Image

    if (a.at is None) == (a.say is None):
        sys.exit("Give --at <seconds> or --say <phrase>.")
    if not 1.0 <= a.hold <= 6:
        sys.exit("--hold must be between 1 and 6 seconds (2 to 2.5 reads well).")
    if os.path.abspath(a.out) == os.path.abspath(a.video):
        sys.exit("--out can't be the video itself.")
    if not os.path.isfile(a.font):
        sys.exit(f"Font file not found: {a.font}")
    source = a.cutout or a.mask
    if not os.path.isfile(source):
        sys.exit(f"Not found: {source} (build the mask with references/retouch.md, or give a --cutout).")
    w, h, fps, total = probe(a.video)
    at = after_phrase(a.captions, a.say) if a.say else a.at
    number = round(at * fps)
    if at < 0 or float((number + 2) / fps) > total:
        sys.exit(f"{at:.2f} s is not inside the video ({total:.2f} s), or too close to its end.")
    if a.voice and abs(probe_length(a.voice) - total) > 0.25:
        sys.exit(f"{a.voice} lasts {probe_length(a.voice):.2f} s and {a.video} {total:.2f} s: give the voice of this same cut.")

    shot = still(a.video, number, fps, w, h, TO_RGB, 3)
    if a.cutout:
        png = Image.open(a.cutout).convert("RGBA")
        if png.size != (w, h):
            sys.exit(f"{a.cutout} is {png.width}x{png.height} and the video {w}x{h}: cut out the frame from \"still\", without trimming it.")
        alpha = np.asarray(png.getchannel("A"))
    else:
        if abs(probe(a.mask)[3] - total) > 0.2:
            print(f"WARN {a.mask} and {a.video} have different lengths: the mask must be built on the same cut.")
        grey = still(a.mask, number, fps, w, h, f"scale={w}:{h},format=gray", 1).astype(np.float32)
        alpha = np.uint8(np.clip((255 - grey - 128) * a.edge + 128, 0, 255))
    share = (alpha > 127).mean()
    if share < 0.03:
        sys.exit("The mask shows nobody in that frame.")
    if share > 0.7:
        print("WARN the speaker fills most of the frame, so little of the room is seen changing: a wider moment looks better.")

    box = place(alpha, w, h, a.side, a.caption_top)
    text = label(a.title, a.line, a.font, a.accent_color, box[2] * 0.94, box[3] * 0.9)
    scene = Scene(shot, alpha, text, box, a.accent_color)
    count = round(a.hold * fps)
    hold = float(count / fps)
    tiles = [Image.fromarray(scene.frame(hold * p, hold)).resize((360, round(360 * h / w))) for p in (0.02, 0.12, 0.6, 0.95)]
    sheet = Image.new("RGB", (360 * 4, tiles[0].height))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (360 * i, 0))
    sheet.save("freeze-check.png")
    print("Wrote freeze-check.png: look at the hair, the hands and the label with the user.")
    if a.check:
        return

    middle = Path(a.out).with_suffix(".middle.mkv")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
                           "-i", "-", "-vf", TO_YUV, "-c:v", "ffv1", str(middle)], stdin=subprocess.PIPE)
    for n in range(count):
        ff.stdin.write(scene.frame(float(n / fps), hold).tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("FFmpeg could not write the frozen part.")

    cut = number + 1                                              # the frozen frame is shown once, then held
    when = float(cut / fps)
    lines = ["[0:v]split=2[v1][v2]", f"[v1]trim=end_frame={cut},setpts=N/({fps})/TB,setsar=1,format=yuv420p[v3]",
             f"[v2]trim=start_frame={cut},setpts=N/({fps})/TB,setsar=1,format=yuv420p[v4]",
             f"[1:v]setpts=N/({fps})/TB,setsar=1,format=yuv420p[v5]", "[v3][v5][v4]concat=n=3:v=1:a=0[v]"]
    effects = [SFX / "shutter.wav", SFX / "pop-soft.wav"] if a.sound == "sfx" else []
    beats = lambda first: [(first, 0.12, 0.0, 0.5), (first + 1, 0.025, LABEL_AT + 0.14, 0.45)] if effects else []
    maps = ["-map", "[v]"]
    has_sound = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                                a.video], capture_output=True, text=True).stdout.strip()
    if has_sound:
        lines += sound_filter("0:a", when, hold, beats(2))
        maps += ["-map", "[a]"] + (["-c:a", "pcm_s16le"] if a.out.lower().endswith((".mov", ".mkv")) else ["-c:a", "aac", "-b:a", "320k"])
    try:
        run_filter([a.video, middle] + (effects if has_sound else []), lines, maps + shlex.split(a.encoder), a.out)
    finally:
        middle.unlink(missing_ok=True)
    print(f"Wrote {a.out}: frozen from {when:.2f} s for {hold:.2f} s.")
    if a.voice:
        run_filter([a.voice] + effects, sound_filter("0:a", when, hold, beats(1)), ["-map", "[a]", "-c:a", "pcm_s16le"], beside(a.voice, ".wav"))
        print(f"Wrote {beside(a.voice, '.wav')}" + (", with the shutter and the pop in it." if effects else "."))
    if a.transcript:
        data = moved_after(json.load(open(a.transcript, encoding="utf-8")), when, hold)
        json.dump(data, open(beside(a.transcript), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"Wrote {beside(a.transcript)}: make the captions from it (captions.py --on-cut).")
    json.dump({"out": os.path.basename(a.out), "at": round(when, 4), "shift": round(hold, 4)}, open("freeze.json", "w", encoding="utf-8"))
    print(f"Everything after {when:.2f} s is now {hold:.3f} s later: titles, tags, emojis, zooms and sound effects too.")


def probe_length(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True,
                         text=True).stdout.strip()
    if not out:
        sys.exit(f"Can't read {path}.")
    return float(out)


if __name__ == "__main__":
    main()
