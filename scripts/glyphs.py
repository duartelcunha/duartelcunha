"""Studio-grade single-color geometric vector glyphs built on one shared 24u (64x64) construction grid.

All 11 approved v12 project marks share:
- Coordinate space: 64x64 (rendered at 40x40 via scale(0.625) on 288x88 cards)
- Live optical area: [8..56] (48x48), optically centered at (32, 32)
- Round caps/joins, exact trimmed joins, subtle tonal fills, visible frame-0 base strokes,
  and one-time staggered stroke-draw highlight paths.
"""

from __future__ import annotations

import math
from typing import Callable


def _fmt(val: float) -> str:
    rounded = round(val, 2)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:.2f}".rstrip("0").rstrip(".")


def _rounded_rect_path(x: float, y: float, w: float, h: float, r: float) -> str:
    r = min(r, w / 2.0, h / 2.0)
    x2, y2 = x + w, y + h
    return (
        f"M {_fmt(x + r)} {_fmt(y)} "
        f"H {_fmt(x2 - r)} "
        f"A {_fmt(r)} {_fmt(r)} 0 0 1 {_fmt(x2)} {_fmt(y + r)} "
        f"V {_fmt(y2 - r)} "
        f"A {_fmt(r)} {_fmt(r)} 0 0 1 {_fmt(x2 - r)} {_fmt(y2)} "
        f"H {_fmt(x + r)} "
        f"A {_fmt(r)} {_fmt(r)} 0 0 1 {_fmt(x)} {_fmt(y2 - r)} "
        f"V {_fmt(y + r)} "
        f"A {_fmt(r)} {_fmt(r)} 0 0 1 {_fmt(x + r)} {_fmt(y)} Z"
    )


def _trimmed_line(x1: float, y1: float, x2: float, y2: float, trim_start: float, trim_end: float) -> str:
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    return (
        f"M {_fmt(x1 + ux * trim_start)} {_fmt(y1 + uy * trim_start)} "
        f"L {_fmt(x2 - ux * trim_end)} {_fmt(y2 - uy * trim_end)}"
    )


def _circle_path(cx: float, cy: float, r: float) -> str:
    return (
        f"M {_fmt(cx)} {_fmt(cy - r)} "
        f"A {_fmt(r)} {_fmt(r)} 0 1 1 {_fmt(cx - 0.01)} {_fmt(cy - r)} Z"
    )


def _compose_animated_glyph(
    stroke: str,
    fills: list[str],
    stroke_paths: list[str],
    *,
    stroke_width: float = 2.6,
    stagger_ms: int = 100,
) -> str:
    """Wrap tonal fills + visible frame-0 base strokes + staggered one-time stroke draw."""
    base = (
        f'<g fill="none" stroke="{stroke}" stroke-width="{_fmt(stroke_width)}" '
        f'stroke-opacity="0.88" stroke-linecap="round" stroke-linejoin="round">'
        + "".join(f'<path d="{d}"/>' for d in stroke_paths)
        + "</g>"
    )
    draw = (
        f'<g fill="none" stroke="{stroke}" stroke-width="{_fmt(stroke_width + 0.1)}" '
        f'stroke-linecap="round" stroke-linejoin="round">'
        + "".join(
            f'<path d="{d}" pathLength="1" class="glyph-draw" style="animation-delay:{idx * stagger_ms}ms"/>'
            for idx, d in enumerate(stroke_paths)
        )
        + "</g>"
    )
    return "\n".join([*fills, base, draw])


def racks_glyph(stroke: str, *, mode: str = "dark") -> str:
    """1. Racks: 3 ascending pill bars (measured 104:124:144 ratio)."""
    op = "0.14" if mode == "dark" else "0.10"
    bars = [
        _rounded_rect_path(15.0, 10.5, 34.0, 9.5, 4.75),
        _rounded_rect_path(11.5, 27.25, 41.0, 9.5, 4.75),
        _rounded_rect_path(8.0, 44.0, 48.0, 9.5, 4.75),
    ]
    fills = [f'<path d="{d}" fill="{stroke}" fill-opacity="{op}" stroke="none"/>' for d in bars]
    return _compose_animated_glyph(stroke, fills, bars, stroke_width=2.6, stagger_ms=110)


def simplecad_glyph(stroke: str, *, mode: str = "dark") -> str:
    """2. SimpleCAD (Concept A): Architectural drafting corner + exact quarter-circle door swing."""
    op = "0.11" if mode == "dark" else "0.08"
    fills = [f'<path d="M 24 25 A 24 24 0 0 1 48 49 H 24 Z" fill="{stroke}" fill-opacity="{op}" stroke="none"/>']
    paths = [
        "M 52 13 H 12 V 49 H 24 V 25",
        "M 24 25 A 24 24 0 0 1 48 49",
        "M 48 49 H 53",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.6, stagger_ms=110)


def agents_glyph(stroke: str, *, mode: str = "dark") -> str:
    """3. Multi-Agent Workspace (Concept B refined): Optically centered 2-lane relay matching Racks mass."""
    op = "0.20" if mode == "dark" else "0.14"
    r_solid = 6.8
    r_hollow = 6.8
    n1x, n1y = 44.0, 18.0
    n2x, n2y = 20.0, 46.0
    fills = [
        f'<circle cx="{_fmt(n1x)}" cy="{_fmt(n1y)}" r="{_fmt(r_solid)}" fill="{stroke}" stroke="none"/>',
        f'<circle cx="{_fmt(n2x)}" cy="{_fmt(n2y)}" r="{_fmt(r_hollow)}" fill="{stroke}" fill-opacity="{op}" stroke="none"/>',
    ]
    paths = [
        f"M 10 {_fmt(n1y)} H {_fmt(n1x - r_solid + 1.0)}",
        _trimmed_line(n1x, n1y, n2x, n2y, r_solid - 0.6, r_hollow),
        _circle_path(n2x, n2y, r_hollow),
        f"M {_fmt(n2x + r_hollow)} {_fmt(n2y)} H 54",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.8, stagger_ms=90)


def writing_glyph(stroke: str, *, mode: str = "dark") -> str:
    """4. Offline Writing Engine (Concept C): Connected folded geometric chisel nib."""
    op = "0.12" if mode == "dark" else "0.09"
    fills = [
        f'<path d="M 13 50 L 24 14 H 51 L 40 36 Z" fill="{stroke}" fill-opacity="{op}" stroke="none"/>',
        f'<circle cx="37.5" cy="25.5" r="3.0" fill="{stroke}" stroke="none"/>',
    ]
    paths = [
        "M 13 50 L 24 14 H 51 L 40 36 L 13 50 Z",
        "M 13 50 L 35 28",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.6, stagger_ms=130)


def mobile_glyph(stroke: str, *, mode: str = "dark") -> str:
    """5. Local Mobile Assistant (Concept A): Sealed Core inside user-gated open contour."""
    op = "0.11" if mode == "dark" else "0.08"
    contour = (
        "M 52 24 V 18 A 8 8 0 0 0 44 10 H 20 A 8 8 0 0 0 12 18 "
        "V 46 A 8 8 0 0 0 20 54 H 44 A 8 8 0 0 0 52 46 V 40"
    )
    fills = [
        f'<circle cx="32" cy="32" r="13.5" fill="{stroke}" fill-opacity="{op}" stroke="none"/>',
        f'<circle cx="32" cy="32" r="6.8" fill="{stroke}" stroke="none"/>',
    ]
    return _compose_animated_glyph(stroke, fills, [contour], stroke_width=2.7, stagger_ms=100)


def mapper_glyph(stroke: str, *, mode: str = "dark") -> str:
    """6. Codebase Mapper (Concept A): Orthogonal AST fork with unified rounded elbows."""
    op1 = "0.12" if mode == "dark" else "0.09"
    op2 = "0.24" if mode == "dark" else "0.16"
    leaf_top = _rounded_rect_path(39.0, 20.5, 13.0, 10.0, 3.0)
    leaf_bot = _rounded_rect_path(39.0, 41.5, 13.0, 10.0, 3.0)
    fills = [
        f'<path d="{leaf_top}" fill="{stroke}" fill-opacity="{op1}" stroke="none"/>',
        f'<path d="{leaf_bot}" fill="{stroke}" fill-opacity="{op2}" stroke="none"/>',
        f'<circle cx="17" cy="14.5" r="4.8" fill="{stroke}" stroke="none"/>',
    ]
    paths = [
        "M 17 19 V 42.5 A 4 4 0 0 0 21 46.5 H 39",
        "M 17 25.5 H 39",
        leaf_top,
        leaf_bot,
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.6, stagger_ms=85)


def writing3d_glyph(stroke: str, *, mode: str = "dark") -> str:
    """7. 3D Writing Environment (Concept B): Open perspective book with lifted turning folio."""
    op1 = "0.07" if mode == "dark" else "0.05"
    op2 = "0.10" if mode == "dark" else "0.07"
    op3 = "0.18" if mode == "dark" else "0.12"
    fills = [
        f'<path d="M 32 25 L 11 19 V 44 L 32 50 Z" fill="{stroke}" fill-opacity="{op1}" stroke="none"/>',
        f'<path d="M 32 25 L 53 19 V 44 L 32 50 Z" fill="{stroke}" fill-opacity="{op2}" stroke="none"/>',
        f'<path d="M 32 25 Q 39 14 46 11 V 36 Q 39 39 32 50 Z" fill="{stroke}" fill-opacity="{op3}" stroke="none"/>',
    ]
    paths = [
        "M 32 25 L 11 19 V 44 L 32 50 V 25",
        "M 46 21 L 53 19 V 44 L 32 50",
        "M 32 25 Q 39 14 46 11 V 36 Q 39 39 32 50",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.5, stagger_ms=110)


def copilot_glyph(stroke: str, *, mode: str = "dark") -> str:
    """8. Audio-Vision Copilot (Concept B): Vision aperture arcs framing a centered live waveform."""
    op = "0.09" if mode == "dark" else "0.07"
    fills = [f'<path d="M 10 32 Q 32 10 54 32 Q 32 54 10 32 Z" fill="{stroke}" fill-opacity="{op}" stroke="none"/>']
    paths = [
        "M 10 27 Q 32 8 54 27",
        "M 10 37 Q 32 56 54 37",
        "M 15 32 H 23 L 27.5 22 L 32 42 L 36.5 26 L 40 32 H 49",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.6, stagger_ms=105)


def ops_glyph(stroke: str, *, mode: str = "dark") -> str:
    """9. Local Ops Workspace (Concept C): Left alignment spine anchoring three stepped queue ledges."""
    fills = [
        f'<circle cx="51" cy="18" r="4.0" fill="{stroke}" stroke="none"/>',
        f'<circle cx="41" cy="32" r="4.0" fill="{stroke}" stroke="none"/>',
        f'<circle cx="31" cy="46" r="4.0" fill="{stroke}" stroke="none"/>',
    ]
    paths = [
        "M 13 13 V 51",
        "M 13 18 H 51",
        "M 13 32 H 41",
        "M 13 46 H 31",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.7, stagger_ms=85)


def portfolio_glyph(stroke: str, *, mode: str = "dark") -> str:
    """10. Interactive Portfolio (Concept A): Gallery frame cradling a suspended pendulum arc & sphere."""
    op = "0.08" if mode == "dark" else "0.06"
    frame = _rounded_rect_path(10.0, 10.0, 44.0, 44.0, 6.0)
    fills = [
        f'<path d="{frame}" fill="{stroke}" fill-opacity="{op}" stroke="none"/>',
        f'<circle cx="32" cy="36" r="5.6" fill="{stroke}" stroke="none"/>',
    ]
    paths = [
        frame,
        "M 32 10 V 31",
        "M 18 35 A 16 16 0 0 0 46 35",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.6, stagger_ms=110)


def harness_glyph(stroke: str, *, mode: str = "dark") -> str:
    """11. Verification Harness (Concept A): Twin vertical exit-gate rails bridged by a bold pass mark."""
    op = "0.08" if mode == "dark" else "0.06"
    fills = [f'<rect x="14" y="13" width="36" height="38" fill="{stroke}" fill-opacity="{op}" stroke="none"/>']
    paths = [
        "M 14 12 V 52",
        "M 50 12 V 52",
        "M 22 33 L 29 40 L 43 24",
    ]
    return _compose_animated_glyph(stroke, fills, paths, stroke_width=2.7, stagger_ms=105)


GLYPH_REGISTRY: dict[str, Callable[..., str]] = {
    "racks": racks_glyph,
    "simplecad": simplecad_glyph,
    "agents": agents_glyph,
    "writing": writing_glyph,
    "mobile": mobile_glyph,
    "mapper": mapper_glyph,
    "writing3d": writing3d_glyph,
    "copilot": copilot_glyph,
    "ops": ops_glyph,
    "portfolio": portfolio_glyph,
    "harness": harness_glyph,
}
