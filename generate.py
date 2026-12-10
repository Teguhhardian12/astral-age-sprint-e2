#!/usr/bin/env python3
"""Astral Age Sprint entry 2 — fully procedural 45s vertical video generator.

Renders 720x1280 @ 24fps, 8 distinct shots (one per keyframe sample point),
80s New Age space-magic: nebula skies, chrome geometry, glowing sigils,
synthwave sun/grid, hooded traveller large in shot 1 and back in shot 8.
Everything is drawn with numpy + PIL from scratch. No borrowed assets.
"""
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

W, H = 720, 1280
FPS = 24
DUR = 45.0
NFRAMES = int(FPS * DUR)          # 1080
SHOT_LEN = DUR / 8.0              # 5.625 s per shot; sample at shot centre

# ---------------------------------------------------------------- helpers
def vgrad(top, mid, bot):
    """Vertical 3-stop gradient, half res then upscaled for smoothness."""
    w2, h2 = 360, 640
    y = np.linspace(0.0, 1.0, h2)
    arr = np.zeros((h2, w2, 3), dtype=np.float32)
    for c in range(3):
        stops = np.array([top[c], mid[c], bot[c]], dtype=np.float32)
        arr[:, :, c] = np.interp(y, [0.0, 0.5, 1.0], stops)[:, None]
    return Image.fromarray(arr.astype(np.uint8)).resize((W, H), Image.BICUBIC)


def nebula_bg(seed, top, mid, bot, blobs):
    """Gradient sky + soft radial nebula blobs + fine grain."""
    rng = np.random.default_rng(seed)
    img = vgrad(top, mid, bot)
    arr = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xx /= W
    yy /= H
    for (bx, by, r, color, amp) in blobs:
        d2 = ((xx - bx) ** 2 + ((yy - by) * 1.8) ** 2) / (r * r)
        fall = np.exp(-d2 * 2.2) * amp
        for c in range(3):
            arr[:, :, c] += fall * color[c]
    # fine grain: small noise, blurred, low amplitude
    nz = rng.normal(0, 1, (160, 90)).astype(np.float32)
    nz_img = Image.fromarray(((nz - nz.min()) / (nz.max() - nz.min()) * 255).astype(np.uint8))
    nz_img = nz_img.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))
    nza = (np.asarray(nz_img).astype(np.float32) - 127.0) * 0.10
    arr += nza[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def glow_sprite(size, color, core=0.35):
    """Radial glow disc, RGBA."""
    s = size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    cx = cy = s / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (s / 2.0)
    alpha = np.clip(1.0 - r, 0, 1) ** 2.2
    alpha = np.where(r < core, 1.0, alpha)
    out = np.zeros((s, s, 4), dtype=np.uint8)
    for c in range(3):
        out[:, :, c] = color[c]
    out[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def sun_sprite(size=640):
    """Synthwave sun: yellow->orange->magenta disc with widening gaps."""
    s = size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    cx = cy = s / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (s / 2.0)
    disc = (r <= 1.0).astype(np.float32)
    # vertical colour ramp by y
    t = np.clip(yy / s, 0, 1)
    col = np.zeros((s, s, 3), dtype=np.float32)
    top = np.array([255, 236, 130], np.float32)
    mid = np.array([255, 140, 60], np.float32)
    bot = np.array([255, 60, 170], np.float32)
    for c in range(3):
        col[:, :, c] = np.where(t < 0.5,
                                top[c] + (mid[c] - top[c]) * (t * 2),
                                mid[c] + (bot[c] - mid[c]) * ((t - 0.5) * 2))
    # horizontal gaps, wider toward the bottom half
    gap = np.zeros((s, s), dtype=np.float32)
    for gy in range(0, s, 14):
        width = max(2, int((gy / s) * 16))
        gap[gy:gy + width, :] = 1.0
    rows = np.linspace(0.0, 1.0, s, dtype=np.float32)[:, None]
    vert = np.clip((rows - 0.45) * 2.2, 0, 1)
    alpha = disc * (1.0 - gap * vert)
    out = np.zeros((s, s, 4), dtype=np.uint8)
    out[:, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
    out[:, :, 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def sigil_sprite(size=760, color=(255, 215, 120), accent=(80, 230, 255)):
    """Glowing mandala: concentric rings, ticks, hexagram, rune dots."""
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = s / 2.0
    d.ellipse([c - 0.48 * s, c - 0.48 * s, c + 0.48 * s, c + 0.48 * s],
              outline=color + (255,), width=7)
    d.ellipse([c - 0.42 * s, c - 0.42 * s, c + 0.42 * s, c + 0.42 * s],
              outline=accent + (220,), width=3)
    for k in range(24):
        a = math.radians(k * 15)
        r0, r1 = 0.44 * s, (0.48 if k % 2 == 0 else 0.465) * s
        d.line([c + r0 * math.cos(a), c + r0 * math.sin(a),
                c + r1 * math.cos(a), c + r1 * math.sin(a)],
               fill=color + (255,), width=4)
    # hexagram (two triangles)
    for flip in (0, 180):
        pts = []
        for k in range(3):
            a = math.radians(flip + k * 120 - 90)
            pts.append((c + 0.36 * s * math.cos(a), c + 0.36 * s * math.sin(a)))
        d.polygon(pts, outline=accent + (255,), width=5)
    d.ellipse([c - 0.16 * s, c - 0.16 * s, c + 0.16 * s, c + 0.16 * s],
              outline=color + (255,), width=5)
    for k in range(8):
        a = math.radians(k * 45)
        x, y = c + 0.28 * s * math.cos(a), c + 0.28 * s * math.sin(a)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=color + (255,))
    return img


def stars_layer(seed, n=420):
    """Two star fields (bright / dim) for a cheap twinkle via blend."""
    rng = np.random.default_rng(seed)
    imgs = []
    for frac, smax in ((0.55, 3), (0.45, 2)):
        img = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(img)
        for _ in range(int(n * frac)):
            x = rng.uniform(0, W)
            y = rng.uniform(0, H * 0.92)
            r = rng.uniform(0.6, smax)
            b = rng.uniform(140, 255)
            tint = rng.choice([(255, 255, 255), (200, 220, 255), (255, 220, 240)])
            col = tuple(int(b * t / 255) for t in tint)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        imgs.append(img)
    return imgs


def screen(base, layer):
    """Screen blend of an RGB layer onto base (numpy, fast)."""
    a = np.asarray(base).astype(np.float32) / 255.0
    b = np.asarray(layer).astype(np.float32) / 255.0
    out = 1.0 - (1.0 - a) * (1.0 - b)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


def paste_glow(img, sprite, cx, cy, scale=1.0, alpha=255):
    """Paste an RGBA sprite centred at (cx, cy), optionally scaled."""
    s = sprite
    if scale != 1.0:
        s = sprite.resize((int(sprite.width * scale), int(sprite.height * scale)),
                          Image.BICUBIC)
    if alpha < 255:
        s = s.copy()
        a = s.split()[3].point(lambda v: v * alpha // 255)
        s.putalpha(a)
    img.paste(s, (int(cx - s.width / 2), int(cy - s.height / 2)), s)


def draw_grid(d, horizon, t, cx=360, col=(255, 90, 200), col2=(80, 230, 255)):
    """Synthwave perspective grid below the horizon, scrolling with t."""
    # horizontal lines, accelerating toward the viewer
    frac = (t * 0.55) % 1.0
    for k in range(9):
        p = (k + frac) / 9.0
        y = horizon + (H - horizon) * (p ** 1.9)
        wdt = 1 + int(p * 3)
        d.line([(0, y), (W, y)], fill=col, width=wdt)
    # verticals fanning from the vanishing point
    for i in range(-9, 10):
        x0 = cx + i * 34
        x1 = cx + i * 175
        d.line([(x0, horizon), (x1, H)], fill=col2, width=2)


def sparkles(d, rng_seed, t, n=46, area=(0, 0, W, H)):
    """Twinkling 4-point star sparkles, deterministic per shot."""
    rng = np.random.default_rng(rng_seed)
    x0, y0, x1, y1 = area
    for _ in range(n):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        ph = rng.uniform(0, 6.28)
        amp = 0.5 + 0.5 * math.sin(t * 2.4 + ph)
        r = 2 + 7 * amp
        col = rng.choice([(255, 255, 255), (255, 220, 140), (160, 240, 255)])
        d.line([(x - r, y), (x + r, y)], fill=tuple(col), width=2)
        d.line([(x, y - r), (x, y + r)], fill=tuple(col), width=2)

# ---------------------------------------------------------------- traveller
def traveller_front(img, cx, base_y, s, rim=(255, 90, 200), eye=(120, 240, 255),
                    staff=False, orb_color=(255, 215, 120), sway=0.0):
    """Hooded traveller, front view. s = figure height in px."""
    d = ImageDraw.Draw(img)
    shoulder_y = base_y - s * 0.76
    # cloak: wide hem, slight sway
    hem = 0.30 * s
    pts = [(cx - 0.13 * s + sway, shoulder_y),
           (cx + 0.13 * s + sway, shoulder_y),
           (cx + hem + sway * 2, base_y),
           (cx - hem + sway * 2, base_y)]
    d.polygon(pts, fill=(24, 8, 44))
    # cloak fold shading
    d.line([(cx, shoulder_y + 0.05 * s), (cx + sway, base_y)],
           fill=(52, 20, 88), width=max(3, int(s * 0.02)))
    # hood
    hy = shoulder_y - 0.05 * s
    hr = 0.135 * s
    d.ellipse([cx - hr + sway, hy - hr, cx + hr + sway, hy + hr], fill=(14, 5, 28))
    # face shadow
    fr = 0.082 * s
    d.ellipse([cx - fr + sway, hy - fr * 0.8, cx + fr + sway, hy + fr], fill=(4, 2, 10))
    # glowing eyes
    er = max(2, int(s * 0.012))
    for ex in (-0.032, 0.032):
        d.ellipse([cx + ex * s - er + sway, hy - er,
                   cx + ex * s + er + sway, hy + er], fill=eye)
    # rim light: hood arc + cloak edges
    d.arc([cx - hr + sway, hy - hr, cx + hr + sway, hy + hr],
          start=200, end=340, fill=rim, width=max(3, int(s * 0.012)))
    d.line([(cx - 0.13 * s + sway, shoulder_y), (cx - hem + sway * 2, base_y)],
           fill=rim, width=max(3, int(s * 0.012)))
    d.line([(cx + 0.13 * s + sway, shoulder_y), (cx + hem + sway * 2, base_y)],
           fill=(80, 230, 255), width=max(3, int(s * 0.012)))
    # chest sigil: small glowing ring + triangle
    cy = shoulder_y + 0.22 * s
    cr = 0.045 * s
    d.ellipse([cx - cr + sway, cy - cr, cx + cr + sway, cy + cr],
              outline=(255, 215, 120), width=max(2, int(s * 0.008)))
    d.polygon([(cx + sway, cy - cr * 0.7), (cx - cr * 0.6 + sway, cy + cr * 0.5),
               (cx + cr * 0.6 + sway, cy + cr * 0.5)],
              outline=(255, 215, 120), width=max(2, int(s * 0.006)))
    if staff:
        sx0 = cx + 0.22 * s + sway * 2
        sx1 = cx + 0.27 * s + sway * 2
        d.line([(sx0, base_y - 0.05 * s), (sx1, base_y - 1.02 * s)],
               fill=(200, 170, 120), width=max(4, int(s * 0.014)))
        oy = base_y - 1.06 * s
        paste_glow(img, GLOW_ORB, sx1, oy, scale=0.55)
        d.ellipse([sx1 - 0.035 * s, oy - 0.035 * s, sx1 + 0.035 * s, oy + 0.035 * s],
                  fill=orb_color)
    return d


def traveller_side(img, cx, base_y, s, rim=(255, 90, 200), walk=0.0):
    """Hooded traveller, side-profile walking silhouette (faces right)."""
    d = ImageDraw.Draw(img)
    shoulder_y = base_y - s * 0.76
    waist_y = base_y - s * 0.38
    lean = 0.05 * s
    # cloak with a waist kink so it reads as a figure, not a triangle
    pts = [(cx - 0.09 * s + lean, shoulder_y),
           (cx + 0.11 * s + lean, shoulder_y),
           (cx + 0.13 * s + lean, waist_y),
           (cx + 0.24 * s + lean, base_y),
           (cx - 0.22 * s + lean, base_y),
           (cx - 0.11 * s + lean, waist_y)]
    d.polygon(pts, fill=(24, 8, 44))
    # hood: circle + pointed peak facing the walk direction
    hy = shoulder_y - 0.03 * s
    hr = 0.115 * s
    d.ellipse([cx - hr + lean, hy - hr, cx + hr + lean, hy + hr], fill=(14, 5, 28))
    d.polygon([(cx + 0.02 * s + lean, hy - hr * 1.05),
               (cx + hr * 1.15 + lean, hy - hr * 0.1),
               (cx + 0.02 * s + lean, hy - hr * 0.25)], fill=(14, 5, 28))
    # face shadow + one glowing eye
    d.ellipse([cx - hr * 0.45 + lean, hy - hr * 0.55,
               cx + hr * 0.7 + lean, hy + hr * 0.45], fill=(4, 2, 10))
    er = max(2, int(s * 0.011))
    d.ellipse([cx + 0.30 * hr + lean - er, hy - er,
               cx + 0.30 * hr + lean + er, hy + er], fill=(120, 240, 255))
    # rim light on both cloak edges
    d.line([(cx - 0.09 * s + lean, shoulder_y), (cx - 0.11 * s + lean, waist_y),
            (cx - 0.22 * s + lean, base_y)], fill=rim, width=max(3, int(s * 0.012)))
    d.line([(cx + 0.11 * s + lean, shoulder_y), (cx + 0.13 * s + lean, waist_y),
            (cx + 0.24 * s + lean, base_y)], fill=(80, 230, 255),
           width=max(3, int(s * 0.012)))
    d.arc([cx - hr + lean, hy - hr, cx + hr + lean, hy + hr],
          start=300, end=60, fill=rim, width=max(3, int(s * 0.011)))
    # walking staff, close to the body
    sx = cx + 0.20 * s + lean
    d.line([(sx, base_y), (sx + 0.02 * s, base_y - 0.95 * s)],
           fill=(200, 170, 120), width=max(4, int(s * 0.014)))
    oy = base_y - 0.98 * s
    paste_glow(img, GLOW_ORB, sx + 0.02 * s, oy, scale=0.4)
    d.ellipse([sx + 0.02 * s - 0.03 * s, oy - 0.03 * s,
               sx + 0.02 * s + 0.03 * s, oy + 0.03 * s], fill=(255, 215, 120))
    return d


# ---------------------------------------------------------------- shared art
GLOW_ORB = glow_sprite(220, (255, 215, 120))
GLOW_CYAN = glow_sprite(220, (80, 230, 255))
GLOW_MAGENTA = glow_sprite(260, (255, 90, 200))
SUN = sun_sprite(640)
SIGIL = sigil_sprite(760)
SIGIL_SMALL = sigil_sprite(420, color=(160, 240, 255), accent=(255, 215, 120))

BGS = {}
STARLAYERS = {}


def prep_shot(i):
    """Precompute background + star layers for shot i."""
    if i == 0:
        bg = nebula_bg(11, (28, 6, 60), (96, 20, 130), (20, 4, 44),
                       [(0.5, 0.28, 0.42, (150, 40, 160), 0.9),
                        (0.15, 0.75, 0.35, (40, 120, 160), 0.7),
                        (0.85, 0.15, 0.3, (200, 60, 120), 0.6)])
    elif i == 1:
        bg = nebula_bg(22, (8, 30, 70), (20, 70, 110), (60, 10, 80),
                       [(0.5, 0.2, 0.45, (30, 140, 180), 0.9),
                        (0.8, 0.6, 0.35, (160, 50, 150), 0.7),
                        (0.2, 0.85, 0.3, (20, 90, 140), 0.6)])
    elif i == 2:
        bg = nebula_bg(33, (16, 4, 52), (70, 16, 110), (10, 4, 34),
                       [(0.5, 0.35, 0.5, (140, 40, 170), 0.9),
                        (0.12, 0.2, 0.3, (60, 30, 140), 0.6),
                        (0.88, 0.7, 0.32, (200, 120, 60), 0.55)])
    elif i == 3:
        bg = nebula_bg(44, (60, 8, 50), (130, 24, 90), (24, 6, 40),
                       [(0.5, 0.3, 0.45, (200, 50, 120), 0.9),
                        (0.15, 0.7, 0.35, (40, 160, 180), 0.65),
                        (0.85, 0.12, 0.3, (220, 80, 60), 0.55)])
    elif i == 4:
        bg = nebula_bg(55, (50, 10, 70), (170, 60, 90), (240, 110, 60),
                       [(0.5, 0.55, 0.5, (255, 110, 60), 0.9),
                        (0.2, 0.2, 0.35, (150, 50, 170), 0.7),
                        (0.85, 0.8, 0.3, (255, 160, 90), 0.5)])
    elif i == 5:
        bg = nebula_bg(66, (6, 34, 56), (24, 90, 110), (60, 16, 90),
                       [(0.5, 0.3, 0.45, (30, 170, 160), 0.9),
                        (0.18, 0.75, 0.35, (140, 50, 170), 0.7),
                        (0.85, 0.18, 0.3, (60, 220, 200), 0.55)])
    elif i == 6:
        bg = nebula_bg(77, (10, 4, 30), (46, 10, 80), (8, 2, 20),
                       [(0.5, 0.42, 0.5, (170, 60, 200), 0.8),
                        (0.2, 0.15, 0.3, (60, 40, 160), 0.6),
                        (0.85, 0.8, 0.3, (220, 160, 60), 0.5)])
    else:
        bg = nebula_bg(88, (40, 10, 70), (150, 50, 120), (250, 150, 80),
                       [(0.5, 0.35, 0.5, (255, 130, 120), 0.9),
                        (0.15, 0.7, 0.35, (140, 50, 170), 0.7),
                        (0.85, 0.15, 0.3, (255, 200, 110), 0.6)])
    BGS[i] = bg
    STARLAYERS[i] = stars_layer(100 + i)


def overlay_alpha(img, draw_fn):
    """Draw with alpha onto an RGB image via an RGBA overlay."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_fn(d)
    img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), (0, 0))


# ---------------------------------------------------------------- shots
def shot0(img, t):
    """Opening: traveller LARGE facing viewer, synthwave sun behind."""
    bob = math.sin(t * 1.6) * 7
    sun_y = 560 + bob * 0.5
    paste_glow(img, GLOW_MAGENTA, 360, sun_y, scale=3.4, alpha=150)
    img.paste(SUN, (360 - 320, int(sun_y - 320)), SUN)
    d = ImageDraw.Draw(img)
    draw_grid(d, 990, t, col=(255, 90, 200))
    # ground mist
    overlay_alpha(img, lambda dd: dd.ellipse([40, 1080, 680, 1260],
                                             fill=(150, 60, 180, 60)))
    traveller_front(img, 360, 1210, 780, sway=math.sin(t * 1.1) * 5)
    sparkles(ImageDraw.Draw(img), 201, t, 40, (40, 60, 680, 700))
    return img


def shot1(img, t):
    """Chrome bridge over a nebula sea, floating octahedra, traveller walks."""
    d = ImageDraw.Draw(img)
    # sea glow at horizon
    paste_glow(img, GLOW_CYAN, 360, 640, scale=2.2, alpha=100)
    # floating chrome octahedra
    for (ox, oy0, osz, ph) in ((150, 420, 90, 0.0), (580, 330, 120, 2.1), (150, 600, 70, 4.0)):
        oy = oy0 + math.sin(t * 1.2 + ph) * 14
        pts = [(ox, oy - osz), (ox + osz * 0.7, oy), (ox, oy + osz), (ox - osz * 0.7, oy)]
        d.polygon(pts, outline=(200, 230, 255), width=4)
        d.line([(ox, oy - osz), (ox, oy + osz)], fill=(255, 90, 200), width=2)
        d.line([(ox - osz * 0.7, oy), (ox + osz * 0.7, oy)], fill=(80, 230, 255), width=2)
        paste_glow(img, GLOW_CYAN, ox, oy, scale=osz / 110.0, alpha=90)
    # chrome platform the traveller walks on (low horizon, seen from the side)
    d.polygon([(0, 1130), (720, 1130), (720, H), (0, H)], fill=(22, 24, 46))
    d.line([(0, 1130), (720, 1130)], fill=(80, 230, 255), width=4)
    for i in range(-6, 7):
        d.line([(360 + i * 46, 1130), (360 + i * 150, H)], fill=(60, 70, 120), width=2)
    d.line([(0, 1210), (720, 1210)], fill=(255, 90, 200), width=2)
    # traveller walking across the platform toward the viewer
    cx = 300 + t * 16
    traveller_side(img, cx, 1130, 520, walk=t)
    sparkles(ImageDraw.Draw(img), 202, t, 36, (30, 60, 690, 640))
    return img


def shot2(img, t):
    """Giant glowing sigil mandala in the sky, traveller small below."""
    ang = t * 6.0
    sig = SIGIL.rotate(ang, resample=Image.BICUBIC, center=(380, 380))
    paste_glow(img, GLOW_ORB, 360, 470, scale=3.2, alpha=130)
    img.paste(sig, (360 - 380, 470 - 380), sig)
    sig2 = SIGIL_SMALL.rotate(-ang * 1.7, resample=Image.BICUBIC, center=(210, 210))
    img.paste(sig2, (360 - 210, 470 - 210), sig2)
    # light beams down from the sigil
    overlay_alpha(img, lambda dd: [
        dd.line([(360 - 90, 700), (240, H)], fill=(255, 215, 120, 110), width=14),
        dd.line([(360 + 90, 700), (480, H)], fill=(255, 215, 120, 110), width=14),
        dd.line([(360, 700), (360, H)], fill=(255, 215, 120, 90), width=10)])
    d = ImageDraw.Draw(img)
    # ridge
    d.polygon([(0, 1180), (200, 1090), (420, 1150), (720, 1080), (720, H), (0, H)],
              fill=(18, 8, 36))
    traveller_front(img, 360, 1215, 400, sway=math.sin(t * 1.1) * 3)
    sparkles(ImageDraw.Draw(img), 203, t, 44, (30, 60, 690, 800))
    return img


def shot3(img, t):
    """Nebula canyon: chrome obelisks, waterfall of stars, traveller at base."""
    d = ImageDraw.Draw(img)
    # canyon walls
    d.polygon([(0, 0), (150, 0), (110, 700), (60, H), (0, H)], fill=(26, 8, 40))
    d.polygon([(720, 0), (580, 0), (620, 720), (660, H), (720, H)], fill=(30, 8, 44))
    d.line([(150, 0), (110, 700), (60, H)], fill=(80, 230, 255), width=4)
    d.line([(580, 0), (620, 720), (660, H)], fill=(255, 90, 200), width=4)
    # star waterfall: falling streaks
    overlay_alpha(img, lambda dd: [
        dd.line([(x, (y0 + t * 260) % 1150), (x, (y0 + t * 260) % 1150 + 70)],
                fill=(220, 240, 255, 150), width=4)
        for (x, y0) in ((240, 80), (300, 300), (360, 40), (420, 220), (480, 120),
                        (270, 520), (450, 480), (330, 700), (200, 200), (520, 350),
                        (390, 600), (250, 900))])
    # central chrome obelisk
    d.polygon([(300, 1080), (300, 420), (360, 300), (420, 420), (420, 1080)],
              fill=(52, 56, 96))
    d.polygon([(340, 1080), (340, 460), (360, 380), (380, 460), (380, 1080)],
              fill=(90, 100, 150))
    d.line([(300, 420), (360, 300), (420, 420)], fill=(255, 215, 120), width=5)
    d.line([(300, 1080), (300, 420)], fill=(80, 230, 255), width=4)
    d.line([(420, 1080), (420, 420)], fill=(255, 90, 200), width=4)
    paste_glow(img, GLOW_ORB, 360, 330, scale=1.3, alpha=220)
    d.ellipse([342, 312, 378, 348], fill=(255, 230, 150))
    traveller_front(img, 360, 1245, 420, sway=math.sin(t * 1.1) * 3)
    sparkles(ImageDraw.Draw(img), 204, t, 36, (150, 60, 580, 400))
    return img


def shot4(img, t):
    """Sunset: huge synthwave sun sinking over a grid sea, traveller on ridge."""
    bob = math.sin(t * 1.2) * 5
    sun_y = 830 + bob
    paste_glow(img, GLOW_MAGENTA, 360, sun_y, scale=3.6, alpha=160)
    img.paste(SUN, (360 - 320, int(sun_y - 320)), SUN)
    d = ImageDraw.Draw(img)
    draw_grid(d, 880, t, col=(255, 140, 80), col2=(255, 90, 200))
    # ridge silhouette
    d.polygon([(0, 1060), (180, 990), (360, 1030), (540, 980), (720, 1040),
               (720, H), (0, H)], fill=(20, 6, 34))
    traveller_front(img, 360, 1085, 430, rim=(255, 140, 80), staff=True,
                    orb_color=(255, 230, 150), sway=math.sin(t * 1.1) * 3)
    # drifting light motes
    sparkles(ImageDraw.Draw(img), 205, t, 42, (30, 700, 690, 1000))
    return img


def shot5(img, t):
    """Crystal rune forest: glowing trees, mist, traveller with staff."""
    d = ImageDraw.Draw(img)
    # mist bands
    overlay_alpha(img, lambda dd: [
        dd.ellipse([-80, 980, 800, 1120], fill=(80, 200, 200, 45)),
        dd.ellipse([-80, 1120, 800, 1260], fill=(140, 90, 200, 45))])
    # crystalline trees
    trees = [(90, 980, 320, (80, 230, 255)), (210, 1060, 420, (160, 240, 255)),
             (610, 1000, 380, (255, 90, 200)), (520, 1100, 300, (80, 230, 255)),
             (360, 900, 260, (255, 215, 120))]
    for (tx, ty, th, col) in trees:
        sway = math.sin(t * 0.9 + tx) * 6
        d.polygon([(tx + sway, ty - th), (tx - th * 0.28 + sway, ty),
                   (tx + th * 0.28 + sway, ty)], outline=col, width=4)
        d.line([(tx + sway, ty - th), (tx + sway, ty)], fill=col, width=2)
        # rune dots on the crystal
        for k in range(1, 4):
            ry = ty - th * k / 4.0
            rr = 5 + k
            d.ellipse([tx + sway - rr, ry - rr, tx + sway + rr, ry + rr], fill=col)
        paste_glow(img, GLOW_CYAN if col != (255, 90, 200) else GLOW_MAGENTA,
                   tx + sway, ty - th * 0.6, scale=0.8, alpha=55)
    traveller_front(img, 360, 1240, 420, staff=True, sway=math.sin(t * 1.1) * 3)
    sparkles(ImageDraw.Draw(img), 206, t, 40, (30, 60, 690, 850))
    return img


def shot6(img, t):
    """Climax: portal eclipse bursts open, traveller raises the staff."""
    cx, cy = 360, 560
    pulse = 1.0 + 0.06 * math.sin(t * 2.2)
    # expanding rings
    overlay_alpha(img, lambda dd: [
        dd.ellipse([cx - 300 * pulse, cy - 300 * pulse,
                    cx + 300 * pulse, cy + 300 * pulse],
                   outline=(255, 215, 120, 220), width=8),
        dd.ellipse([cx - 210 * pulse, cy - 210 * pulse,
                    cx + 210 * pulse, cy + 210 * pulse],
                   outline=(80, 230, 255, 200), width=6),
        dd.ellipse([cx - 130, cy - 130, cx + 130, cy + 130],
                   outline=(255, 255, 255, 230), width=5)])
    paste_glow(img, GLOW_ORB, cx, cy, scale=3.0, alpha=170)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 105, cy - 105, cx + 105, cy + 105], fill=(255, 240, 200))
    # rays
    overlay_alpha(img, lambda dd: [
        dd.line([(cx, cy),
                 (cx + 420 * math.cos(math.radians(a + t * 8)),
                  cy + 420 * math.sin(math.radians(a + t * 8)))],
                fill=(255, 215, 120, 60), width=6)
        for a in range(0, 360, 30)])
    d = ImageDraw.Draw(img)
    d.polygon([(0, 1180), (240, 1100), (480, 1160), (720, 1090), (720, H), (0, H)],
              fill=(14, 6, 28))
    traveller_front(img, 360, 1220, 540, staff=True, orb_color=(255, 240, 180),
                    sway=math.sin(t * 1.1) * 3)
    sparkles(ImageDraw.Draw(img), 207, t, 50, (30, 60, 690, 900))
    return img


def shot7(img, t):
    """Bookend: traveller LARGE again, orb in hand, dawn nebula, sun rising."""
    bob = math.sin(t * 1.4) * 6
    sun_y = 700 + bob
    paste_glow(img, GLOW_ORB, 360, sun_y, scale=3.2, alpha=150)
    img.paste(SUN, (360 - 320, int(sun_y - 320)), SUN)
    d = ImageDraw.Draw(img)
    draw_grid(d, 1010, t, col=(255, 150, 90), col2=(255, 90, 200))
    overlay_alpha(img, lambda dd: dd.ellipse([40, 1100, 680, 1270],
                                             fill=(255, 170, 110, 55)))
    traveller_front(img, 360, 1220, 800, staff=True, orb_color=(255, 240, 180),
                    sway=math.sin(t * 1.1) * 5)
    sparkles(ImageDraw.Draw(img), 208, t, 48, (40, 60, 680, 700))
    return img


SHOTS = [shot0, shot1, shot2, shot3, shot4, shot5, shot6, shot7]


def render_frame(i):
    t = i / FPS
    shot = min(7, int(t // SHOT_LEN))
    tl = t - shot * SHOT_LEN
    img = BGS[shot].copy()
    # twinkling star layers (screen blend, cheap oscillation)
    a, b = STARLAYERS[shot]
    mix = 0.5 + 0.5 * math.sin(t * 1.8 + shot)
    layer = Image.blend(a, b, mix)
    img = screen(img, layer)
    img = SHOTS[shot](img, tl)
    # grade: punchy saturation + slight contrast, 80s poster look
    img = ImageEnhance.Color(img).enhance(1.28)
    img = ImageEnhance.Contrast(img).enhance(1.06)
    return img


def main():
    import os
    out_video = sys.argv[1] if len(sys.argv) > 1 else "video.mp4"
    audio = sys.argv[2] if len(sys.argv) > 2 else "audio.wav"
    for i in range(8):
        prep_shot(i)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-",
           "-i", audio,
           "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
           out_video]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        frame = render_frame(i)
        try:
            proc.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
        except BrokenPipeError:
            break
        if i % 120 == 0:
            print(f"frame {i}/{NFRAMES} t={i / FPS:.1f}s", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print("ffmpeg exit:", rc, flush=True)
    if rc != 0:
        sys.exit(rc)
    print("wrote", out_video, flush=True)


if __name__ == "__main__":
    main()
