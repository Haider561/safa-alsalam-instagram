#!/usr/bin/env python3
"""Make Safa Alsalam Instagram creatives (JPEG) from real product photos.

Usage:
  python3 make_creative.py spec.json

spec.json is a list of slides, each:
  {
    "out": "out/2026-12-13-a.jpg",
    "layout": "scene" | "diptych" | "mosaic" | "numbered" | "notes" | "quote" | "shop"
              (v3, rendered at 2x) or the older "product" | "text" | "cover" | "editorial" | "grid",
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



# ---------------------------------------------------------------------------
# v3 templates. Rendered at 2x (2160 px wide) and scaled down to 1080 px with
# Lanczos, so type and edges stay crisp after Instagram's own compression.
# Every template uses real photos only, full-bleed and unblurred.
# ---------------------------------------------------------------------------
from PIL import ImageOps

SS = 2  # supersampling factor
SAND = (226, 208, 182)
NIGHT = (16, 20, 34)


def photo_at(url):
    img = fetch(url)
    return img


def crop_to(img, w, h, fx=0.5, fy=0.5, zoom=1.0):
    """Cover-crop with a focus point (fx, fy as 0-1 of the source) and optional zoom."""
    s = max(w / img.width, h / img.height) * zoom
    rw, rh = round(img.width * s), round(img.height * s)
    img = img.resize((rw, rh), Image.LANCZOS)
    x = min(max(0, int(rw * fx - w / 2)), rw - w)
    y = min(max(0, int(rh * fy - h / 2)), rh - h)
    return img.crop((x, y, x + w, y + h))


def F(name, px, weight=None):
    return font(name, int(px), weight)


def brand_mark(d, W, y, fg, u, align="center", x=None):
    f = F("Montserrat.ttf", 21 * u, 600)
    t = spaced(BRAND)
    tw = d.textlength(t, font=f)
    if align == "center":
        x = (W - tw) / 2
    elif align == "right":
        x = W - x - tw
    d.text((x, y), t, font=f, fill=fg)


def soft_band(W, H, y0, y1, color, alpha, fade):
    """A colour band from y0 to y1 that fades out over `fade` px on both sides."""
    m = Image.new("L", (1, H), 0)
    for y in range(H):
        if y0 <= y <= y1:
            a = 1.0
        elif y < y0:
            a = max(0.0, 1 - (y0 - y) / fade)
        else:
            a = max(0.0, 1 - (y - y1) / fade)
        m.putpixel((0, y), int(alpha * a))
    layer = Image.new("RGBA", (W, H), color + (0,))
    layer.putalpha(m.resize((W, H)))
    return layer


def text_block(d, x, y, lines, f, fill, lh, align="left", W=None):
    for ln in lines:
        if align == "center":
            d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=fill)
        else:
            d.text((x, y), ln, font=f, fill=fill)
        y += lh
    return y


def cta_pill(d, x, y, text, u, fg, bg, align="left", W=None):
    f = F("Montserrat.ttf", 24 * u, 700)
    tw = d.textlength(text, font=f)
    bw, bh = tw + 56 * u, 64 * u
    if align == "center":
        x = (W - bw) / 2
    d.rounded_rectangle([x, y, x + bw, y + bh], radius=bh / 2, fill=bg)
    d.text((x + 28 * u, y + (bh - 24 * u) / 2 - 3 * u), text, font=f, fill=fg)
    return y + bh


def scene_slide(s, W, H, u):
    """Full-bleed lifestyle photo, minimal type in one quiet band (top or bottom)."""
    pos = s.get("text_pos", "bottom")
    tone = tuple(s.get("tone", (0, 0, 0)))
    if s.get("panel") and pos == "bottom":
        # Photo fills the top of the frame and melts into a solid panel, so type never sits on the bottle.
        ph_h = int(H * s.get("panel_photo", 0.74))
        shot = crop_to(photo_at(s["photo"]), W, ph_h, *s.get("focus", [0.5, 0.5]), s.get("zoom", 1.0)).convert("RGBA")
        img = Image.new("RGBA", (W, H), tone + (255,))
        fade = int(220 * u)
        m_ = Image.new("L", (1, ph_h), 255)
        for y in range(ph_h - fade, ph_h):
            m_.putpixel((0, y), int(255 * (ph_h - y) / fade))
        shot.putalpha(m_.resize((W, ph_h)))
        img.alpha_composite(shot, (0, 0))
    else:
        img = crop_to(photo_at(s["photo"]), W, H, *s.get("focus", [0.5, 0.5]), s.get("zoom", 1.0)).convert("RGBA")
    img.alpha_composite(soft_band(W, H, 0, int(90 * u), (0, 0, 0), 90, int(120 * u)))
    fg = tuple(s.get("fg", CREAM))
    acc = tuple(s.get("accent", GOLD))
    m = 90 * u
    d0 = ImageDraw.Draw(img)
    f_k = F("Montserrat.ttf", 24 * u, 600)
    f_h = F("Playfair.ttf", s.get("head_size", 92) * u, 600)
    f_sub = F("Playfair-Italic.ttf", 40 * u, 400)
    head = wrap(d0, s.get("headline", ""), f_h, W - 2 * m)
    sub = wrap(d0, s.get("subline", ""), f_sub, W - 2 * m) if s.get("subline") else []
    block = (50 * u if s.get("kicker") else 0) + len(head) * f_h.size * 1.08 + (len(sub) * 54 * u + 16 * u if sub else 0) + (96 * u if s.get("cta") else 0)
    if s.get("headline"):
        if pos == "top":
            y0 = 120 * u
            img.alpha_composite(soft_band(W, H, 0, int(y0 + block), tone, s.get("shade", 150), int(260 * u)))
        else:
            y0 = H - 150 * u - block
            img.alpha_composite(soft_band(W, H, int(y0), H, tone, s.get("shade", 150), int(300 * u)))
    else:
        img.alpha_composite(soft_band(W, H, H - int(110 * u), H, tone, s.get("shade", 110), int(160 * u)))
    d = ImageDraw.Draw(img)
    al = s.get("align", "left")
    if s.get("headline"):
        y = y0
        if s.get("kicker"):
            text_block(d, m, y, [spaced(s["kicker"].upper())], f_k, acc, 0, al, W)
            y += 50 * u
        y = text_block(d, m, y, head, f_h, fg, f_h.size * 1.08, al, W)
        if sub:
            y = text_block(d, m, y + 16 * u, sub, f_sub, fg, 54 * u, al, W)
        if s.get("cta"):
            dark_fg = sum(fg) < 300
            cta_pill(d, m, y + 30 * u, s["cta"], u, CREAM if dark_fg else INK, fg, al, W)
    if pos == "top" and s.get("headline"):
        brand_mark(d, W, H - 80 * u, fg, u)
    else:
        brand_mark(d, W, 60 * u if s.get("headline") else H - 80 * u, fg, u)
    if s.get("index"):
        f_i = F("Montserrat.ttf", 22 * u, 600)
        d.text((W - m - d.textlength(s["index"], font=f_i), 60 * u), s["index"], font=f_i, fill=fg)
    return img.convert("RGB")


def diptych_slide(s, W, H, u):
    """Two real photos side by side with labels and one headline: this-or-that, his and hers."""
    img = Image.new("RGB", (W, H), INK)
    g = 8 * u
    cw = (W - g) // 2
    for i, it in enumerate(s["items"][:2]):
        ph = crop_to(photo_at(it["photo"]), cw, H, *it.get("focus", [0.5, 0.5]), it.get("zoom", 1.0))
        img.paste(ph, (i * (cw + g), 0))
    img = img.convert("RGBA")
    img.alpha_composite(soft_band(W, H, 0, int(330 * u), (0, 0, 0), 170, int(220 * u)))
    img.alpha_composite(soft_band(W, H, H - int(170 * u), H, (0, 0, 0), 170, int(200 * u)))
    d = ImageDraw.Draw(img)
    d.rectangle([cw, int(360 * u), cw + g, H], fill=GOLD)
    f_h = F("Playfair.ttf", 96 * u, 700)
    y = 90 * u
    if s.get("kicker"):
        centered(d, y, spaced(s["kicker"].upper()), F("Montserrat.ttf", 24 * u, 600), GOLD, W)
        y += 52 * u
    centered(d, y, wrap(d, s["headline"], f_h, W - 160 * u), f_h, CREAM, W, 1.05)
    f_l = F("Montserrat.ttf", 26 * u, 700)
    f_n = F("Playfair-Italic.ttf", 44 * u, 400)
    for i, it in enumerate(s["items"][:2]):
        cx = i * (cw + g) + cw / 2
        t = spaced(it.get("label", "").upper())
        d.text((cx - d.textlength(t, font=f_l) / 2, H - 150 * u), t, font=f_l, fill=GOLD)
        d.text((cx - d.textlength(it["name"], font=f_n) / 2, H - 105 * u), it["name"], font=f_n, fill=CREAM)
    if s.get("swipe"):
        pill(d, W - 60 * u, 40 * u, "SWIPE  →", F("Montserrat.ttf", 22 * u, 600), CREAM, GOLD, anchor_right=True)
    return img.convert("RGB")


def mosaic_slide(s, W, H, u):
    """Light editorial collage: headline on cream, one large photo and three small ones."""
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    m, g = 60 * u, 14 * u
    y = 80 * u
    if s.get("kicker"):
        centered(d, y, spaced(s["kicker"].upper()), F("Montserrat.ttf", 24 * u, 600), (150, 112, 60), W)
        y += 54 * u
    f_h = F("Playfair.ttf", 100 * u, 700)
    y = centered(d, y, wrap(d, s["headline"], f_h, W - 2 * m), f_h, INK, W, 1.05) + 30 * u
    items = s["items"]
    bottom = H - 150 * u
    avail = bottom - y
    big_h = int(avail * 0.6)
    small_h = avail - big_h - g
    img.paste(crop_to(photo_at(items[0]["photo"]), W - 2 * m, big_h, *items[0].get("focus", [0.5, 0.5])), (m, int(y)))
    n = len(items) - 1
    sw = (W - 2 * m - g * (n - 1)) // n
    for i, it in enumerate(items[1:]):
        img.paste(crop_to(photo_at(it["photo"]), sw, small_h, *it.get("focus", [0.5, 0.5])), (m + i * (sw + g), int(y + big_h + g)))
    d = ImageDraw.Draw(img)
    if s.get("body"):
        centered(d, H - 125 * u, s["body"], F("Playfair-Italic.ttf", 36 * u, 400), INK, W)
    brand_mark(d, W, H - 66 * u, (120, 100, 70), u)
    if s.get("swipe"):
        pill(d, W - m, H - 140 * u, "SWIPE  →", F("Montserrat.ttf", 22 * u, 600), INK, GOLD, anchor_right=True)
    return img


def numbered_slide(s, W, H, u):
    """Tip slide: oversized numeral on a solid colour taken from the week's palette."""
    bg = tuple(s.get("bg", SAND))
    fg = tuple(s.get("fg", INK))
    acc = tuple(s.get("accent", (150, 100, 50)))
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    m = 100 * u
    f_num = F("Playfair-Italic.ttf", 520 * u, 700)
    tint = tuple(int(b * 0.86 + a * 0.14) for a, b in zip(acc, bg))
    d.text((m - 30 * u, 40 * u), s["number"], font=f_num, fill=tint)
    y = 560 * u
    if s.get("kicker"):
        d.text((m, y), spaced(s["kicker"].upper()), font=F("Montserrat.ttf", 24 * u, 700), fill=acc)
        y += 60 * u
    f_h = F("Playfair.ttf", 88 * u, 700)
    y = text_block(d, m, y, wrap(d, s["headline"], f_h, W - 2 * m), f_h, fg, f_h.size * 1.08) + 30 * u
    d.line([(m, y), (m + 120 * u, y)], fill=acc, width=int(4 * u))
    y += 50 * u
    f_b = F("Montserrat.ttf", 36 * u, 400)
    text_block(d, m, y, wrap(d, s.get("body", ""), f_b, W - 2 * m), f_b, fg, 54 * u)
    if s.get("photo"):
        r = 170 * u
        ph = crop_to(photo_at(s["photo"]), int(2 * r), int(2 * r), *s.get("focus", [0.5, 0.5]), s.get("zoom", 1.0))
        mask = Image.new("L", ph.size, 0)
        ImageDraw.Draw(mask).ellipse([0, 0, ph.width - 1, ph.height - 1], fill=255)
        img.paste(ph, (int(W - m - 2 * r + 20 * u), int(150 * u)), mask)
    brand_mark(d, W, H - 90 * u, fg, u, "left", m)
    t = s.get("index", "")
    f_i = F("Montserrat.ttf", 22 * u, 600)
    d.text((W - m - d.textlength(t, font=f_i), H - 90 * u), t, font=f_i, fill=fg)
    return img


def notes_slide(s, W, H, u):
    """Split layout: photo on the left, the notes Safa Alsalam has published on the right."""
    img = Image.new("RGB", (W, H), CREAM)
    pw = int(W * 0.46)
    img.paste(crop_to(photo_at(s["photo"]), pw, H, *s.get("focus", [0.5, 0.5]), s.get("zoom", 1.0)), (0, 0))
    d = ImageDraw.Draw(img)
    x = pw + 70 * u
    y = 150 * u
    acc = tuple(s.get("accent", (140, 30, 40)))
    d.text((x, y), spaced(s.get("kicker", "WHAT'S INSIDE").upper()), font=F("Montserrat.ttf", 22 * u, 700), fill=acc)
    y += 60 * u
    f_h = F("Playfair.ttf", 84 * u, 700)
    y = text_block(d, x, y, wrap(d, s["headline"], f_h, W - x - 60 * u), f_h, INK, f_h.size * 1.05) + 40 * u
    f_n = F("Playfair-Italic.ttf", 46 * u, 400)
    f_g = F("Montserrat.ttf", 20 * u, 600)
    for grp in s["groups"]:
        d.text((x, y), spaced(grp["label"].upper()), font=f_g, fill=(130, 110, 80))
        y += 44 * u
        for n in grp["notes"]:
            d.ellipse([x, y + 22 * u, x + 10 * u, y + 32 * u], fill=acc)
            d.text((x + 30 * u, y), n, font=f_n, fill=INK)
            y += 62 * u
        y += 26 * u
    if s.get("source"):
        f_s = F("Montserrat.ttf", 19 * u, 400)
        text_block(d, x, H - 200 * u, wrap(d, s["source"], f_s, W - x - 60 * u), f_s, (120, 105, 85), 28 * u)
    brand_mark(d, W, H - 90 * u, INK, u, "left", x)
    return img


def star(d, cx, cy, r, fill):
    import math
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def quote_slide(s, W, H, u):
    """A real customer's review on their own photo, in a frosted card."""
    base = crop_to(ImageOps.exif_transpose(photo_at(s["photo"])), W, H, *s.get("focus", [0.5, 0.5]), s.get("zoom", 1.0))
    m = 70 * u
    f_q = F("Playfair-Italic.ttf", s.get("quote_size", 62) * u, 500)
    d0 = ImageDraw.Draw(base)
    q = wrap(d0, "“" + s["quote"] + "”", f_q, W - 2 * m - 120 * u)
    card_h = int(150 * u + len(q) * f_q.size * 1.22 + 150 * u)
    y0 = H - m - card_h
    box = (m, y0, W - m, H - m)
    region = base.crop(box).filter(ImageFilter.GaussianBlur(30 * u))
    region = Image.blend(region, Image.new("RGB", region.size, CREAM), 0.78)
    mask = Image.new("L", region.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, region.width - 1, region.height - 1], radius=int(28 * u), fill=255)
    base.paste(region, box[:2], mask)
    d = ImageDraw.Draw(base)
    x = m + 60 * u
    y = y0 + 60 * u
    for i in range(5):
        star(d, x + 22 * u + i * 52 * u, y + 20 * u, 22 * u, (196, 150, 60))
    f_v = F("Montserrat.ttf", 20 * u, 700)
    t = spaced("VERIFIED BUYER")
    d.text((W - m - 60 * u - d.textlength(t, font=f_v), y + 8 * u), t, font=f_v, fill=(120, 100, 70))
    y += 80 * u
    y = text_block(d, x, y, q, f_q, INK, f_q.size * 1.22) + 24 * u
    f_n = F("Montserrat.ttf", 26 * u, 600)
    d.text((x, y), s["name"], font=f_n, fill=INK)
    if s.get("product"):
        pt = s["product"]
        d.text((W - m - 60 * u - d.textlength(pt, font=f_n), y), pt, font=f_n, fill=(150, 112, 60))
    top = base.convert("RGBA")
    top.alpha_composite(soft_band(W, H, 0, int(110 * u), (0, 0, 0), 120, int(140 * u)))
    d = ImageDraw.Draw(top)
    if s.get("kicker"):
        d.text((m, 56 * u), spaced(s["kicker"].upper()), font=F("Montserrat.ttf", 22 * u, 700), fill=CREAM)
    brand_mark(d, W, 56 * u, CREAM, u, "right", m)
    return top.convert("RGB")


def shop_slide(s, W, H, u):
    """End slide that sells: arched product photo, price and three ways to order."""
    dark = s.get("theme", "light") == "dark"
    bg, fg = (INK, CREAM) if dark else (CREAM, INK)
    acc = tuple(s.get("accent", GOLD if dark else (150, 112, 60)))
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    aw, ah = int(560 * u), int(700 * u)
    ax, ay = (W - aw) // 2, int(110 * u)
    ph = crop_to(photo_at(s["photo"]), aw, ah, *s.get("focus", [0.5, 0.5]), s.get("zoom", 1.0))
    mask = Image.new("L", (aw, ah), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([0, 0, aw - 1, aw - 1], fill=255)
    md.rectangle([0, aw // 2, aw - 1, ah - 1], fill=255)
    img.paste(ph, (ax, ay), mask)
    d.arc([ax - 16 * u, ay - 16 * u, ax + aw + 16 * u, ay + aw + 16 * u], 180, 360, fill=acc, width=int(3 * u))
    y = ay + ah + 50 * u
    f_h = F("Playfair.ttf", 76 * u, 700)
    y = centered(d, y, wrap(d, s["headline"], f_h, W - 160 * u), f_h, fg, W, 1.08) + 6 * u
    if s.get("price"):
        y = centered(d, y, s["price"], F("Playfair-Italic.ttf", 44 * u, 400), acc, W) + 26 * u
    f_o = F("Montserrat.ttf", 26 * u, 600)
    opts = s.get("order", ["Tap the link in our bio", "DM us “ORDER”", "safaalsalam.com"])
    line = "   ·   ".join(opts)
    if d.textlength(line, font=f_o) > W - 140 * u:
        for o in opts:
            y = centered(d, y, o, f_o, fg, W, 1.5)
    else:
        centered(d, y, line, f_o, fg, W)
    brand_mark(d, W, H - 80 * u, fg, u)
    if s.get("save"):
        pill(d, 60 * u, 40 * u, "SAVE FOR LATER", F("Montserrat.ttf", 22 * u, 600), fg, acc)
    return img


V3 = {"scene": scene_slide, "diptych": diptych_slide, "mosaic": mosaic_slide,
      "numbered": numbered_slide, "notes": notes_slide, "quote": quote_slide, "shop": shop_slide}


def save_jpeg(img, out):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    # 4:4:4 chroma and high quality keep thin gold type clean after Instagram re-encodes.
    img.save(out, "JPEG", quality=95, subsampling=0, optimize=True)


def main(path):
    specs = json.load(open(path, encoding="utf-8"))
    for s in specs:
        W, H = SIZES[s.get("size", "feed")]
        layout = s.get("layout", "product")
        if layout in V3:
            big = V3[layout](s, W * SS, H * SS, SS)
            img = big.resize((W, H), Image.LANCZOS)
            img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=2))
        else:
            img = {"product": product_slide, "text": text_slide, "cover": cover_slide,
                   "editorial": editorial_slide, "grid": grid_slide}[layout](s, W, H)
        save_jpeg(img, s["out"])
        print(s["out"])


if __name__ == "__main__":
    main(sys.argv[1])
