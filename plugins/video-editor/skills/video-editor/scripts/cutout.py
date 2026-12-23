"""Cuts a person out of a picture, for the cut-out presenter Reel (StickerReel): transparent background, clean edge.

  python -I cutout.py face1.png face2.png ... --out cut/ [--model isnet-general-use] [--no-matting]
  python -I cutout.py sheet.jpg --split 2x3 [--split-only] --out cut/

Needs the cutout environment (`~/.video-editor/cutout`: `pip install "rembg[cpu]" pillow`) and, the first time, a
model of about 180 MB that rembg downloads from GitHub: ask the user before installing or downloading, and note the
path in `my-setup.md` (`Cutout Python`). Everything runs on this computer; nothing is uploaded.

The raw cut leaves small blocks in the hair and a faint tint of the old background on the edge, so each result's
transparency is cleaned: pixels that are mostly see-through become fully so, the edge is pulled in a little and
softened. Ragged hair ends are then rounded into one smooth line, loose crumbs and pinholes go, and the edge takes its
colour from the hair or skin beside it, so no wall shows (--raw-edge leaves this out, for a picture without the white
outline in which every thin strand should stay). The white sticker outline is drawn by the template, not baked in. **A sheet of several images** (an image generator often returns six expressions in one picture): `--split COLSxROWS`
cuts it into its cells, in reading order, trims the light gutters between them and names them `<sheet>-1.png`,
`<sheet>-2.png`...; `--split-only` stops there (it needs only pillow), so you can look at the pictures before cutting.
Pictures with a plain, even background
(a grey wall) cut out best: when asking an image generator for expressions, ask for a plain light grey background.
"""
import argparse
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def smooth_edge(img, alpha):
    """The picture with its hard alpha made into one smooth line, as on a sticker, or None without scipy (rembg brings it)."""
    try:
        import numpy as np
        from scipy import ndimage as nd
    except ImportError:
        return None
    from PIL import Image
    rgb = np.asarray(img.convert("RGB"), np.float32)
    shape = np.asarray(alpha) > 127
    if not shape.any():
        return None
    unit = max(shape.shape) / 100                                  # sizes follow the picture's
    shrink = lambda a, size: nd.distance_transform_edt(a) > size * unit / 2 if not a.all() else a
    grow = lambda a, size: ~shrink(~a, size) if a.any() else a
    def pieces(a):
        label, count = nd.label(a, np.ones((3, 3)))
        return label, np.bincount(label.ravel(), minlength=count + 1)

    # room round it, continuing the picture, so nothing is rounded off where the person leaves the frame
    pad = round(4 * unit) + 2
    shape = np.pad(shape, pad, mode="edge")
    rgb = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    shape = shrink(grow(shape, 1.1), 1.1)                                       # nicks between strands
    label, size = pieces(~shape)
    pinhole = size < 2 * unit * unit
    pinhole[0] = False
    shape |= pinhole[label]
    core = grow(shrink(shape, 2), 2) & shape                                    # without wisps
    label, size = pieces(shape & ~core)
    held = size > 12 * unit * unit                                 # a thin thing that is held (a brush, a pen) is no wisp
    held[0] = False
    core |= held[label]
    label, size = pieces(core)
    if len(size) < 2:
        return None
    big = size >= 0.01 * size[1:].max()                                         # crumbs go; a hand on its own stays
    big[0] = False
    core = big[label]
    blur = lambda a, sigma: nd.gaussian_filter(np.float32(a), sigma * unit)
    soft = np.clip((blur(core, 0.36) - 0.5) * 4 + 0.42, 0, 1)                    # a little inside the old edge
    # what is lighter than the person next to it, on the edge, is the old background
    inside = shrink(core, 0.85)
    near = blur(inside, 0.5)
    fill = np.dstack([blur(rgb[..., c] * inside, 0.5) for c in range(3)]) / (near[..., None] + 1e-4)
    wall = ~inside & (near > 0.01) & (rgb.mean(axis=2) - fill.mean(axis=2) > 12)
    rgb[wall] = fill[wall]
    out = np.dstack([rgb, soft * 255]).clip(0, 255).astype(np.uint8)[pad:-pad, pad:-pad]
    return Image.fromarray(out)


def clean_alpha(img, threshold=150, erode=5, blur=1.4, smooth=True):
    """RGBA picture -> the same with a hard, slightly smaller, softened alpha (no stray semi-transparent blocks)."""
    from PIL import ImageFilter
    img = img.convert("RGBA")
    alpha = img.split()[3].point(lambda v: 255 if v > threshold else 0)
    if erode > 1:
        alpha = alpha.filter(ImageFilter.MinFilter(erode if erode % 2 else erode + 1))
    if smooth:
        done = smooth_edge(img, alpha)
        if done:
            return done
    if blur:
        alpha = alpha.filter(ImageFilter.GaussianBlur(blur))
    img.putalpha(alpha)
    return img


def split_sheet(img, cols, rows, gutter=235):
    """A sheet of cols x rows pictures -> the pictures, in reading order, with the light gutters trimmed off each."""
    img = img.convert("RGB")
    w, h = img.size
    cells = []
    for r in range(rows):
        for c in range(cols):
            cell = img.crop((round(c * w / cols), round(r * h / rows), round((c + 1) * w / cols), round((r + 1) * h / rows)))
            gray = cell.convert("L")
            cw, ch = gray.size
            col_bright = [sum(gray.getpixel((x, y)) for y in range(0, ch, 4)) / len(range(0, ch, 4)) for x in range(cw)]
            row_bright = [sum(gray.getpixel((x, y)) for x in range(0, cw, 4)) / len(range(0, cw, 4)) for y in range(ch)]
            left = next((i for i, v in enumerate(col_bright) if v < gutter), 0)
            right = cw - next((i for i, v in enumerate(reversed(col_bright)) if v < gutter), 0)
            top = next((i for i, v in enumerate(row_bright) if v < gutter), 0)
            bottom = ch - next((i for i, v in enumerate(reversed(row_bright)) if v < gutter), 0)
            cells.append(cell.crop((left, top, right, bottom)))
    return cells


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", default="cut")
    ap.add_argument("--model", default="isnet-general-use")
    ap.add_argument("--no-matting", action="store_true", help="skip alpha matting (faster, harder edge)")
    ap.add_argument("--raw-edge", action="store_true", help="don't round the hair ends into a smooth line")
    ap.add_argument("--split", metavar="COLSxROWS", help="each input is a sheet of this many pictures, e.g. 2x3")
    ap.add_argument("--split-only", action="store_true", help="only cut the sheets into pictures, no cutout")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        sys.exit("pillow is not installed here: pip install pillow (in the cutout environment)")
    inputs = []
    if a.split:
        try:
            cols, rows = (int(x) for x in a.split.lower().split("x"))
        except ValueError:
            sys.exit('--split takes columns x rows, for example "2x3"')
        for p in a.images:
            for n, cell in enumerate(split_sheet(Image.open(p), cols, rows), 1):
                target = out / f"{Path(p).stem}-{n}.png"
                cell.save(target)
                inputs.append(target)
                print(f"{p} -> {target} ({cell.size[0]}x{cell.size[1]})")
    else:
        inputs = [Path(p) for p in a.images]
    if a.split_only:
        return
    try:
        from rembg import new_session, remove
    except ImportError:
        sys.exit("rembg and pillow are not installed here. Install them in the cutout environment (ask the user first): "
                 'pip install "rembg[cpu]" pillow')
    session = new_session(a.model)
    done = out / "cut"
    done.mkdir(exist_ok=True) if a.split else None
    for p in inputs:
        im = Image.open(p).convert("RGB")
        kw = {} if a.no_matting else dict(alpha_matting=True, alpha_matting_foreground_threshold=240,
                                          alpha_matting_background_threshold=10, alpha_matting_erode_size=8)
        cut = clean_alpha(remove(im, session=session, **kw), smooth=not a.raw_edge)
        target = (done if a.split else out) / (Path(p).stem + ".png")
        cut.save(target)
        print(f"{p} -> {target} ({cut.size[0]}x{cut.size[1]})")


if __name__ == "__main__":
    main()
