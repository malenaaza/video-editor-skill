"""Cuts a person out of a picture, for the cut-out presenter Reel (StickerReel): transparent background, clean edge.

  python -I cutout.py face1.png face2.png ... --out cut/ [--model isnet-general-use] [--no-matting]
  python -I cutout.py sheet.jpg --split 2x3 [--split-only] --out cut/

Needs the cutout environment (`~/.video-editor/cutout`: `pip install "rembg[cpu]" pillow`) and, the first time, a
model of about 180 MB that rembg downloads from GitHub: ask the user before installing or downloading, and note the
path in `my-setup.md` (`Cutout Python`). Everything runs on this computer; nothing is uploaded.

The raw cut leaves small blocks in the hair and a faint tint of the old background on the edge, so each result's
transparency is cleaned: pixels that are mostly see-through become fully so, the edge is pulled in a little and
softened. The white sticker outline is drawn by the template, not baked in. **A sheet of several images** (an image generator often returns six expressions in one picture): `--split COLSxROWS`
cuts it into its cells, in reading order, trims the light gutters between them and names them `<sheet>-1.png`,
`<sheet>-2.png`...; `--split-only` stops there (it needs only pillow), so you can look at the pictures before cutting.
Pictures with a plain, even background
(a grey wall) cut out best: when asking an image generator for expressions, ask for a plain light grey background.
"""
import argparse
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def clean_alpha(img, threshold=150, erode=5, blur=1.4):
    """RGBA picture -> the same with a hard, slightly smaller, softened alpha (no stray semi-transparent blocks)."""
    from PIL import ImageFilter
    img = img.convert("RGBA")
    alpha = img.split()[3].point(lambda v: 255 if v > threshold else 0)
    if erode > 1:
        alpha = alpha.filter(ImageFilter.MinFilter(erode if erode % 2 else erode + 1))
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
        cut = clean_alpha(remove(im, session=session, **kw))
        target = (done if a.split else out) / (Path(p).stem + ".png")
        cut.save(target)
        print(f"{p} -> {target} ({cut.size[0]}x{cut.size[1]})")


if __name__ == "__main__":
    main()
