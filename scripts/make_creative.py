#!/usr/bin/env python3
"""Make Safa Alsalam Instagram creatives (JPEG) from real product photos.

Usage:
  python3 make_creative.py spec.json

spec.json is a list of slides, each:
  {
    "out": "out/2026-12-13-a.jpg",
    "layout": "product" | "text",
    "size": "feed" | "story",          # feed = 1080x1350, story = 1080x1920
    "photo": "https://safaalsalam.com/upload/products/....png",   # product layout
    "headline": "Bold. Floral. Unforgettable.",
    "subline": "BLACK ROSE  ·  50ML",      # optional, small caps line
    "body": "Longer text for text slides", # text layout
    "theme": "dark" | "light",
    "kicker": "FRAGRANCE TIP 01"           # optional small label above headline
  }
Only real product photos are used. The script never draws bottles or labels.
"""
import io
import json
import os
import sys
import textwrap
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
SIZES = {"feed": (1080, 1350), "story": (1080, 1920)}
GOLD = (201, 168, 106)
CREAM = (246, 240, 230)
INK = (20, 18, 16)
BRAND = "SAFA ALSALAM"
SITE = "safaalsalam.com"


def font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def cover(img, w, h, focus_y=0.5):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = (img.width - w) // 2
    y = int((img.height - h) * focus_y)
    return img.crop((x, y, x + w, y + h))


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def spaced(text):
    """Letter-spaced caps, e.g. 'S A F A   A L S A L A M'."""
    return " ".join("  " if ch == " " else ch for ch in text)


def centered(draw, y, text, fnt, fill, W, spacing=1.15):
    for line in text if isinstance(text, list) else [text]:
        w = draw.textlength(line, font=fnt)
        draw.text(((W - w) / 2, y), line, font=fnt, fill=fill)
        y += int(fnt.size * spacing)
    return y


def gradient(W, H, top_alpha, bottom_alpha, color=(0, 0, 0)):
    g = Image.new("L", (1, 256))
    for i in range(256):
        g.putpixel((0, i), int(top_alpha + (bottom_alpha - top_alpha) * i / 255))
    g = g.resize((W, H))
    layer = Image.new("RGBA", (W, H), color + (0,))
    layer.putalpha(g)
    return layer


def footer(draw, W, H, fg, accent):
    f_brand = font("Montserrat.ttf", 26, 600)
    f_site = font("Montserrat.ttf", 22, 400)
    y = H - 110
    draw.line([(W / 2 - 60, y - 24), (W / 2 + 60, y - 24)], fill=accent, width=2)
    centered(draw, y, spaced(BRAND), f_brand, fg, W)
    centered(draw, y + 40, SITE, f_site, accent, W)


def feather_mask(w, h, side, top):
    m = Image.new("L", (w, h), 255)
    px = m.load()
    for y in range(h):
        for x in range(w):
            a = 1.0
            if x < side:
                a = min(a, x / side)
            if x > w - side:
                a = min(a, (w - x) / side)
            if y < top:
                a = min(a, y / top)
            px[x, y] = int(255 * a)
    return m


def product_slide(s, W, H):
    photo = fetch(s["photo"])
    # Background: the same photo, blurred and darkened, so the frame always matches the shot.
    bg = cover(photo, W, H).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.35).convert("RGBA")
    # Product photo sits in the lower part of the frame, leaving room for the headline.
    top_space = int(H * (0.24 if H == 1350 else 0.22))
    ph = H - top_space
    scale = ph / photo.height
    pw = round(photo.width * scale)
    if pw > W:
        scale = W / photo.width
        pw, ph = W, round(photo.height * scale)
    shot = photo.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    shot.putalpha(feather_mask(pw, ph, max(1, pw // 7), max(1, ph // 6)))
    bg.alpha_composite(shot, ((W - pw) // 2, H - ph))
    base = bg
    top = gradient(W, int(H * 0.36), 190, 0)
    bottom = gradient(W, int(H * 0.22), 0, 200)
    base.alpha_composite(top, (0, 0))
    base.alpha_composite(bottom, (0, H - bottom.height))
    d = ImageDraw.Draw(base)
    y = 70 if H == 1350 else 200
    if s.get("kicker"):
        y = centered(d, y, spaced(s["kicker"].upper()), font("Montserrat.ttf", 24, 600), GOLD, W) + 14
    f_head = font("Playfair.ttf", 64 if len(s.get("headline", "")) < 34 else 52, 600)
    lines = wrap(d, s.get("headline", ""), f_head, W - 160)
    y = centered(d, y, lines, f_head, CREAM, W, 1.18) + 8
    if s.get("subline"):
        centered(d, y + 4, s["subline"].upper(), font("Montserrat.ttf", 26, 500), GOLD, W)
    footer(d, W, H, CREAM, GOLD)
    return base.convert("RGB")


def text_slide(s, W, H):
    dark = s.get("theme", "dark") == "dark"
    bg, fg = (INK, CREAM) if dark else (CREAM, INK)
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, W - 40, H - 40], outline=GOLD, width=2)
    f_kick = font("Montserrat.ttf", 26, 600)
    f_head = font("Playfair.ttf", 76, 600)
    f_body = font("Montserrat.ttf", 36, 400)
    head = wrap(d, s.get("headline", ""), f_head, W - 220)
    paras = [wrap(d, p, f_body, W - 240) for p in s.get("body", "").split("\n") if p.strip()]
    # measure so the block sits in the middle of the frame
    h = (int(f_kick.size * 1.15) + 30 if s.get("kicker") else 0) + len(head) * int(f_head.size * 1.18) + 90
    h += sum(len(p) * int(f_body.size * 1.45) + 18 for p in paras)
    y = max(120, (H - 160 - h) // 2)
    if s.get("kicker"):
        y = centered(d, y, spaced(s["kicker"].upper()), f_kick, GOLD, W) + 30
    y = centered(d, y, head, f_head, fg, W, 1.18) + 40
    d.line([(W / 2 - 50, y), (W / 2 + 50, y)], fill=GOLD, width=2)
    y += 50
    for p in paras:
        y = centered(d, y, p, f_body, fg, W, 1.45) + 18
    footer(d, W, H, fg, GOLD)
    return img


def main(path):
    specs = json.load(open(path, encoding="utf-8"))
    for s in specs:
        W, H = SIZES[s.get("size", "feed")]
        img = product_slide(s, W, H) if s.get("layout", "product") == "product" else text_slide(s, W, H)
        os.makedirs(os.path.dirname(s["out"]) or ".", exist_ok=True)
        img.save(s["out"], "JPEG", quality=90, optimize=True, progressive=False)
        print(s["out"])


if __name__ == "__main__":
    main(sys.argv[1])
