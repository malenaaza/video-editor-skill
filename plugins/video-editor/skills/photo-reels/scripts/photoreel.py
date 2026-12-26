"""A photo Reel (the PhotoReel template): six photos and one voice file become a fast vertical video.

  <cutout python> -I photoreel.py prepare --photos faces/ --cut faces/cut/ --names talking,surprised,worried,smiling,pointing,laughing
                                          --freeze pointing --to <remotion project>/public/photoreel
  <speech python> -I photoreel.py build spec.json --assets <remotion project>/public/photoreel --out photoreel-props.json
                                          [--audio audio.m4a] [--voice voice.m4a] [--transcripts transcript]

"prepare" takes the photos and their cut-outs (cutout.py; same file names, in the order of --names) and makes the stickers: heads the
same size and in the same place, so changing expression doesn't jump, with the white outline drawn in. --freeze is the photo used for the
freeze: its wall is carried on upwards to fill a vertical picture.

"build" finds each scene's words in the voice, shortens the pauses, evens out the volume of each phrase (generated voices often start
quiet), and writes the props, the voice and the voice with soft sound effects. The captions show the script's own words.

spec.json:

  {"voice": "voice.mp3", "language": "es", "name": "SOFÍA", "handle": "@sofia", "accent": "#ff4f8b", "font": "fonts/Brand-Black.ttf",
   "scenes": [
     {"kind": "hook", "says": "Espera, este vídeo no lo he grabado.", "title": "¡ESPERA!", "until": "este", "cross": "no",
      "faces": ["surprised", {"face": "talking", "say": "este"}, {"face": "worried", "say": "no"}]},
     {"kind": "photos", "says": "Son solo seis fotos mías, y mi voz.", "voice": "mi voz"},
     {"kind": "freeze", "says": "Puedo congelarme y presentarme.", "after": "congelarme"},
     {"kind": "globe", "says": "Y hasta dar la vuelta al mundo.", "faces": ["smiling", {"face": "laughing", "say": "mundo"}]},
     {"kind": "chat", "says": "Todo esto lo he hecho escribiéndole a Claude.", "message": "Hazme un Reel con mis 6 fotos y mi voz",
      "reply": "¡Listo! ✓", "faces": ["talking", {"face": "smiling", "say": "Claude"}]},
     {"kind": "cta", "says": "Comenta SKILL, y te lo mando.", "lines": ["COMENTA", "SKILL", "y te lo mando"],
      "faces": ["pointing", {"face": "laughing", "say": "te lo"}]}]}

`says` is the script of the scene, in the order it is spoken; any of the kinds, in any order, more than once if you like. A `say`, `until`,
`cross`, `voice` or `after` is a word or phrase of that scene. "hook": `title` in huge letters until the word `until`, then an `icon`
(an emoji, or a product: see "pile"; a drawn camera when left out) crossed out at `cross` (`"cross": false`: not crossed out). "\\n" in
`title` starts a second line. "photos": every photo drops in, and the sound waves appear at `voice`.
"freeze": the picture stops after the word `after`, then `name` and `handle` slam in; three words or more after it are captioned. "globe": the presenter flies a small plane round a
turning globe (`"hold"`: seconds after the words, 2). "chat": the request typed, and the answer
(`"who"`: the name on the window, Claude). "cta": three lines, the middle one big, and a `handle` over them if you give it one.

With a paper doll (paperdoll.py, run after prepare with the same --to) there are more kinds; in their `faces`, "pose" picks the body:

     {"kind": "walk", "says": "...", "title": "optional", "at": "word", "faces": ["smiling", {"face": "talking", "pose": "point", "say": "word"}]},
     {"kind": "carpet", "says": "...", "title": "3K", "at": "word", "faces": ["smiling", {"face": "laughing", "say": "word"}]}

"walk": the doll walks in and then acts; `"follow": {"big": "SÍGUEME", "small": "y no te pierdas nada", "handle": "@sofia"}` ends the video
with that in letters after the last word (with `"hold": 2.5`). "carpet": it walks
in, waves to the flashes, and `title` lands at `at`. The walk's `title` can be left out.

     {"kind": "tears", "says": "...", "cry": "word", "faces": ["talking", {"face": "worried", "say": "word"}]},
     {"kind": "pile", "says": "...", "start": "word", "items": ["SKILL", "¡YO!", "heart", "envelope"], "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "vanity", "says": "...", "points": [{"text": "ME GUSTA", "say": "word", "item": "cream", "mark": "yes"}, {"text": "NO ME GUSTA", "say": "word", "item": "serum", "mark": "no"}],
      "faces": ["talking", {"face": "smiling", "say": "word"}]},
     {"kind": "change", "says": "...", "at": "word", "before": {"outfit": "work", "label": "EN LA REUNIÓN"}, "after": {"label": "EN CASA"},
      "faces": ["talking", {"face": "laughing", "say": "word"}]}

"tears": from `cry` it cries fountains, the water rises and it floats in a rubber ring. "pile": from `start`, messages, hearts and envelopes
fall on it up to the eyes; `items` can also be beauty products: "lipstick", "cream", "perfume", "serum", "polish", "spf", "mascara", "blush", "micellar" (water), "cotton" (pads).
"vanity": it sits at a
dressing table with a lit mirror, and at each of the `points` one of those products jumps up with its text and a `mark` (yes, no or ask).
"change": it spins at `at` into the other clothes. An "outfit" is one added with `paperdoll.py --outfit`; without it, the first clothes. Any
doll scene takes "outfit".

     {"kind": "bed", "says": "...", "alarm": true, "title": "GRWM", "faces": ["surprised", {"face": "smiling", "say": "word"}]},
     {"kind": "bed", "says": "...", "off": "word", "follow": {"big": "¡SÍGUEME!", "handle": "@sofia"}, "hold": 3, "faces": ["smiling"]},
     {"kind": "walk", "says": "...", "place": "street", "shop": "SÚPER", "snow": true, "faces": ["smiling"]}

"bed": a bedroom. With `alarm` it pops up from under the duvet while the clock rings; with `off` it is night, and after that word the lamp goes
out, it slides down and a sleep mask covers its eyes (`"night": true`: night, with the lamp on). `follow` is written after the last word. The walk's `place`: "home" (a desk with a laptop) or
"street" (a shop with the name in `shop`). In any doll scene, {"face": "smiling", "say": "word", "look": "dress"} wears the face of another
outfit from that word, for example with its makeup.

More beauty, and New Year's Eve:

     {"kind": "shower", "outfit": "robe", "says": "...", "out": "word", "title": "PERSONA NUEVA", "faces": ["laughing", "smiling"]},
     {"kind": "facemask", "outfit": "robe", "says": "...", "ring": "word", "shout": "¡DING DONG!", "title": "MODO SPA", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "routine", "says": "...", "night": false, "steps": [{"item": "micellar", "text": "LIMPIAR", "say": "word"}, {"item": "spf", "text": "SPF", "say": "word"}], "faces": ["smiling"]},
     {"kind": "podium", "says": "...", "places": [{"item": "serum", "text": "SÉRUM", "say": "tercero"}, {"item": "cream", "text": "CREMA", "say": "segundo"}, {"item": "spf", "text": "SPF", "say": "primero"}],
      "title": "optional", "faces": ["smiling"]},
     {"kind": "magnifier", "says": "...", "item": "serum", "name": "SÉRUM", "points": [{"text": "VITAMINA C", "mark": "yes", "say": "word"}, {"text": "PERFUME", "mark": "no", "say": "word"}], "faces": ["talking"]},
     {"kind": "wheel", "says": "...", "options": [{"text": "NATURAL"}, {"text": "SUAVE", "look": "work"}, {"text": "GLAM", "look": "dress", "outfit": "dress"}], "stop": "word", "result": "GLAM", "faces": ["smiling"]},
     {"kind": "grapes", "outfit": "dress", "says": "...", "start": "word", "twelve": "word", "title": "¡FELIZ 2027!", "faces": ["smiling", {"face": "surprised", "say": "word"}]},
     {"kind": "newyear", "outfit": "dress", "says": "...", "at": "word", "old": 2026, "year": 2027, "title": "¡FELIZ AÑO!", "faces": ["smiling", {"face": "laughing", "say": "word"}]},
     {"kind": "resolutions", "says": "...", "title": "PROPÓSITOS", "points": [{"text": "SPF DIARIO", "say": "word"}, {"text": "GIMNASIO", "mark": "no", "say": "word"}], "follow": {"big": "¡SÍGUEME!", "handle": "@sofia"}, "hold": 3, "faces": ["talking"]}

"shower": it sings behind the curtain with foam in its hair, and at `out` the curtain opens on `outfit` (`before`: what it wears behind it).
"facemask": without `ring` it stays calm to the end. "routine": two to five steps, one on the other; `night` changes the sun for the moon.
"podium": third, second and first, in the order they are said. "magnifier": up to five points, with `mark` yes, no or ask. "wheel": two to six
options; `look` and `outfit` are what it wears once the wheel stops on `result`. "grapes": a grape for each of twelve strokes between `start` and
`twelve`: leave 3 s or more. "newyear": the year turns over at `at`. "resolutions": up to five, `mark` as in "magnifier"; `follow` (optional) ends
the video.

"hold" on any scene adds time after its words. Needs FFmpeg and numpy (prepare: numpy, scipy and Pillow, the cutout environment).
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
import unicodedata
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EDITOR = HERE.parents[1] / "video-editor" / "scripts"      # the skill next to this one, in the same plugin: shared tools
if not EDITOR.is_dir():
    sys.exit("The video-editor skill isn't next to photo-reels: install both with the plugin (video-editor@malenaaza).")
sys.path[:0] = [str(HERE), str(EDITOR)]

sys.stdout.reconfigure(encoding="utf-8")

W, H = 1080, 1920
CANVAS, HEAD, HAIR = (1160, 1240), 620, 60       # the sticker's canvas, the width of the head on it, and where the hair starts
RATE = 48000
HOLD = {"hook": 0.3, "photos": 0.4, "freeze": 1.0, "globe": 2.1, "chat": 0.4, "cta": 1.3, "walk": 0.5, "carpet": 1.4, "tears": 1.7, "pile": 1.0, "vanity": 0.9,
        "change": 0.9, "bed": 0.6, "shower": 1.0, "facemask": 1.2, "routine": 1.1, "podium": 1.5, "magnifier": 1.1, "wheel": 1.6,
        "grapes": 2.2, "newyear": 2.2, "resolutions": 1.1}
KINDS = tuple(HOLD)
PLACES = ("home", "street")                                                            # for the walk, drawn there too
PRODUCTS = ("lipstick", "cream", "perfume", "serum", "polish", "spf", "mascara", "blush", "micellar", "cotton")                       # drawn in PhotoReel.tsx
DOLL = {"walk": "stand", "carpet": "wave", "tears": "stand", "pile": "stand", "vanity": "stand",
        "change": "stand", "bed": "stand", "shower": "stand", "facemask": "stand", "routine": "stand", "podium": "stand", "magnifier": "stand", "wheel": "stand",
        "grapes": "stand", "newyear": "stand", "resolutions": "stand"}      # the scenes of the paper doll, and their usual pose


# ---- the photos -----------------------------------------------------------------------------------------------------

def sticker(img, line, shadow, drop):
    """The cut-out with a white outline and a soft shadow drawn in (drawing them on every frame makes the render slow)."""
    from PIL import Image
    from scipy import ndimage as nd
    a = np.asarray(img, np.float32)
    alpha = a[..., 3] / 255
    far = nd.distance_transform_edt(alpha < 0.5)
    edge = np.maximum(np.clip(line + 0.5 - far, 0, 1), alpha)
    dark = nd.shift(nd.gaussian_filter(edge, shadow), drop, order=1) * 0.32
    whole = edge + dark * (1 - edge)
    rgb = (a[..., :3] * alpha[..., None] + 255 * (1 - alpha[..., None])) * edge[..., None]
    rgb += np.float32([30, 15, 50]) * (dark * (1 - edge))[..., None]
    out = np.dstack([rgb / np.maximum(whole, 1e-4)[..., None], whole * 255])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def head_of(cut, name):
    from orbit import measure_head
    head = measure_head(np.asarray(cut.getchannel("A")) > 127)
    if head is None:
        sys.exit(f"{name}: the cut-out is empty.")
    return head


def on_canvas(cut, name):
    """The cut-out placed so that every head has the same size and place."""
    from PIL import Image
    x0, y0, x1, _ = head_of(cut, name)
    scale = HEAD / (x1 - x0)
    needed = (CANVAS[1] - HAIR) / (cut.height - y0)                 # the body has to reach the bottom of the picture
    if needed > scale:
        if needed > 1.35 * scale:
            print(f"WARN {name}: it shows little below the chin, so the head is drawn larger than the others; a photo that "
                  "shows the shoulders works better.")
        scale = needed
    big = cut.resize((round(cut.width * scale), round(cut.height * scale)), Image.LANCZOS)
    page = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    page.paste(big, (round(CANVAS[0] / 2 - (x0 + x1) / 2 * scale), round(HAIR - y0 * scale)))
    return page


def freeze_scene(photo, cut, name):
    """(full picture, cut-out, where the hair starts): the photo as a vertical frame, with its wall carried on upwards."""
    from PIL import Image
    from scipy import ndimage as nd
    k = W / photo.width
    size = (W, round(photo.height * k))
    photo, cut = photo.resize(size, Image.LANCZOS), cut.resize(size, Image.LANCZOS)
    hair = head_of(cut, name)[1]
    top = max(H - size[1], round(660 - hair))                       # room over the head for the name
    page, person = Image.new("RGB", (W, H)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if top > 0:
        a = np.asarray(photo, np.float32)
        band = a[6:30]
        if band.std(axis=0).mean() > 14 or np.abs(np.diff(nd.gaussian_filter1d(band.mean(axis=0), 8, axis=0), axis=0)).max() > 4:
            print(f"WARN {name}: the wall behind isn't plain at the top, so its continuation may show: look at the freeze.")
        row = nd.gaussian_filter1d(band.mean(axis=0), 120, axis=0, mode="nearest")
        wall = np.repeat(row[None], H, 0) + np.random.default_rng(1).normal(0, 1.2, (H, W, 1))
        blend = np.clip((np.arange(H) - top - 6) / 60, 0, 1)[:, None, None]
        under = np.zeros((H, W, 3), np.float32)
        rows = min(H - top, size[1])
        under[top:top + rows] = a[:rows]
        page = Image.fromarray((wall * (1 - blend) + under * blend).clip(0, 255).astype(np.uint8))
    else:
        page.paste(photo, (0, top))
    person.paste(cut, (0, top))
    return page, person, hair + top


def prepare(a):
    from PIL import Image, ImageFilter
    kinds = (".png", ".jpg", ".jpeg", ".webp")
    order = lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.stem)]
    photos = sorted((p for p in Path(a.photos).iterdir() if p.suffix.lower() in kinds), key=order)
    names = [n.strip() for n in a.names.split(",") if n.strip()]
    if len(names) != len(photos) or len(set(names)) != len(names):
        sys.exit(f"{len(photos)} photos in {a.photos} and {len(names)} names: give one different name per photo, in order: "
                 + ", ".join(p.name for p in photos))
    if not all(re.fullmatch(r"[\w-]+", n) for n in names):
        sys.exit("A name can have only letters, numbers, - and _.")
    if not 3 <= len(names) <= 9:
        sys.exit("Use 3 to 9 photos; six look best.")
    freeze = a.freeze or ("pointing" if "pointing" in names else names[0])
    if freeze not in names:
        sys.exit(f'--freeze "{freeze}" is not one of the names.')
    out = Path(a.to)
    out.mkdir(parents=True, exist_ok=True)
    for photo, name in zip(photos, names):
        source = Path(a.cut) / (photo.stem + ".png")
        if not source.exists():
            sys.exit(f"No cut-out for {photo.name}: {source} (make it with cutout.py).")
        full, cut = Image.open(photo).convert("RGB"), Image.open(source).convert("RGBA")
        if full.size != cut.size:
            sys.exit(f"{source} is not the same size as {photo.name}: cut it out again without trimming it.")
        # the outermost pixels often keep a line of the sheet's gutter
        trim = (3, 3, full.width - 3, full.height - 3)
        full, cut = full.crop(trim), cut.crop(trim)
        sticker(on_canvas(cut, name), 9, 11, (14, 0)).save(out / f"{name}.png")
        small = full.copy()
        small.thumbnail((640, 900), Image.LANCZOS)
        small.save(out / f"{name}-photo.jpg", quality=93)
        if name == freeze:
            page, person, hair = freeze_scene(full, cut, name)
            page.save(out / "freeze.jpg", quality=94)
            page.convert("L").filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.55).convert("RGB").save(out / "freeze-dark.jpg", quality=92)
            sticker(person, 8, 16, (14, 22)).save(out / "freeze-cut.png")
    (out / "photos.json").write_text(json.dumps({"names": names, "freeze": freeze, "hair": round(hair)}), "utf-8")
    sheet = Image.new("RGB", (290 * len(names), 310), "#f6aac4")
    for i, n in enumerate(names):
        s = Image.open(out / f"{n}.png").resize((290, 310), Image.LANCZOS)
        sheet.paste(s, (290 * i, 0), s)
    sheet.save("photoreel-check.png")
    print(f"Wrote {len(names)} stickers to {out} and photoreel-check.png: look at the hair and the edges with the user.")


# ---- the words ------------------------------------------------------------------------------------------------------

def bare(text):
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", text)


def align(script, heard):
    """A (start, end) for every word of the script, from the words heard [(word, start, end)]; and what didn't match."""
    a, b = [bare(w) for w in script], [bare(w) for w, _, _ in heard]
    times, odd = [None] * len(a), []
    match = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if match.ratio() < 0.5:
        sys.exit("The voice doesn't say the script in the spec. Heard: " + " ".join(w for w, _, _ in heard))
    for op, i0, i1, j0, j1 in match.get_opcodes():
        if op == "equal":
            for i, j in zip(range(i0, i1), range(j0, j1)):
                times[i] = (heard[j][1], heard[j][2])
        elif op == "replace":                                       # heard differently ("6" for "seis"): share the time out
            s, e = heard[j0][1], heard[j1 - 1][2]
            size = [max(1, len(w)) for w in a[i0:i1]]
            at = np.concatenate([[0], np.cumsum(size)]) / sum(size) * (e - s) + s
            for n, i in enumerate(range(i0, i1)):
                times[i] = (float(at[n]), float(at[n + 1]))
            odd.append(f'"{" ".join(script[i0:i1])}" was heard as "{" ".join(w for w, _, _ in heard[j0:j1])}"')
        elif op == "delete":
            odd.append(f'"{" ".join(script[i0:i1])}" isn\'t heard')
        else:
            odd.append(f'"{" ".join(w for w, _, _ in heard[j0:j1])}" is said but isn\'t in the script')
    for i, t in enumerate(times):
        if t is None:
            near = times[i - 1][1] if i else heard[0][1]
            times[i] = (near, near)
    return times, odd


def moment(words, phrase, where, end=False):
    """When a phrase of the scene is said. `words` are [word, start, end]."""
    want = [bare(w) for w in phrase.split() if bare(w)]
    have = [bare(w[0]) for w in words]
    for i in range(len(have) - len(want) + 1):
        if want and have[i:i + len(want)] == want:
            return words[i + len(want) - 1][2] if end else words[i][1]
    sys.exit(f'{where}: "{phrase}" is not in its words: {" ".join(w[0] for w in words)}')


# ---- the voice ------------------------------------------------------------------------------------------------------

def read_voice(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", "highpass=f=80", "-ar", str(RATE), "-ac", "1", "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit(f"Can't read the voice {path}.")
    return np.frombuffer(r.stdout, np.float32).copy()


def pauses(voice):
    """(first sound, last sound, the silences of 0.14 s or more between them), in seconds, from the volume every 10 ms."""
    step = RATE // 100
    m = len(voice) // step
    rms = np.sqrt((voice[:m * step].reshape(m, step) ** 2).mean(axis=1)) if m else np.zeros(1)
    loud = rms > 0.02 * rms.max()
    edges = np.flatnonzero(np.diff(np.concatenate([[0], loud.astype(int), [0]])))
    runs = [[a, b] for a, b in zip(edges[::2], edges[1::2])]
    joined = []
    for a, b in runs:
        if joined and a - joined[-1][1] < 14:                       # a shorter gap is a consonant, not a pause
            joined[-1][1] = b
        else:
            joined.append([a, b])
    # a breath or a click on its own is not speech
    spoken = [(a / 100, b / 100) for a, b in joined if b - a >= 6 and rms[a:b].max() > 0.05 * rms.max()]
    if not spoken:
        return 0.0, len(voice) / RATE, []
    return spoken[0][0], spoken[-1][1], [(a[1], b[0]) for a, b in zip(spoken, spoken[1:])]


def snap(script, times, voice):
    """Moves the words' times to where the voice really starts and stops. A transcriber can put a word half a second late, or
    stretch it over the pause after it, and cutting there would take the start of the word away."""
    first, last, gaps = pauses(voice)
    n = len(times)
    # which pause is after which word: in order, each near its place, and better after a comma or a full stop
    cost = np.full((len(gaps) + 1, n), np.inf)                      # cost[g][w]: g pauses used up, the last one after a word < w
    cost[0] = 0
    back = {}
    for g, (a, b) in enumerate(gaps, 1):
        skip = 0.35 + (b - a)
        for w in range(n):
            best = (cost[g - 1][w] + skip, None)
            if w and best[0] > cost[g][w - 1]:
                best = (cost[g][w - 1], "left")
            if w:
                end, start = times[w - 1][1], times[w][0]
                far = max(0.0, a - max(end, start), min(end, start) - b) + 0.3 * abs((a + b) / 2 - (end + start) / 2)
                here = cost[g - 1][w - 1] + far + (0 if re.search(r"[.,;:!?…]$", script[w - 1]) else 0.15)
                if here < best[0]:
                    best = (here, "pause")
            cost[g][w], back[g, w] = best
    found, g, w = {}, len(gaps), n - 1
    while g and w >= 0:
        how = back[g, w]
        if how == "left":
            w -= 1
        elif how == "pause":
            found[w - 1] = gaps[g - 1]
            g, w = g - 1, w - 1
        else:
            g -= 1
    out, i, begin = [], 0, first
    for stop in sorted(found) + [n - 1]:
        finish = found[stop][0] if stop in found else last
        part = [(min(max(s, begin), finish), min(max(e, begin), finish)) for s, e in times[i:stop + 1]]
        part[0], part[-1] = (begin, part[0][1]), (part[-1][0], finish)
        if len(part) == 1:
            part = [(begin, finish)]
        if any(e - s < 0.05 for s, e in part):                      # squeezed: share the time out by length
            size = [max(1, len(bare(x))) for x in script[i:stop + 1]]
            at = np.concatenate([[0], np.cumsum(size)]) / sum(size) * (finish - begin) + begin
            part = [(float(a), float(b)) for a, b in zip(at, at[1:])]
        out += part
        i, begin = stop + 1, found[stop][1] if stop in found else last
    return out


def even(piece):
    """The phrase at the common volume, with its ends faded."""
    m = len(piece) // 480
    if m:
        rms = np.sqrt((piece[:m * 480].reshape(m, 480) ** 2).mean(axis=1))
        loud = rms[rms > 0.12 * rms.max()]
        if len(loud):
            piece = piece * min(10 ** (16 / 20), 10 ** (-17.5 / 20) / float(np.sqrt((loud ** 2).mean())))
    fade = min(len(piece) // 3, RATE // 50)
    if fade:
        piece = piece.copy()
        piece[:fade] *= np.linspace(0, 1, fade)
        piece[-fade:] *= np.linspace(1, 0, fade)
    return piece


def arrange(voice, scenes, times):
    """Places every phrase: (new voice, per scene its words with new times and its start and end)."""
    flat = [t for scene in times for t in scene]
    length = len(voice) / RATE
    parts, t, done, n = [], 0.12, [], 0
    for scene, words, spoken in zip(scenes, (s["words"] for s in scenes), times):
        start = t - 0.12
        placed, i = [], 0
        stop = None
        if scene["kind"] == "freeze":
            rows = [[w, s, e] for w, (s, e) in zip(words, spoken)]
            at = moment(rows, scene.get("after") or " ".join(words[:len(words) // 2]), "freeze", end=True)
            stop = max(k for k, (_, e) in enumerate(spoken) if e <= at + 1e-6)
        while i < len(words):
            j = i
            while j + 1 < len(words) and spoken[j + 1][0] - spoken[j][1] <= 0.3 and j != stop:
                j += 1
            before = flat[n + i - 1][1] if n + i else 0.0
            after = flat[n + j + 1][0] if n + j + 1 < len(flat) else length
            s = max(0.0, spoken[i][0] - min(0.1, max(0.0, (spoken[i][0] - before) / 2)))
            e = min(length, spoken[j][1] + min(0.25, max(0.0, (after - spoken[j][1]) / 2 if j < len(words) - 1 or after < length else 0.25)))
            parts.append((t, voice[int(s * RATE):int(e * RATE)]))
            for k in range(i, j + 1):
                placed.append([words[k], round(spoken[k][0] - s + t, 3), round(spoken[k][1] - s + t, 3)])
            t += e - s
            if j < len(words) - 1:
                gap = spoken[j + 1][0] - spoken[j][1]
                t += 0.55 if j == stop else min(0.12, gap / 3)
            i = j + 1
        n += len(words)
        t += float(scene.get("hold", HOLD[scene["kind"]]))
        done.append({"words": placed, "from": round(start, 3), "to": round(t, 3)})
        t += 0.12
    for a, b in zip(done, done[1:]):
        a["to"] = b["from"]
    out = np.zeros(int(done[-1]["to"] * RATE) + 1, np.float32)
    for at, piece in parts:
        piece = even(piece)
        i = int(at * RATE)
        piece = piece[:len(out) - i]
        out[i:i + len(piece)] += piece
    return out, done


# ---- the scenes -----------------------------------------------------------------------------------------------------

def faces_of(scene, words, names, where, start):
    faces = []
    for f in scene.get("faces") or [names[0]]:
        f = {"face": f} if isinstance(f, str) else f
        if f.get("face") not in names:
            sys.exit(f'{where}: there is no photo called "{f.get("face")}" (there are: {", ".join(names)}).')
        at = start if "say" not in f else moment(words, f["say"], where) + float(f.get("offset", 0))
        faces.append({"face": f["face"], "at": round(at, 3)})
        if scene["kind"] in DOLL:
            faces[-1]["pose"] = f.get("pose") or DOLL[scene["kind"]]
            if f.get("look"):
                faces[-1]["look"] = f["look"]
    return sorted(faces, key=lambda f: f["at"])


def scene_props(scene, placed, assets, spec, where):
    """What the template needs for one scene, and its sound effects [(name, time, volume)]."""
    names, words, a, b, kind = assets["names"], placed["words"], placed["from"], placed["to"], scene["kind"]
    out = {"kind": kind, "from": a, "to": b, "words": words}
    sfx = [("whoosh-soft", a, 0.4)] if a else []
    said = lambda key, default: moment(words, scene[key], where) if scene.get(key) else default
    need = lambda key: scene.get(key) or sys.exit(f'{where}: it needs "{key}".')
    doll = assets.get("doll")
    if kind in DOLL:
        if not doll:
            sys.exit(f"{where}: this scene needs the paper doll: run paperdoll.py first, with the same --to folder.")
        names = doll["faces"]
    if kind not in ("photos", "freeze"):
        out["faces"] = faces_of(scene, words, names, where, a)
    if kind in DOLL:
        def wearing(name):
            if name and name not in doll.get("outfits", {}):
                sys.exit(f'{where}: the doll has no outfit called "{name}": add it with paperdoll.py --outfit {name}.')
            return doll["outfits"][name] if name else doll

        if kind == "change":
            worn = [(scene.get(q) or {}).get("outfit", "") for q in ("before", "after")]
        elif kind == "wheel":
            worn = [scene.get("outfit", "")] + [q.get("outfit", "") for q in need("options") if q.get("outfit")]
        else:
            worn = [scene.get("outfit", "")] + ([scene.get("before", "")] if kind == "shower" else [])
        for name in worn:
            for f in out["faces"]:
                if f["pose"] not in wearing(name)["poses"]:
                    sys.exit(f'{where}: the doll has no pose called "{f["pose"]}" (there are: {", ".join(wearing(name)["poses"])}).')
        for f in out["faces"]:
            if "look" in f and not wearing(f["look"]).get("ownFaces"):
                sys.exit(f'{where}: "look" is an outfit with faces of its own (paperdoll.py --own-faces); "{f["look"]}" has none.')
        out["outfit"] = worn[0]
    def in_order(key, most, least=1):
        """A list whose things each have their word: every word is looked for after the one before, so the same one can be said twice."""
        listed, times = need(key), []
        if not least <= len(listed) <= most:
            sys.exit(f'{where}: "{key}" takes {least} to {most}.')
        for q in listed:
            if not isinstance(q, dict) or not q.get("say"):
                sys.exit(f'{where}: each of "{key}" needs its word, "say".')
            times.append(round(moment([w for w in words if not times or w[1] > times[-1]], q["say"], where), 3))
        return list(zip(listed, times))

    def product(q):
        if q.get("item") not in PRODUCTS:
            sys.exit(f'{where}: "item" is one of {", ".join(PRODUCTS)}.')
        return q["item"]

    def marked(q):
        if q.get("mark", "yes") not in ("yes", "no", "ask"):
            sys.exit(f'{where}: "mark" is yes, no or ask.')
        return q.get("mark", "yes")

    def room_after(at, seconds, what):
        if b - at < seconds:
            print(f'WARN {where}: only {b - at:.1f} s are left after {what}: raise "hold".')

    def ask_to_follow(wait):
        asked = {"big": scene["follow"]} if isinstance(scene["follow"], str) else scene["follow"]
        at = round(words[-1][2] + wait, 3)
        out["follow"] = {"big": asked["big"], "small": asked.get("small", ""), "handle": asked.get("handle", ""), "at": at}
        if b - at < 1.8:
            print(f'WARN {where}: "{asked["big"]}" is there for only {b - at:.1f} s: raise "hold" so it can be read.')
        sfx.extend([("pop", at + 0.04, 0.45), ("sparkle", at + 0.15, 0.3)])

    if kind == "hook":
        out["title"] = need("title")
        out["until"] = round(said("until", min(b, words[0][2] + 0.1)), 3)
        out["cross"] = None if scene.get("cross") is False else round(said("cross", out["until"] + 0.5), 3)
        out["icon"] = scene.get("icon", "")
        sfx = [("whoosh", a + 0.12, 0.35), ("pop", out["until"], 0.35)]
        sfx += [("whoosh-soft", out["cross"] + 0.12, 0.45)] if out["cross"] is not None else []
    elif kind == "photos":
        voice_at = said("voice", None)
        room = max(0.6, (voice_at or b) - a - 0.5)
        step = min(0.2, room / len(names))
        out["drops"] = [{"photo": n, "at": round(a + 0.12 + i * step, 3)} for i, n in enumerate(names)]
        out["wave"] = voice_at
        sfx += [("pop-soft", d["at"] + 0.21, 0.38) for d in out["drops"]] + ([("pop-soft", voice_at, 0.4)] if voice_at else [])
    elif kind == "freeze":
        need("after")
        out["freeze"] = round(moment(words, scene["after"], where, end=True) + 0.04, 3)
        later = [w[1] for w in words if w[1] >= out["freeze"]]
        out["label"] = round((later[0] if later else out["freeze"] + 0.5) - 0.03, 3)
        out["name"], out["handle"] = scene.get("name", spec.get("name", "")), scene.get("handle", spec.get("handle", ""))
        if not out["name"]:
            sys.exit(f'{where}: it needs the "name" to show.')
        out["hair"] = assets["hair"]
        sfx += [("shutter", out["freeze"], 0.75), ("whoosh", out["label"] + 0.08, 0.4), ("pop", out["label"] + 0.45, 0.35),
                ("whoosh-soft", b - 0.15, 0.4)]
    elif kind == "globe":
        if b - a < 3:
            print(f"WARN {where}: {b - a:.1f} s is short for a turn round the globe: raise \"hold\".")
        sfx += [("whoosh-soft", words[-1][2] + 0.7, 0.35)]
    elif kind == "chat":
        out["message"], out["reply"] = need("message"), scene.get("reply", "")
        out["who"] = scene.get("who", "Claude")
        if len(out["message"]) > 60:
            print(f"WARN {where}: the message has {len(out['message'])} characters; over 60 it doesn't fit in two lines.")
        out["replyAt"] = round(max(a + 0.35 + 0.03 * len(out["message"]), words[-1][1]), 3)
        sfx += [("pop-soft", a + 0.08, 0.4)] + ([("pop", out["replyAt"] + 0.04, 0.4)] if out["reply"] else [])
    elif kind in ("walk", "carpet"):
        out["stop"] = round(min(a + 1.15, a + 0.6 * (b - a)), 3)            # it has walked in
        out["title"] = need("title") if kind == "carpet" else scene.get("title", "")
        if kind == "walk" and scene.get("place"):
            if scene["place"] not in PLACES:
                sys.exit(f'{where}: "place" is one of {", ".join(PLACES)}.')
            out["place"], out["shop"], out["snow"] = scene["place"], scene.get("shop", ""), bool(scene.get("snow"))
            if len(out["shop"]) > 8:
                print(f'WARN {where}: "{out["shop"]}" is long for the shop\'s sign: 8 characters or fewer read best.')
        out["titleAt"] = round(max(said("at", out["stop"]), a + 0.2), 3)
        sfx += [("pop", out["titleAt"] + 0.04, 0.42)] if out["title"] else []
        if scene.get("follow") and kind == "walk":
            ask_to_follow(0.1)
        if kind == "carpet":
            sfx += [("shutter", out["stop"] + i * 0.62, 0.3) for i in range(int(max(0, b - out["stop"] - 0.2) / 0.62) + 1)]
            sfx += [("sparkle", out["titleAt"] + 0.1, 0.3)]
    elif kind == "tears":
        out["cry"] = round(moment(words, need("cry"), where), 3)
        if b - out["cry"] < 2.2:
            print(f'WARN {where}: only {b - out["cry"]:.1f} s are left for the water to rise: raise "hold".')
        if not all(f["face"] in doll.get("eyes", {}) for f in out["faces"]):
            sys.exit(f"{where}: this doll was made before the tears existed: run paperdoll.py again.")
        out["ring"] = round(out["cry"] + 0.62 * (b - 0.35 - out["cry"]), 3)
        sfx += [("whoosh-soft", out["cry"], 0.4), ("pop", out["ring"], 0.4)]
    elif kind == "pile":
        out["start"] = round(said("start", a + 0.3), 3)
        out["items"] = scene.get("items") or ["heart", "envelope"]
        if b - out["start"] < 1.8:
            print(f'WARN {where}: only {b - out["start"]:.1f} s are left for everything to fall: raise "hold" or use an earlier word.')
        long = [i for i in out["items"] if len(i) > 14]
        if long:
            print(f'WARN {where}: "{long[0]}" is long for a falling message: 14 characters or fewer read best.')
        sfx += [("pop-soft", out["start"] + 0.35 + i * (b - out["start"] - 0.9) / 6, 0.32) for i in range(6)]
    elif kind == "vanity":
        out["points"] = []
        for i, p in enumerate(need("points")):
            p = {"text": p} if isinstance(p, str) else p
            at = moment(words, p["say"], where) if p.get("say") else a + (b - a) * (i + 1) / (len(scene["points"]) + 1)
            item, mark = p.get("item", PRODUCTS[i % len(PRODUCTS)]), p.get("mark", "yes")
            if item not in PRODUCTS or mark not in ("yes", "no", "ask"):
                sys.exit(f'{where}: "item" is one of {", ".join(PRODUCTS)}, and "mark" is yes, no or ask.')
            out["points"].append({"text": p["text"], "at": round(at, 3), "item": item, "mark": mark})
        sfx += [("pop", p["at"] + 0.04, 0.42) for p in out["points"]]
    elif kind == "change":
        out["change"] = round(moment(words, need("at"), where), 3)
        out["before"], out["after"] = ({"outfit": worn[i], "label": (scene.get(q) or {}).get("label", "")} for i, q in enumerate(("before", "after")))
        if worn[0] == worn[1]:
            sys.exit(f'{where}: "before" and "after" need different outfits.')
        sfx += [("whoosh", out["change"] - 0.1, 0.45), ("sparkle", out["change"] + 0.25, 0.4)]
    elif kind == "bed":
        out["title"], out["alarm"] = scene.get("title", ""), bool(scene.get("alarm"))
        out["night"] = bool(scene.get("night") or scene.get("off"))
        out["off"] = round(moment(words, scene["off"], where, end=True) + 0.15, 3) if scene.get("off") else None
        if out["off"] is not None and b - out["off"] < 1.2:
            print(f'WARN {where}: only {b - out["off"]:.1f} s are left after the light goes out: raise "hold".')
        sfx += ([(f"alarm:{min(1.9, max(0.5, b - a - 0.05)):.2f}", a + 0.05, 0.18)] if out["alarm"] else []) + ([("pop-soft", out["off"], 0.5)] if out["off"] is not None else [])
        if scene.get("follow"):
            ask_to_follow(0.65)                                      # after the caption of the last words
    elif kind == "shower":
        out["out"], out["title"], out["before"] = round(moment(words, need("out"), where), 3), scene.get("title", ""), worn[1]
        if out["out"] - a < 0.8:
            print(f'WARN {where}: only {out["out"] - a:.1f} s of shower: use a later word for "out".')
        room_after(out["out"], 1.0, "the curtain opens")
        sfx += [(f"water:{max(0.4, out['out'] - a):.2f}", a, 0.16), ("whoosh", out["out"], 0.45), ("sparkle", out["out"] + 0.25, 0.4)]
    elif kind == "facemask":
        out["ring"], out["shout"], out["title"] = round(moment(words, scene["ring"], where), 3) if scene.get("ring") else None, scene.get("shout", ""), scene.get("title", "")
        if out["shout"] and out["ring"] is None:
            sys.exit(f'{where}: "shout" is shown when the bell rings: say when with "ring".')
        sfx += [("ding:1.00", out["ring"], 0.2), ("ding:1.00", out["ring"] + 0.35, 0.16), ("pop", out["ring"] + 0.1, 0.4)] if out["ring"] is not None else []
    elif kind == "routine":
        out["steps"] = [{"item": product(q), "text": q.get("text", ""), "at": at} for q, at in in_order("steps", 5, 2)]
        out["night"] = bool(scene.get("night"))
        sfx += [("pop", q["at"] + 0.1, 0.42) for q in out["steps"]] + [("sparkle", out["steps"][-1]["at"] + 0.3, 0.38)]
    elif kind == "podium":
        out["places"], out["title"] = [{"item": product(q), "text": q.get("text", ""), "at": at} for q, at in in_order("places", 3, 3)], scene.get("title", "")
        room_after(out["places"][2]["at"], 1.4, "the winner")
        sfx += [("pop", q["at"] + 0.18, 0.42) for q in out["places"]] + [("sparkle", out["places"][2]["at"] + 0.1, 0.45), ("ding:1.00", out["places"][2]["at"] + 0.1, 0.16)]
    elif kind == "magnifier":
        out["item"], out["name"], out["title"] = product(scene), scene.get("name", ""), scene.get("title", "")
        out["points"] = [{"text": q["text"], "mark": marked(q), "at": at} for q, at in in_order("points", 5)]
        sfx += [("pop", q["at"] + 0.06, 0.42) for q in out["points"]] + [("whoosh-soft", max(a, q["at"] - 0.3), 0.26) for q in out["points"]]
    elif kind == "wheel":
        options = need("options")
        if not 2 <= len(options) <= 6:
            sys.exit(f"{where}: two to six options.")
        names_ = [q["text"] for q in options]
        if need("result") not in names_:
            sys.exit(f'{where}: "result" is the text of one option: {", ".join(names_)}.')
        for q in options:
            if q.get("look") and not wearing(q["look"]).get("ownFaces"):
                sys.exit(f'{where}: "look" is an outfit with faces of its own (paperdoll.py --own-faces); "{q["look"]}" has none.')
        out["options"] = [{"text": q["text"], "look": q.get("look", ""), "outfit": q.get("outfit", "")} for q in options]
        out["result"], out["stop"] = names_.index(scene["result"]), round(moment(words, need("stop"), where), 3)
        room_after(out["stop"], 1.4, "the wheel stops")
        sfx += [(f"ticking:{max(0.5, out['stop'] - a - 0.2):.2f}", a + 0.2, 0.22), ("ding:1.00", out["stop"], 0.18), ("sparkle", out["stop"] + 0.1, 0.4), ("pop", out["stop"] + 0.29, 0.4)]
    elif kind == "grapes":
        out["start"], out["twelve"], out["title"] = round(moment(words, need("start"), where), 3), round(moment(words, need("twelve"), where), 3), scene.get("title", "")
        beat = (out["twelve"] - out["start"]) / 11
        if beat <= 0:
            sys.exit(f'{where}: "twelve" comes after "start".')
        if beat < 0.27:
            print(f'WARN {where}: twelve strokes in {beat * 11:.1f} s: leave 3 s or more, or the grapes are a blur.')
        room_after(out["twelve"], 1.6, "the last stroke")
        sfx += [(f"chime:{min(2.5, max(1.0, beat * 3.5)):.2f}", out["start"] + i * beat, 0.24) for i in range(11)]
        sfx += [(f"chime:{min(2.5, b - out['twelve']):.2f}", out["twelve"], 0.32), (f"fireworks:{b - out['twelve'] - 0.12:.2f}", out["twelve"] + 0.12, 0.34), ("sparkle", out["twelve"] + 0.2, 0.36)]
    elif kind == "newyear":
        out["at"], out["title"] = round(moment(words, need("at"), where), 3), scene.get("title", "")
        out["year"] = need("year")
        out["old"] = scene.get("old") or int(out["year"]) - 1
        room_after(out["at"], 1.8, "the year changes")
        sfx += [(f"chime:{min(2.5, b - out['at']):.2f}", out["at"], 0.3), (f"fireworks:{b - out['at'] - 0.05:.2f}", out["at"] + 0.05, 0.34), ("ding:1.00", out["at"] + 0.4, 0.2), ("sparkle", out["at"] + 0.45, 0.42), ("pop", out["at"] + 0.54, 0.36)]
    elif kind == "resolutions":
        out["title"], found = need("title"), in_order("points", 5)
        out["points"] = [{"text": q["text"], "mark": marked(q), "at": at, "until": round(min(at + 0.75, found[i + 1][1] - 0.15 if i + 1 < len(found) else b), 3)} for i, (q, at) in enumerate(found)]
        sfx += [("pop", q["until"] + 0.03, 0.42) for q in out["points"]]
        if scene.get("follow"):
            ask_to_follow(0.65)
    elif kind == "cta":
        lines = need("lines")
        if len(lines) != 3:
            sys.exit(f'{where}: "lines" are three: a small one, the big word, and a small one.')
        size = [len([w for w in l.split() if bare(w)]) for l in lines]
        shown = []
        for i, line in enumerate(lines):                            # each line with its words, or shared out over the scene
            want = [bare(w) for w in line.split() if bare(w)]
            have = [bare(w[0]) for w in words]
            hit = next((k for k in range(len(have)) if want and have[k:k + len(want)] == want), None)
            at = words[hit][1] if hit is not None else words[min(len(words) - 1, sum(size[:i]))][1]
            shown.append({"text": line, "at": round(max(at, shown[-1]["at"] + 0.1 if shown else a), 3)})
        out["lines"], out["handle"] = shown, scene.get("handle", "")
        sfx += [("pop", shown[1]["at"] + 0.04, 0.45), ("sparkle", shown[2]["at"] + 0.05, 0.4)]
    return out, sfx


def build(a):
    from stickerreel import mix, words_of
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    work = Path(a.work).resolve()
    try:
        assets = json.loads((Path(a.assets) / "photos.json").read_text(encoding="utf-8"))
    except OSError:
        sys.exit(f'No photos.json in {a.assets}: run "photoreel.py prepare" first.')
    doll = Path(a.assets) / "doll.json"
    assets["doll"] = json.loads(doll.read_text(encoding="utf-8")) if doll.is_file() else None
    scenes = spec.get("scenes") or sys.exit('The spec has no "scenes".')
    for i, s in enumerate(scenes, 1):
        if s.get("kind") not in KINDS:
            sys.exit(f'Scene {i}: "kind" is one of {", ".join(KINDS)}.')
        s["words"] = [w for w in s.get("says", "").split() if bare(w)]
        if not s["words"]:
            sys.exit(f'Scene {i}: "says" is what the voice says in it.')
    voice_file = work / spec.get("voice", "voice.mp3")
    if not voice_file.is_file():
        sys.exit(f"No voice file: {voice_file}")
    tdir = Path(a.transcripts)
    tdir.mkdir(parents=True, exist_ok=True)
    heard = [w for w in words_of(voice_file, work, tdir, spec.get("language")) if bare(w[0])]
    if not heard:
        sys.exit("No words were heard in the voice file.")
    times, odd = align([w for s in scenes for w in s["words"]], heard)
    for line in odd:
        print(f"WARN {line}: listen to that part.")
    voice = read_voice(voice_file)
    times = snap([w for s in scenes for w in s["words"]], times, voice)
    per_scene, n = [], 0
    for s in scenes:
        per_scene.append(times[n:n + len(s["words"])])
        n += len(s["words"])
    voice, placed = arrange(voice, scenes, per_scene)
    props, sfx = [], []
    for i, (s, p) in enumerate(zip(scenes, placed), 1):
        out, sounds = scene_props(s, p, assets, spec, f"Scene {i} ({s['kind']})")
        props.append(out)
        sfx += sounds
    total = placed[-1]["to"]
    data = {"scenes": props, "total": total, "accent": spec.get("accent", "#ff4f8b"), "gold": spec.get("second", "#ffc83d"),
            "ink": spec.get("ink", "#1f1a3d"), "fontFile": spec.get("font", ""), "folder": a.folder, "doll": assets["doll"]}
    Path(a.out).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    placed_wav = Path(a.voice).with_suffix(".placed.wav")
    with wave.open(str(placed_wav), "wb") as z:
        z.setnchannels(1)
        z.setsampwidth(2)
        z.setframerate(RATE)
        z.writeframes((voice.clip(-1, 1) * 32767).astype("<i2").tobytes())
    mix([(placed_wav, 0.0, total)], [] if a.no_effects else sfx, total, a.voice, "" if a.no_effects else a.audio, work)
    placed_wav.unlink()
    print(f"{len(props)} scenes, {total:.2f} s" + ("." if a.no_effects else f", {len(sfx)} soft sound effects (more than the usual one or "
          "two in 10 seconds: say so)."))
    for p in props:
        print(f"  {p['from']:5.2f}-{p['to']:5.2f}  {p['kind']:7} {' '.join(w[0] for w in p['words'])}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--photos", required=True, help="the folder with the photos")
    p.add_argument("--cut", required=True, help="the folder with their cut-outs")
    p.add_argument("--names", required=True, help="a name for each photo, in order, with commas")
    p.add_argument("--freeze", help="the photo for the freeze (pointing, or the first)")
    p.add_argument("--to", required=True, help="a folder inside the Remotion project's public folder")
    b = sub.add_parser("build")
    b.add_argument("spec")
    b.add_argument("--assets", required=True, help="the folder that prepare wrote")
    b.add_argument("--folder", default="photoreel", help="that folder's path inside public")
    b.add_argument("--out", default="photoreel-props.json")
    b.add_argument("--audio", default="audio.m4a", help="voice and sound effects")
    b.add_argument("--voice", default="voice.m4a", help="the voice alone")
    b.add_argument("--no-effects", action="store_true", help="only the voice")
    b.add_argument("--transcripts", default="transcript")
    b.add_argument("--work", default=".", help="the folder the voice file is relative to")
    a = ap.parse_args()
    prepare(a) if a.cmd == "prepare" else build(a)


if __name__ == "__main__":
    main()
