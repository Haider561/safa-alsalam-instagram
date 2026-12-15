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


_CACHE = {}


def fetch(url):
    if url in _CACHE:
        return _CACHE[url].copy()
    _CACHE[url] = _fetch(url)
    return _CACHE[url].copy()


def _fetch(url):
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
    extras(d, s, W, H, CREAM, GOLD)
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
    extras(d, s, W, H, fg, GOLD)
    return img


def accent_from(photo):
    """Pick a rich mid-tone colour from the photo, used for small accents."""
    small = photo.resize((60, 80)).convert("RGB")
    best, score = GOLD, -1
    for c in list(small.getdata()):
        mx, mn = max(c), min(c)
        sat = (mx - mn) / (mx + 1)
        if 70 < mx < 250 and sat > 0.35 and sat * mx > score:
            best, score = c, sat * mx
    # brighten so it reads on dark backgrounds
    f = 230 / max(best)
    return tuple(min(255, int(v * f)) for v in best) if score > 0 else GOLD


def pill(draw, x, y, text, fnt, fg, outline, anchor_right=False):
    w = draw.textlength(text, font=fnt)
    pad = 22
    box_w, box_h = w + pad * 2, fnt.size + 24
    if anchor_right:
        x = x - box_w
    draw.rounded_rectangle([x, y, x + box_w, y + box_h], radius=box_h // 2, outline=outline, width=2)
    draw.text((x + pad, y + 10), text, font=fnt, fill=fg)


def extras(d, s, W, H, fg, accent):
    f = font("Montserrat.ttf", 24, 600)
    if s.get("swipe"):
        pill(d, W - 70, H - 200, "SWIPE  →", f, fg, accent, anchor_right=True)
    if s.get("save"):
        pill(d, 70, H - 200, "SAVE FOR LATER", f, fg, accent)


def place_photo(photo, W, H, top_share):
    """Blurred backdrop from the photo, with the sharp photo in the lower part of the frame."""
    bg = cover(photo, W, H).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.35).convert("RGBA")
    ph = H - int(H * top_share)
    scale = ph / photo.height
    pw = round(photo.width * scale)
    if pw > W:
        scale = W / photo.width
        pw, ph = W, round(photo.height * scale)
    shot = photo.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    shot.putalpha(feather_mask(pw, ph, max(1, pw // 7), max(1, ph // 6)))
    bg.alpha_composite(shot, ((W - pw) // 2, H - ph))
    return bg


def cover_slide(s, W, H):
    """Hook-first cover: large hook headline above the product photo."""
    photo = fetch(s["photo"])
    acc = s.get("accent") and tuple(s["accent"]) or accent_from(photo)
    base = place_photo(photo, W, H, 0.33)
    base.alpha_composite(gradient(W, int(H * 0.42), 220, 0), (0, 0))
    base.alpha_composite(gradient(W, int(H * 0.25), 0, 210), (0, H - int(H * 0.25)))
    d = ImageDraw.Draw(base)
    y = 80
    if s.get("kicker"):
        y = centered(d, y, spaced(s["kicker"].upper()), font("Montserrat.ttf", 26, 600), acc, W) + 18
    f_head = font("Playfair.ttf", 88 if len(s["headline"]) < 26 else 76, 700)
    y = centered(d, y, wrap(d, s["headline"], f_head, W - 140), f_head, CREAM, W, 1.08) + 12
    if s.get("subline"):
        centered(d, y, s["subline"], font("Playfair-Italic.ttf", 38, 400), CREAM, W)
    footer(d, W, H, CREAM, acc)
    extras(d, s, W, H, CREAM, acc)
    return base.convert("RGB")


def editorial_slide(s, W, H):
    """Magazine layout: photo on top, solid panel below with headline and a short line."""
    photo = fetch(s["photo"])
    acc = s.get("accent") and tuple(s["accent"]) or accent_from(photo)
    dark = s.get("theme", "dark") == "dark"
    bg, fg = (INK, CREAM) if dark else (CREAM, INK)
    img = Image.new("RGB", (W, H), bg)
    ph = int(H * 0.62)
    img.paste(place_photo(photo, W, ph, 0.03).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, ph, W, ph + 6], fill=acc)
    y = ph + 50
    if s.get("kicker"):
        d.text((80, y), spaced(s["kicker"].upper()), font=font("Montserrat.ttf", 24, 600), fill=acc)
        y += 50
    f_head = font("Playfair.ttf", 76, 600)
    for line in wrap(d, s["headline"], f_head, W - 160):
        d.text((80, y), line, font=f_head, fill=fg)
        y += int(76 * 1.12)
    if s.get("body"):
        y += 12
        f_body = font("Montserrat.ttf", 30, 400)
        for line in wrap(d, s["body"], f_body, W - 160):
            d.text((80, y), line, font=f_body, fill=fg)
            y += 44
    f_s = font("Montserrat.ttf", 22, 600)
    d.text((80, H - 70), spaced(BRAND), font=f_s, fill=fg)
    tw = d.textlength(SITE, font=f_s)
    d.text((W - 80 - tw, H - 70), SITE, font=f_s, fill=acc)
    if s.get("index"):
        t = s["index"]
        tw = d.textlength(t, font=f_s)
        d.text((W - 80 - tw, ph + 56), t, font=f_s, fill=fg)
    return img


def grid_slide(s, W, H):
    """2x2 grid of real product photos with a headline: covers and 'shop the edit' slides."""
    dark = s.get("theme", "dark") == "dark"
    bg, fg = (INK, CREAM) if dark else (CREAM, INK)
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    y = 80
    if s.get("kicker"):
        y = centered(d, y, spaced(s["kicker"].upper()), font("Montserrat.ttf", 24, 600), GOLD, W) + 16
    f_head = font("Playfair.ttf", 76, 700)
    y = centered(d, y, wrap(d, s["headline"], f_head, W - 140), f_head, fg, W, 1.1) + 24
    gap, m = 14, 60
    cw = (W - 2 * m - gap) // 2
    rows = (min(len(s["items"]), 4) + 1) // 2
    ch = min(int(cw * (1.2 if rows > 1 else 1.75)), (H - y - 190 - gap * (rows - 1)) // rows)
    f_n = font("Montserrat.ttf", 22, 600)
    for i, item in enumerate(s["items"][:4]):
        x0 = m + (i % 2) * (cw + gap)
        y0 = y + (i // 2) * (ch + gap)
        img.paste(cover(fetch(item["photo"]), cw, ch, 0.55), (x0, y0))
        lay = Image.new("RGBA", (cw, 56), (0, 0, 0, 150))
        img.paste(lay, (x0, y0 + ch - 56), lay)
        t = item["name"].upper()
        tw = d.textlength(t, font=f_n)
        d.text((x0 + (cw - tw) / 2, y0 + ch - 44), t, font=f_n, fill=CREAM)
    if s.get("body"):
        centered(d, H - 175, s["body"], font("Montserrat.ttf", 28, 500), GOLD, W)
    f_s = font("Montserrat.ttf", 22, 600)
    centered(d, H - 105, spaced(BRAND), f_s, fg, W)
    centered(d, H - 70, SITE, font("Montserrat.ttf", 20, 400), GOLD, W)
    extras(d, s, W, H, fg, GOLD)
    return img



def main(path):
    specs = json.load(open(path, encoding="utf-8"))
    for s in specs:
        W, H = SIZES[s.get("size", "feed")]
        layout = s.get("layout", "product")
        img = {"product": product_slide, "text": text_slide, "cover": cover_slide,
               "editorial": editorial_slide, "grid": grid_slide}[layout](s, W, H)
        os.makedirs(os.path.dirname(s["out"]) or ".", exist_ok=True)
        img.save(s["out"], "JPEG", quality=90, optimize=True, progressive=False)
        print(s["out"])


if __name__ == "__main__":
    main(sys.argv[1])
