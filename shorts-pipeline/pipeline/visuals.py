"""Draws every frame of a short with Pillow – cartoon style.

All graphics are generated here (no stock footage, no third-party images),
so there are no image rights to worry about. The mascot "Maßi" (a little
folding ruler) is an original character drawn from simple shapes.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_DIRS = [
    Path("/usr/share/fonts/opentype/inter"),
    Path("/usr/share/fonts/truetype/dejavu"),
]
FONT_FILES = {
    "black": ["Inter-Black.otf", "Inter-ExtraBold.otf", "Inter-Bold.otf", "DejaVuSans-Bold.ttf"],
    "bold": ["Inter-Bold.otf", "DejaVuSans-Bold.ttf"],
    "semi": ["Inter-SemiBold.otf", "DejaVuSans-Bold.ttf"],
}

INK = (36, 30, 52)
WHITE = (255, 255, 255)


@lru_cache(maxsize=128)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    for name in FONT_FILES[weight]:
        for d in FONT_DIRS:
            p = d / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore


def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def back_out(x: float) -> float:
    """Ease with a little overshoot – the 'boing' of cartoon pop-ins."""
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def wrap(draw, text: str, fnt, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_font(draw, text: str, weight: str, size: int, max_w: int):
    """Largest font <= size in which every single word fits into max_w."""
    while size > 30:
        f = font(weight, size)
        if all(draw.textlength(w, font=f) <= max_w for w in text.split()):
            return f
        size -= 6
    return font(weight, size)


def outlined(d, xy, text, fnt, fill, stroke=8):
    d.text(xy, text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=INK)


def centered(d, y, text, fnt, fill, W, stroke=0):
    w = d.textlength(text, font=fnt)
    if stroke:
        outlined(d, ((W - w) / 2, y), text, fnt, fill, stroke)
    else:
        d.text(((W - w) / 2, y), text, font=fnt, fill=fill)


def shadow_rect(d, box, fill, radius=28, off=12, width=7):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0 + off, y0 + off, x1 + off, y1 + off), radius=radius, fill=INK)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=INK, width=width)


class Renderer:
    def __init__(self, vcfg: dict):
        self.W, self.H = vcfg["width"], vcfg["height"]
        self.accent = hex_rgb(vcfg["accent_color"])
        self.second = hex_rgb(vcfg.get("second_color", "#2BB3A3"))
        self.third = hex_rgb(vcfg.get("third_color", "#FF6B4A"))
        self.label = vcfg["ai_label"]
        top, bot = hex_rgb(vcfg["background_top"]), hex_rgb(vcfg["background_bottom"])
        grad = Image.new("RGB", (1, self.H))
        for y in range(self.H):
            k = y / (self.H - 1)
            grad.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)))
        self.bg = grad.resize((self.W, self.H))
        # polka dots
        d = ImageDraw.Draw(self.bg, "RGBA")
        for row, y in enumerate(range(0, self.H, 90)):
            for x in range(-45 if row % 2 else 0, self.W, 90):
                d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(*INK, 14))

    # ---------------------------------------------------------------- frame
    def frame(self, t: float, total: float, seg: dict, seg_t: float,
              seg_len: float, caption: str, is_last: bool,
              mouth: float = 0.0) -> Image.Image:
        img = self.bg.copy()
        d = ImageDraw.Draw(img, "RGBA")
        W, H = self.W, self.H

        k = back_out(seg_t / 0.5)
        vis = seg.get("visual", {"type": "big", "headline": ""})
        getattr(self, f"_v_{vis.get('type', 'big')}", self._v_big)(
            d, vis, k, seg_t / max(seg_len, 0.01))

        # caption: white comic text with thick ink outline
        if caption:
            f = fit_font(d, caption, "black", 80, W - 160)
            y = H * 0.635
            for line in wrap(d, caption, f, W - 160):
                centered(d, y, line, f, WHITE, W, stroke=7)
                y += f.size * 1.25

        self._mascot(d, t, mouth)

        if is_last:
            fq = font("bold", 42)
            for i, line in enumerate(("Quellen in der", "Beschreibung")):
                outlined(d, (W - 80 - d.textlength(line, font=fq), H * 0.86 + i * 52),
                         line, fq, self.accent, 5)

        # AI disclosure – visible for the whole video
        f = font("bold", 34)
        tw = d.textlength(self.label, font=f)
        shadow_rect(d, (48, 66, 48 + tw + 48, 128), WHITE, radius=30, off=6, width=4)
        d.text((72, 76), self.label, font=f, fill=INK)

        # progress bar
        d.rectangle((0, H - 22, W, H), fill=INK)
        d.rectangle((0, H - 16, W * clamp(t / total), H), fill=self.accent)
        return img

    # -------------------------------------------------------------- mascot
    def _mascot(self, d, t: float, mouth: float):
        """'Maßi', a folding ruler with eyes. Bobs, blinks, talks."""
        H = self.H
        bob = math.sin(t * 2.4) * 10
        tilt = math.sin(t * 1.3) * 4
        x0, y0 = 90, H * 0.80 + bob
        bw, bh = 230, 300
        for lx in (x0 + 60, x0 + 150):  # legs
            d.rounded_rectangle((lx, y0 + bh - 20, lx + 26, y0 + bh + 40), radius=10, fill=INK)
        shadow_rect(d, (x0, y0, x0 + bw, y0 + bh), self.accent, radius=36, off=10, width=7)
        for i in range(9):  # ruler ticks
            ty = y0 + 30 + i * 28
            d.line((x0 + 7, ty, x0 + (42 if i % 2 == 0 else 26), ty), fill=INK, width=5)
        d.ellipse((x0 + bw - 40, y0 + 22, x0 + bw - 18, y0 + 44), fill=INK)  # rivet
        blink = (t % 3.7) < 0.12
        for ex in (x0 + 85, x0 + 160):
            ey = y0 + 100 + tilt
            if blink:
                d.line((ex - 26, ey, ex + 26, ey), fill=INK, width=7)
            else:
                d.ellipse((ex - 30, ey - 36, ex + 30, ey + 36), fill=WHITE, outline=INK, width=6)
                px = ex + 6 + math.sin(t * 0.8) * 6
                d.ellipse((px - 13, ey - 8, px + 13, ey + 20), fill=INK)
                d.ellipse((px - 4, ey - 2, px + 3, ey + 5), fill=WHITE)
        for cx in (x0 + 55, x0 + 190):  # cheeks
            d.ellipse((cx - 18, y0 + 160, cx + 18, y0 + 180), fill=(*self.third, 120))
        mx, my = x0 + 122, y0 + 205 + tilt  # mouth opens with the voice
        open_h = 6 + 46 * clamp(mouth)
        if open_h < 10:
            d.arc((mx - 34, my - 24, mx + 34, my + 14), start=20, end=160, fill=INK, width=7)
        else:
            d.rounded_rectangle((mx - 32, my - open_h / 2, mx + 32, my + open_h / 2),
                                radius=int(min(30, open_h / 2)), fill=INK)
            d.ellipse((mx - 16, my + open_h / 2 - 16, mx + 16, my + open_h / 2 - 2),
                      fill=self.third)

    # ------------------------------------------------------------- visuals
    def _v_big(self, d, v, k, p):
        W, H = self.W, self.H
        y0 = H * 0.20 + (1 - k) * 160
        f = fit_font(d, v.get("headline", ""), "black", v.get("size", 190), W - 160)
        lines = wrap(d, v.get("headline", ""), f, W - 160)
        for i, line in enumerate(lines):
            centered(d, y0 + i * f.size * 1.12, line, f, self.accent, W, stroke=12)
        if v.get("sub"):
            fs = fit_font(d, v["sub"], "bold", 54, W - 220)
            sub_lines = wrap(d, v["sub"], fs, W - 220)
            yy = y0 + len(lines) * f.size * 1.12 + 40
            bw = max(d.textlength(s, font=fs) for s in sub_lines) + 70
            bh = len(sub_lines) * fs.size * 1.3 + 36
            shadow_rect(d, ((W - bw) / 2, yy, (W + bw) / 2, yy + bh), WHITE,
                        radius=26, off=10, width=6)
            for i, line in enumerate(sub_lines):
                centered(d, yy + 18 + i * fs.size * 1.3, line, fs, INK, W)

    def _v_paper(self, d, v, k, p):
        """A0 -> A4: sheet that keeps getting halved."""
        W, H = self.W, self.H
        bw = 560 * (0.7 + 0.3 * k)
        bh = bw * math.sqrt(2)
        x0, y0 = (W - bw) / 2, H * 0.11
        d.rectangle((x0 + 14, y0 + 14, x0 + bw + 14, y0 + bh + 14), fill=INK)
        d.rectangle((x0, y0, x0 + bw, y0 + bh), fill=WHITE, outline=INK, width=8)
        steps = v.get("steps", 4)
        shown = max(v.get("from", 0), min(steps, int(p * (steps + 1))))
        colors = [self.second, self.accent, self.third, (140, 120, 230)]
        x, y, w, h = x0, y0, bw, bh
        f = font("black", 46)
        for i in range(shown):
            if h >= w:
                part = (x, y + h / 2, x + w, y + h)
                y, h = y + h / 2, h / 2
            else:
                part = (x + w / 2, y, x + w, y + h)
                x, w = x + w / 2, w / 2
            d.rectangle(part, fill=colors[i % 4], outline=INK, width=8)
            outlined(d, (part[0] + 16, part[1] + 10), f"A{i + 1}", f, WHITE, 4)
        outlined(d, (x0 + 18, y0 + 12), "A0", f, INK, 0)
        if v.get("label"):
            centered(d, y0 + bh + 40, v["label"], font("black", 56), WHITE, W, stroke=5)

    def _v_grid(self, d, v, k, p):
        """Boxes popping into a container one by one."""
        W, H = self.W, self.H
        cols, rows = v.get("cols", 3), v.get("rows", 11)
        cell = min((W - 300) / cols, (H * 0.42) / (rows * 1.5))
        gw, gh = cell * cols, cell * rows * 1.5
        x0, y0 = (W - gw) / 2, H * 0.1
        shadow_rect(d, (x0 - 16, y0 - 16, x0 + gw + 16, y0 + gh + 16), WHITE, radius=10)
        n = int(min(1.0, p * 1.4) * cols * rows)
        for i in range(n):
            r, c = divmod(i, cols)
            cx, cy = x0 + c * cell, y0 + r * cell * 1.5
            d.rounded_rectangle((cx + 5, cy + 5, cx + cell - 5, cy + cell * 1.5 - 5),
                                radius=8, fill=self.accent, outline=INK, width=4)
        centered(d, y0 + gh + 30, f"{n}", font("black", 100), self.accent, W, stroke=10)
        if v.get("label"):
            centered(d, y0 + gh + 150, v["label"], font("black", 52), WHITE, W, stroke=5)

    def _v_card(self, d, v, k, p):
        """A to-scale card with a dimension line."""
        W, H = self.W, self.H
        wmm, hmm = v.get("w_mm", 85.6), v.get("h_mm", 53.98)
        bw = 740 * (0.6 + 0.4 * k)
        bh = bw * hmm / wmm
        x0, y0 = (W - bw) / 2, H * 0.17 + (1 - k) * 80
        shadow_rect(d, (x0, y0, x0 + bw, y0 + bh), self.second, radius=36, off=14, width=8)
        d.rounded_rectangle((x0 + 60, y0 + 80, x0 + 180, y0 + 170), radius=14,
                            fill=self.accent, outline=INK, width=6)
        for i in range(3):
            yy = y0 + bh - 120 + i * 32
            d.rounded_rectangle((x0 + 60, yy, x0 + 60 + (380 - i * 90) * bw / 740, yy + 16),
                                radius=8, fill=(*WHITE, 200))
        ly = y0 + bh + 60
        d.line((x0, ly, x0 + bw, ly), fill=INK, width=6)
        d.line((x0, ly - 18, x0, ly + 18), fill=INK, width=6)
        d.line((x0 + bw, ly - 18, x0 + bw, ly + 18), fill=INK, width=6)
        dims = v.get("dims") or f"{v.get('w_label', f'{wmm} mm')}  ×  {v.get('h_label', f'{hmm} mm')}"
        centered(d, ly + 26, dims, font("black", 54), WHITE, W, stroke=6)
        if v.get("label"):
            centered(d, ly + 116, v["label"], font("black", 52), self.accent, W, stroke=5)

    def _v_wreath(self, d, v, k, p):
        """Wheel/wreath with candles that light up one after another."""
        W, H = self.W, self.H
        n = v.get("candles", 23)
        big = set(v.get("big", []))           # indices of the large candles
        lit = v.get("lit_from", 0) + int(clamp(p * 1.3) * (n - v.get("lit_from", 0)))
        cx, cy, R = W / 2, H * 0.30, 330 * (0.75 + 0.25 * k)
        # wheel: rim + spokes (+ optional greenery)
        green = v.get("green", False)
        rim = (70, 150, 90) if green else (150, 100, 60)
        d.ellipse((cx - R + 12, cy - R * 0.55 + 12, cx + R + 12, cy + R * 0.55 + 12), fill=INK)
        d.ellipse((cx - R, cy - R * 0.55, cx + R, cy + R * 0.55), fill=rim, outline=INK, width=8)
        d.ellipse((cx - R + 55, cy - R * 0.55 + 38, cx + R - 55, cy + R * 0.55 - 38),
                  fill=self.bg.getpixel((int(cx), int(cy))), outline=INK, width=6)
        if not green:
            for a in range(0, 180, 30):
                r = math.radians(a)
                d.line((cx - math.cos(r) * (R - 55), cy - math.sin(r) * (R * 0.55 - 38),
                        cx + math.cos(r) * (R - 55), cy + math.sin(r) * (R * 0.55 - 38)),
                       fill=INK, width=8)
            d.ellipse((cx - 30, cy - 20, cx + 30, cy + 20), fill=rim, outline=INK, width=6)
        # candles, drawn back-to-front
        pos = []
        for i in range(n):
            ang = math.pi / 2 + 2 * math.pi * i / n
            pos.append((math.sin(ang) * 1, i, cx + math.cos(ang) * (R - 28),
                        cy + math.sin(ang) * (R * 0.55 - 20)))
        for _, i, x, y in sorted(pos):
            is_big = i in big
            w, h = (26, 120) if is_big else (16, 75)
            col = WHITE if (is_big or not v.get("colors")) else self.third
            if v.get("colors") is False:
                col = WHITE
            d.rounded_rectangle((x - w / 2, y - h, x + w / 2, y), radius=6, fill=col,
                                outline=INK, width=4)
            if i < lit:
                fl = 1 + 0.15 * math.sin(p * 40 + i)
                d.ellipse((x - 9 * fl, y - h - 34 * fl, x + 9 * fl, y - h - 2),
                          fill=self.accent, outline=INK, width=3)
        if v.get("label"):
            centered(d, cy + R * 0.55 + 50, v["label"], font("black", 56), WHITE, W, stroke=5)

    def _v_timeline(self, d, v, k, p):
        """Vertical timeline; the active event pops."""
        W, H = self.W, self.H
        ev = v.get("events", [])
        act = v.get("active", len(ev) - 1)
        x = W * 0.17
        top = H * 0.14
        step = min(300, (H * 0.42) / max(len(ev) - 1, 1))
        d.line((x, top, x, top + step * (len(ev) - 1)), fill=INK, width=10)
        for i, (year, text) in enumerate(ev):
            y = top + i * step
            on = i == act
            r = (48 if on else 32) * (k if on else 1)
            d.ellipse((x - r, y - r, x + r, y + r), fill=self.accent if on else WHITE,
                      outline=INK, width=6)
            fy = font("black", 100 if on else 76)
            outlined(d, (x + 80, y - fy.size * 0.95), year, fy,
                     self.accent if on else WHITE, 8 if on else 6)
            fx = fit_font(d, text, "bold", 52, int(W - x - 140))
            for j, line in enumerate(wrap(d, text, fx, int(W - x - 140))):
                d.text((x + 84, y + 22 + j * fx.size * 1.2), line, font=fx, fill=INK)
