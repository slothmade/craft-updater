"""Draws every frame of a short with Pillow.

All graphics are generated here (no stock footage, no third-party images),
so there are no image rights to worry about.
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
    "bold": ["Inter-Bold.otf", "DejaVuSans-Bold.ttf"],
    "semi": ["Inter-SemiBold.otf", "DejaVuSans-Bold.ttf"],
    "regular": ["Inter-Regular.otf", "DejaVuSans.ttf"],
}


@lru_cache(maxsize=64)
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


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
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


def centered(draw, y, text, fnt, fill, W):
    w = draw.textlength(text, font=fnt)
    draw.text(((W - w) / 2, y), text, font=fnt, fill=fill)


class Renderer:
    def __init__(self, vcfg: dict):
        self.W, self.H = vcfg["width"], vcfg["height"]
        self.accent = hex_rgb(vcfg["accent_color"])
        self.label = vcfg["ai_label"]
        top, bot = hex_rgb(vcfg["background_top"]), hex_rgb(vcfg["background_bottom"])
        grad = Image.new("RGB", (1, self.H))
        for y in range(self.H):
            k = y / (self.H - 1)
            grad.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)))
        self.bg = grad.resize((self.W, self.H))

    # ---------------------------------------------------------------- frame
    def frame(self, t: float, total: float, seg: dict, seg_t: float,
              seg_len: float, caption: str, is_last: bool) -> Image.Image:
        img = self.bg.copy()
        d = ImageDraw.Draw(img, "RGBA")
        W, H = self.W, self.H

        # slow drifting glow
        cx = W * (0.5 + 0.25 * math.sin(t * 0.35))
        cy = H * (0.38 + 0.05 * math.cos(t * 0.27))
        for r, a in ((520, 10), (380, 14), (240, 18)):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*self.accent, a))

        # visual of the current segment
        k = ease(seg_t / 0.45)
        vis = seg.get("visual", {"type": "big", "headline": ""})
        getattr(self, f"_v_{vis.get('type', 'big')}", self._v_big)(
            d, vis, k, seg_t / max(seg_len, 0.01))

        # caption
        if caption:
            f = fit_font(d, caption, "bold", 74, W - 160)
            lines = wrap(d, caption, f, W - 160)
            y = H * 0.70
            for line in lines:
                w = d.textlength(line, font=f)
                x = (W - w) / 2
                d.rounded_rectangle((x - 22, y - 8, x + w + 22, y + f.size * 1.24),
                                    radius=18, fill=(0, 0, 0, 150))
                d.text((x, y), line, font=f, fill=(255, 255, 255))
                y += f.size * 1.46

        if is_last:
            centered(d, H * 0.88, "Quellen in der Beschreibung",
                     font("semi", 40), (*self.accent, 230), W)

        # AI disclosure – visible for the whole video
        f = font("semi", 34)
        tw = d.textlength(self.label, font=f)
        d.rounded_rectangle((48, 70, 48 + tw + 44, 130), radius=30,
                            fill=(0, 0, 0, 170), outline=(*self.accent, 200), width=2)
        d.text((70, 79), self.label, font=f, fill=(255, 255, 255))

        # progress bar
        d.rectangle((0, H - 14, W * min(t / total, 1.0), H), fill=(*self.accent, 255))
        return img

    # ------------------------------------------------------------- visuals
    def _v_big(self, d, v, k, p):
        W, H = self.W, self.H
        a = int(255 * k)
        y0 = H * 0.24 + (1 - k) * 60
        f = fit_font(d, v.get("headline", ""), "bold", v.get("size", 190), W - 140)
        lines = wrap(d, v.get("headline", ""), f, W - 140)
        for i, line in enumerate(lines):
            centered(d, y0 + i * f.size * 1.08, line, f, (*self.accent, a), W)
        if v.get("sub"):
            fs = font("regular", 56)
            yy = y0 + len(lines) * f.size * 1.08 + 30
            for i, line in enumerate(wrap(d, v["sub"], fs, W - 180)):
                centered(d, yy + i * 70, line, fs, (235, 235, 240, a), W)

    def _v_paper(self, d, v, k, p):
        """A0 -> A4: rectangle that keeps getting halved."""
        W, H = self.W, self.H
        bw = 640
        bh = bw * math.sqrt(2)
        x0, y0 = (W - bw) / 2, H * 0.12
        a = int(255 * k)
        d.rectangle((x0, y0, x0 + bw, y0 + bh), outline=(255, 255, 255, a), width=5)
        steps = v.get("steps", 4)
        shown = max(v.get("from", 0), min(steps, int(p * (steps + 1))))
        x, y, w, h = x0, y0, bw, bh
        f = font("bold", 46)
        for i in range(shown):
            if h >= w:  # cut horizontally
                d.line((x, y + h / 2, x + w, y + h / 2), fill=(*self.accent, a), width=5)
                d.text((x + 18, y + h / 2 + 12), f"A{i + 1}", font=f, fill=(*self.accent, a))
                y, h = y + h / 2, h / 2
            else:
                d.line((x + w / 2, y, x + w / 2, y + h), fill=(*self.accent, a), width=5)
                d.text((x + w / 2 + 14, y + 12), f"A{i + 1}", font=f, fill=(*self.accent, a))
                x, w = x + w / 2, w / 2
        d.text((x0 + 18, y0 + 12), "A0", font=f, fill=(255, 255, 255, a))
        if v.get("label"):
            centered(d, y0 + bh + 30, v["label"], font("semi", 52), (235, 235, 240, a), W)

    def _v_grid(self, d, v, k, p):
        """Boxes filling a container one by one (e.g. pallets in a trailer)."""
        W, H = self.W, self.H
        cols, rows = v.get("cols", 3), v.get("rows", 11)
        cell = min((W - 300) / cols, (H * 0.52) / rows)
        gw, gh = cell * cols, cell * rows * 1.5
        x0, y0 = (W - gw) / 2, H * 0.1
        a = int(255 * k)
        d.rectangle((x0 - 14, y0 - 14, x0 + gw + 14, y0 + gh + 14),
                    outline=(255, 255, 255, a), width=5)
        n = int(min(1.0, p * 1.4) * cols * rows)
        for i in range(n):
            r, c = divmod(i, cols)
            cx, cy = x0 + c * cell, y0 + r * cell * 1.5
            d.rectangle((cx + 5, cy + 5, cx + cell - 5, cy + cell * 1.5 - 5),
                        fill=(*self.accent, 210))
        centered(d, y0 + gh + 30, f"{n}", font("bold", 90), (255, 255, 255, a), W)
        if v.get("label"):
            centered(d, y0 + gh + 130, v["label"], font("semi", 46), (235, 235, 240, a), W)

    def _v_card(self, d, v, k, p):
        """A to-scale card with dimension lines."""
        W, H = self.W, self.H
        wmm, hmm = v.get("w_mm", 85.6), v.get("h_mm", 53.98)
        bw = 760
        bh = bw * hmm / wmm
        x0, y0 = (W - bw) / 2, H * 0.22 + (1 - k) * 50
        a = int(255 * k)
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=34,
                            fill=(*self.accent, int(a * 0.9)))
        d.rounded_rectangle((x0 + 60, y0 + 90, x0 + 170, y0 + 170), radius=12,
                            fill=(255, 255, 255, int(a * 0.7)))
        f = font("semi", 46)
        # width dimension line below the card
        ly = y0 + bh + 40
        d.line((x0, ly, x0 + bw, ly), fill=(255, 255, 255, a), width=3)
        d.line((x0, ly - 14, x0, ly + 14), fill=(255, 255, 255, a), width=3)
        d.line((x0 + bw, ly - 14, x0 + bw, ly + 14), fill=(255, 255, 255, a), width=3)
        dims = v.get("dims") or f"{v.get('w_label', f'{wmm} mm')}  ×  {v.get('h_label', f'{hmm} mm')}"
        centered(d, ly + 22, dims, f, (255, 255, 255, a), W)
        if v.get("label"):
            centered(d, ly + 110, v["label"], font("semi", 50), (235, 235, 240, a), W)
