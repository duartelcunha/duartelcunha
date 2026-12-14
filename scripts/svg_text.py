"""Deterministic SVG vector text path rendering from self-hosted variable fonts."""

from __future__ import annotations

import re
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

LOCAL_FONTS_DIR = Path(__file__).resolve().parents[1] / "fonts"
SCHIBSTED_PATH = LOCAL_FONTS_DIR / "SchibstedGrotesk-Variable.ttf"
JBMONO_PATH = LOCAL_FONTS_DIR / "JetBrainsMono-Variable.ttf"

_NUM_RE = re.compile(r"-?\d+\.\d+")


def _round_svg_path(d: str) -> str:
    def _fmt(match: re.Match[str]) -> str:
        val = round(float(match.group(0)), 2)
        if abs(val) < 0.005:
            return "0"
        return f"{val:.2f}".rstrip("0").rstrip(".")

    return _NUM_RE.sub(_fmt, d)


def _load_font(path: Path, axes: dict[str, float] | None = None) -> TTFont:
    font = TTFont(str(path))
    if axes and "fvar" in font:
        supported = {a.axisTag: (a.minValue, a.maxValue) for a in font["fvar"].axes}
        clamped = {
            tag: max(lo, min(hi, float(val)))
            for tag, val in axes.items()
            if tag in supported
            for lo, hi in [supported[tag]]
        }
        if clamped:
            font = instantiateVariableFont(font, clamped)
    return font


class FontRegistry:
    """Caches instantiated TTFont objects for deterministic SVG <path> conversion."""

    def __init__(self) -> None:
        self._fonts: dict[str, TTFont] = {}
        self._load_all()

    def _load_all(self) -> None:
        if not SCHIBSTED_PATH.exists():
            raise FileNotFoundError(f"Missing required display font: {SCHIBSTED_PATH}")
        if not JBMONO_PATH.exists():
            raise FileNotFoundError(f"Missing required mono font: {JBMONO_PATH}")

        self._fonts["schibsted_bold"] = _load_font(SCHIBSTED_PATH, {"wght": 700})
        self._fonts["schibsted_med"] = _load_font(SCHIBSTED_PATH, {"wght": 500})
        self._fonts["schibsted_reg"] = _load_font(SCHIBSTED_PATH, {"wght": 400})
        self._fonts["jbmono_med"] = _load_font(JBMONO_PATH, {"wght": 500})
        self._fonts["jbmono_reg"] = _load_font(JBMONO_PATH, {"wght": 400})

    def _kern_lookup(self, font: TTFont, left_glyph: str, right_glyph: str) -> float:
        if "kern" not in font:
            return 0.0
        for subtable in font["kern"].kernTables:
            if hasattr(subtable, "kernTable"):
                val = subtable.kernTable.get((left_glyph, right_glyph))
                if val:
                    return float(val)
        return 0.0

    def measure_path_width(
        self, text: str, font_key: str, size: float, tracking: float = 0.0, scale_x: float = 1.0
    ) -> float:
        font = self._fonts[font_key]
        upm = float(font["head"].unitsPerEm)
        scale = (size / upm) * scale_x
        cmap = font.getBestCmap() or {}
        hmtx = font["hmtx"].metrics
        cursor = 0.0
        prev_glyph: str | None = None
        for idx, ch in enumerate(text):
            gname = cmap.get(ord(ch)) or ".notdef"
            if prev_glyph is not None:
                cursor += self._kern_lookup(font, prev_glyph, gname) * scale
            adv, _ = hmtx.get(gname, (upm * 0.5, 0))
            cursor += adv * scale
            if idx < len(text) - 1:
                cursor += tracking
            prev_glyph = gname
        return round(cursor, 2)

    def render_text_path(
        self,
        text: str,
        font_key: str,
        size: float,
        x: float,
        y: float,
        tracking: float = 0.0,
        align: str = "left",
        scale_x: float = 1.0,
    ) -> tuple[str, float]:
        """Convert text string into a single deterministic SVG path `d` string."""
        font = self._fonts[font_key]
        upm = float(font["head"].unitsPerEm)
        scale_y = size / upm
        scale_h = scale_y * scale_x
        cmap = font.getBestCmap() or {}
        hmtx = font["hmtx"].metrics
        glyph_set = font.getGlyphSet()

        total_w = self.measure_path_width(text, font_key, size, tracking, scale_x=scale_x)
        if align == "right":
            cursor_x = x - total_w
        elif align == "center":
            cursor_x = x - total_w / 2.0
        else:
            cursor_x = x

        svg_pen = SVGPathPen(glyph_set)
        prev_glyph: str | None = None
        for idx, ch in enumerate(text):
            gname = cmap.get(ord(ch))
            if gname is None:
                gname = ".notdef"
            if prev_glyph is not None:
                cursor_x += self._kern_lookup(font, prev_glyph, gname) * scale_h
            if gname in glyph_set and not ch.isspace():
                t_pen = TransformPen(svg_pen, (scale_h, 0, 0, -scale_y, cursor_x, y))
                glyph_set[gname].draw(t_pen)
            adv, _ = hmtx.get(gname, (upm * 0.5, 0))
            cursor_x += adv * scale_h
            if idx < len(text) - 1:
                cursor_x += tracking
            prev_glyph = gname

        d = _round_svg_path(svg_pen.getCommands())
        return d, total_w


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
