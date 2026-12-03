# -*- coding: utf-8 -*-
"""title_card.py - typeset a title (main title + subtitle) onto a text-free still and output a 1920x1080 cover.

Effects: warm gold gradient on the main title, cut by a diagonal "arrow slash" that offsets the glyphs; the accent character in
dark crimson with a red/blue split; a widely spaced subtitle flanked by thin rules; embers around the title. Horizontal and vertical layouts; vertical titles shrink to fit the frame height.

    python -I title_card.py still.png cover.jpg --title 恋人を射ち堕とした日 --subtitle 射杀恋人之日 --accent 堕
    python -I title_card.py still.png cover.jpg --title ... --mode v --at .07 .07 --size 96
    python -I title_card.py snow.png cover.jpg --title ... --palette light   # dark ink text for light-colored backgrounds

The default font is Noto Serif SC (variable weight); on other systems pass any CJK-capable font with --font.
"""
import argparse
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FONT = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
W, H = 1920, 1080

JP = "恋人を射ち堕とした日"           # main title (override with --title)
CN = "射杀恋人之日"                  # subtitle (override with --subtitle)
ACCENT = "堕"                       # accent character: crimson + red/blue split (override with --accent)

GOLD_TOP, GOLD_BOTTOM = (250, 242, 230), (222, 174, 112)
CRIMSON = (206, 46, 58)
CN_COLOR = (206, 224, 245)
EMBER = (255, 132, 60)
SLASH = (214, 236, 255)

# Layout: mode h (horizontal) / v (vertical); at = title block position (normalized; for horizontal layouts with center=True, x is the center); size = main title size (px @1080p)
# Light-colored backgrounds (snowfields, dawn skies): dark ink text, no darkening behind it
PALETTES = {
    "dark":  dict(top=GOLD_TOP, bottom=GOLD_BOTTOM, cn=CN_COLOR, shadow=(0, 0, 0), shadowA=.75, glowA=.32, darken=.55),
    "light": dict(top=(38, 44, 66), bottom=(74, 52, 66), cn=(52, 62, 88), shadow=(255, 250, 244), shadowA=.85, glowA=.22, darken=0),
}
DEFAULT = dict(mode="h", at=(.50, .12), size=88, center=True)


def font(size, weight):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def glyph_boxes(text, f, mode, size, track):
    """Return [(char, x, y)] relative to the block's top-left corner, plus the block width and height."""
    out = []
    if mode == "h":
        x = 0
        for ch in text:
            out.append((ch, x, 0))
            x += f.getlength(ch) + track
        return out, x - track, size * 1.2
    y = 0
    for ch in text:
        w = f.getlength(ch)
        out.append((ch, (size - w) / 2, y))
        y += size + track
    return out, size, y - track


def text_masks(glyphs, f, origin):
    """Draw regular and accent characters into separate L masks."""
    main = Image.new("L", (W, H))
    accent = Image.new("L", (W, H))
    dm, da = ImageDraw.Draw(main), ImageDraw.Draw(accent)
    ox, oy = origin
    for ch, x, y in glyphs:
        (da if ch == ACCENT else dm).text((ox + x, oy + y), ch, font=f, fill=255)
    return main, accent


def gradient(box, top, bottom):
    x0, y0, x1, y1 = box
    g = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(g)
    for y in range(max(0, y0), min(H, y1 + 1)):
        u = (y - y0) / max(1, y1 - y0)
        d.line((0, y, W, y), fill=tuple(round(a + (b - a) * u) for a, b in zip(top, bottom)))
    for y in range(min(H, y1 + 1), H):
        d.line((0, y, W, y), fill=bottom)
    return g


def slash_split(mask, p0, p1, shift):
    """Split the mask along the slash p0->p1 and shift one side by `shift` pixels along the slash."""
    (x0, y0), (x1, y1) = p0, p1
    side = Image.new("L", (W, H))
    # Use a polygon to cover the upper side of the slash
    nx, ny = (y1 - y0), -(x1 - x0)
    n = math.hypot(nx, ny) or 1
    nx, ny = nx / n * 4000, ny / n * 4000
    ImageDraw.Draw(side).polygon([(x0, y0), (x1, y1), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], fill=255)
    a = ImageChops.multiply(mask, side)
    b = ImageChops.subtract(mask, a)
    tx, ty = (x1 - x0), (y1 - y0)
    t = math.hypot(tx, ty) or 1
    dx, dy = tx / t * shift, ty / t * shift
    a = a.transform((W, H), Image.Transform.AFFINE, (1, 0, -dx, 0, 1, -dy), Image.Resampling.BILINEAR)
    return ImageChops.lighter(a, b)


def paint(base, mask, color, alpha=1.0):
    layer = Image.new("RGB", (W, H), color) if isinstance(color, tuple) else color
    m = mask if alpha >= 1 else mask.point(lambda v: round(v * alpha))
    return Image.composite(layer, base, m)


def darken_behind(im, box, strength=.55, blur=140):
    x0, y0, x1, y1 = box
    m = Image.new("L", (W, H))
    pad = 60
    ImageDraw.Draw(m).rounded_rectangle((x0 - pad, y0 - pad, x1 + pad, y1 + pad), radius=80, fill=round(255 * strength))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    return Image.composite(Image.new("RGB", (W, H), (6, 8, 14)), im, m)


def embers(im, box, seed, count=26):
    rnd = random.Random(seed)
    layer = Image.new("L", (W, H))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    for _ in range(count):
        x = rnd.uniform(x0 - 120, x1 + 120)
        y = rnd.uniform(y0 - 80, y1 + 80)
        r = rnd.uniform(1.2, 3.4)
        d.ellipse((x - r, y - r, x + r, y + r), fill=round(rnd.uniform(120, 255)))
    glow = layer.filter(ImageFilter.GaussianBlur(4))
    im = paint(im, glow, EMBER, .8)
    return paint(im, layer, (255, 214, 170), .9)


def compose(src, dst, lay):
    lay = dict(DEFAULT, **lay)
    im = Image.open(src).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    size, mode = lay["size"], lay["mode"]
    if mode == "v":
        # Vertical: shrink to fit the frame height, leaving 7% at the bottom
        size = min(size, int(H * (.93 - lay["at"][1]) / (len(JP) * 1.02)))
    jp_font = font(size, 900)
    track = round(size * (.10 if mode == "h" else .02))
    glyphs, bw, bh = glyph_boxes(JP, jp_font, mode, size, track)

    cn_size = round(size * .40)
    cn_font = font(cn_size, 500)
    cn_track = round(cn_size * (.85 if mode == "h" else .55))
    cglyphs, cw, ch = glyph_boxes(CN, cn_font, mode, cn_size, cn_track)

    ax, ay = lay["at"][0] * W, lay["at"][1] * H
    if mode == "h":
        if lay.get("center"):
            ax -= bw / 2
        jp_origin = (ax, ay)
        cn_origin = (ax + (bw - cw) / 2, ay + bh + size * .30)
        block = (round(ax), round(ay), round(ax + bw), round(cn_origin[1] + cn_size * 1.3))
    else:
        jp_origin = (ax, ay)
        cn_origin = (ax + size + size * .55, ay + size * 1.2)
        block = (round(ax), round(ay), round(cn_origin[0] + cn_size), round(ay + bh))

    pal = PALETTES[lay.get("palette", "dark")]
    if pal["darken"]:
        im = darken_behind(im, block, pal["darken"])

    main, accent = text_masks(glyphs, jp_font, jp_origin)
    # The slash: a diagonal across the title block, steeper for vertical layouts
    x0, y0, x1, y1 = jp_origin[0], jp_origin[1], jp_origin[0] + bw, jp_origin[1] + bh
    if mode == "h":
        p0, p1 = (x0 - size * 1.0, y0 + bh * .86), (x1 + size * 1.0, y0 + bh * .22)
    else:
        p0, p1 = (x0 - size * .9, y0 + bh * .40), (x1 + size * 1.1, y0 + bh * .56)
    shift = size * .11
    main = slash_split(main, p0, p1, shift)
    accent = slash_split(accent, p0, p1, shift)
    both = ImageChops.lighter(main, accent)

    # Shadow + ember-colored glow
    im = paint(im, both.filter(ImageFilter.GaussianBlur(size * .16)), pal["shadow"], pal["shadowA"])
    im = paint(im, both.filter(ImageFilter.GaussianBlur(size * .30)), EMBER, pal["glowA"])
    # Main title: warm white to pale gold (dark ink on light-colored backgrounds)
    im = paint(im, main, gradient((round(x0), round(y0), round(x1), round(y1)), pal["top"], pal["bottom"]))
    # Accent character: red/blue split + crimson
    off = max(2, round(size * .035))
    im = paint(im, accent.transform((W, H), Image.Transform.AFFINE, (1, 0, off, 0, 1, 0)), (60, 140, 255), .55)
    im = paint(im, accent.transform((W, H), Image.Transform.AFFINE, (1, 0, -off, 0, 1, 0)), (255, 40, 60), .55)
    im = paint(im, accent, CRIMSON)

    # The slash itself: thin bright line + cold blue glow, fading at both ends
    line = Image.new("L", (W, H))
    ImageDraw.Draw(line).line((p0, p1), fill=255, width=max(3, round(size * .045)))
    fade = Image.new("L", (W, H))
    fd = ImageDraw.Draw(fade)
    steps = 40
    for i in range(steps):
        u0, u1 = i / steps, (i + 1) / steps
        a = math.sin(math.pi * (u0 + u1) / 2) ** .8
        q0 = (p0[0] + (p1[0] - p0[0]) * u0, p0[1] + (p1[1] - p0[1]) * u0)
        q1 = (p0[0] + (p1[0] - p0[0]) * u1, p0[1] + (p1[1] - p0[1]) * u1)
        fd.line((q0, q1), fill=round(255 * a), width=round(size * .6))
    line = ImageChops.multiply(line, fade)
    im = paint(im, line.filter(ImageFilter.GaussianBlur(size * .22)), (90, 150, 255), 1.0)
    im = paint(im, line.filter(ImageFilter.GaussianBlur(size * .07)), (150, 200, 255), 1.0)
    im = paint(im, line, SLASH)

    # Subtitle + thin rules on both sides
    cmask = Image.new("L", (W, H))
    cd = ImageDraw.Draw(cmask)
    for chh, x, y in cglyphs:
        cd.text((cn_origin[0] + x, cn_origin[1] + y), chh, font=cn_font, fill=255)
    rule = Image.new("L", (W, H))
    rd = ImageDraw.Draw(rule)
    if mode == "h":
        cy = cn_origin[1] + cn_size * .62
        L = size * 1.2
        rd.line((cn_origin[0] - L - cn_size * .6, cy, cn_origin[0] - cn_size * .6, cy), fill=200, width=1)
        rd.line((cn_origin[0] + cw + cn_size * .6, cy, cn_origin[0] + cw + cn_size * .6 + L, cy), fill=200, width=1)
    else:
        cx = cn_origin[0] + cn_size / 2
        rd.line((cx, cn_origin[1] - size * 1.0, cx, cn_origin[1] - cn_size * .5), fill=200, width=1)
        rd.line((cx, cn_origin[1] + ch + cn_size * .5, cx, cn_origin[1] + ch + size * 1.0), fill=200, width=1)
    im = paint(im, cmask.filter(ImageFilter.GaussianBlur(3)), pal["shadow"], .8)
    im = paint(im, ImageChops.lighter(cmask, rule), pal["cn"])

    im = embers(im, block, seed=sum(map(ord, Path(src).stem)))
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, quality=94)
    return dst


def main():
    global JP, CN, ACCENT, FONT
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Typeset a title on a text-free still and save it as a 1920x1080 cover")
    ap.add_argument("src", help="background image (any size; scaled to 1920x1080)")
    ap.add_argument("dst", help="output jpg")
    ap.add_argument("--title", default=JP, help="main title")
    ap.add_argument("--subtitle", default=CN, help="subtitle")
    ap.add_argument("--accent", default=ACCENT, help="character in the main title to highlight (empty string disables it)")
    ap.add_argument("--mode", choices=["h", "v"], default="h", help="h horizontal / v vertical")
    ap.add_argument("--at", nargs=2, type=float, metavar=("X", "Y"), help="title block position (0-1)")
    ap.add_argument("--size", type=int, help="main title size (px)")
    ap.add_argument("--palette", choices=list(PALETTES), default="dark")
    ap.add_argument("--font", default=FONT, help="CJK font file (variable weight preferred)")
    a = ap.parse_args()
    if a.at and not all(math.isfinite(v) and 0 <= v <= 1 for v in a.at):
        ap.error("--at must be between 0 and 1")
    if a.size is not None and a.size <= 0:
        ap.error("--size must be positive")
    if not Path(a.font).is_file():
        ap.error(f"font not found: {a.font}; pass one with --font")
    if not Path(a.src).is_file():
        ap.error(f"background image not found: {a.src}")
    JP, CN, ACCENT, FONT = a.title, a.subtitle, a.accent, a.font
    lay = dict(mode=a.mode, palette=a.palette, center=(a.mode == "h"))
    if a.mode == "v":
        lay.update(at=(.07, .07), size=96)
    if a.at:
        lay["at"] = tuple(a.at)
    if a.size is not None:
        lay["size"] = a.size
    print(compose(a.src, a.dst, lay))


if __name__ == "__main__":
    main()
