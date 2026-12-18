"""Cuts a person out of a picture, for the cut-out presenter Reel (StickerReel): transparent background, clean edge.

  python -I cutout.py face1.png face2.png ... --out cut/ [--model isnet-general-use] [--no-matting]

Needs the cutout environment (`~/.video-editor/cutout`: `pip install "rembg[cpu]" pillow`) and, the first time, a
model of about 180 MB that rembg downloads from GitHub: ask the user before installing or downloading, and note the
path in `my-setup.md` (`Cutout Python`). Everything runs on this computer; nothing is uploaded.

The raw cut leaves small blocks in the hair and a faint tint of the old background on the edge, so each result's
transparency is cleaned: pixels that are mostly see-through become fully so, the edge is pulled in a little and
softened. The white sticker outline is drawn by the template, not baked in. Pictures with a plain, even background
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", default="cut")
    ap.add_argument("--model", default="isnet-general-use")
    ap.add_argument("--no-matting", action="store_true", help="skip alpha matting (faster, harder edge)")
    a = ap.parse_args()
    try:
        from PIL import Image
        from rembg import new_session, remove
    except ImportError:
        sys.exit("rembg and pillow are not installed here. Install them in the cutout environment (ask the user first): "
                 'pip install "rembg[cpu]" pillow')
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    session = new_session(a.model)
    for p in a.images:
        im = Image.open(p).convert("RGB")
        kw = {} if a.no_matting else dict(alpha_matting=True, alpha_matting_foreground_threshold=240,
                                          alpha_matting_background_threshold=10, alpha_matting_erode_size=8)
        cut = clean_alpha(remove(im, session=session, **kw))
        target = out / (Path(p).stem + ".png")
        cut.save(target)
        print(f"{p} -> {target} ({cut.size[0]}x{cut.size[1]})")


if __name__ == "__main__":
    main()
