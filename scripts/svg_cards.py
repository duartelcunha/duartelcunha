"""Deterministic compact studio card SVG (288x88) and DC monogram avatar PNG builders."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from glyphs import GLYPH_REGISTRY
from svg_hero import _path_text, _wcag_ratio, fmt
from svg_text import FontRegistry, xml_escape

# Compact 3-per-row (33%) studio tiles: 288x88 each with 282x88 surface -> uniform 9px seams
CARD_TILE_W = 288
CARD_TILE_H = 88
CARD_SURFACE_W = 282


def build_compact_card_svg(
    profile: dict[str, Any],
    project: dict[str, Any],
    fonts: FontRegistry,
    mode: Literal["dark", "light"],
) -> str:
    """Build v12 compact studio card (288x88, 3-per-row 33%):
    smooth 5-stop radial glow + soft linear vignette, fine 200px tiled grain, 1px top highlight,
    40px vector mark left, Name (15px Bold) + ONE mono stack line (10px) right."""
    theme = profile["themes"][mode]
    tone = project["tones"][mode]
    pid = project["id"]
    slot = project["slot"]
    ox = {"left": 0.0, "mid": 3.0, "right": 6.0}[slot]

    ink_primary = theme["ink_primary"]
    ink_muted = theme["card_ink_muted"]
    surface = theme["surface"]
    canvas = theme["canvas"]

    # Enforce WCAG AA >= 4.5:1 across all text tokens over both gradient peak and base surface
    for bg_label, bg_hex in (("grad_0", tone["grad_0"]), ("surface", surface)):
        for ink_label, ink_hex in (("ink_primary", ink_primary), ("card_ink_muted", ink_muted)):
            ratio = _wcag_ratio(ink_hex, bg_hex)
            if ratio < 4.5:
                raise ValueError(f"{pid} [{mode}] {ink_label} on {bg_label}: contrast {ratio:.2f}:1 < 4.5:1")

    drift_delay = project.get("drift_delay", "-4.2s")
    style = f"""
  <style>
    .grad-drift {{
      animation: gradDrift 14s cubic-bezier(0.45, 0.05, 0.55, 0.95) {drift_delay} infinite;
    }}
    .glyph-draw {{
      stroke-dasharray: 1;
      stroke-dashoffset: 0;
      animation: glyphDraw 950ms cubic-bezier(0.16, 1, 0.3, 1) both;
    }}
    @keyframes gradDrift {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      50% {{ transform: translate(18px, -6px); }}
    }}
    @keyframes glyphDraw {{
      from {{ stroke-dashoffset: 0.98; }}
      to {{ stroke-dashoffset: 0; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .grad-drift, .glyph-draw {{
        animation: none !important;
        transform: none !important;
        stroke-dashoffset: 0 !important;
        opacity: 1 !important;
      }}
    }}
  </style>""".strip()

    hi_left = "0.15" if mode == "dark" else "0.82"
    hi_right = "0.03" if mode == "dark" else "0.35"
    vig_op = "0.28" if mode == "dark" else "0.22"
    grain_slope = "0.105" if mode == "dark" else "0.085"
    grain_direct_op = "0.52" if mode == "dark" else "0.45"

    defs = "\n".join(
        [
            f'<clipPath id="clip-card"><rect x="{fmt(ox + 0.5)}" y="0.5" width="{CARD_SURFACE_W - 1}" height="{CARD_TILE_H - 1}"/></clipPath>',
            '<radialGradient id="tone-grad" cx="22%" cy="48%" r="76%" fx="16%" fy="42%">',
            f'  <stop offset="0%" stop-color="{tone["grad_0"]}"/>',
            f'  <stop offset="25%" stop-color="{tone["grad_25"]}"/>',
            f'  <stop offset="55%" stop-color="{tone["grad_55"]}"/>',
            f'  <stop offset="82%" stop-color="{tone["grad_82"]}"/>',
            f'  <stop offset="100%" stop-color="{surface}"/>',
            "</radialGradient>",
            '<linearGradient id="soft-vig" x1="0%" y1="0%" x2="100%" y2="100%">',
            f'  <stop offset="0%" stop-color="{tone["vignette"]}" stop-opacity="0"/>',
            f'  <stop offset="65%" stop-color="{tone["vignette"]}" stop-opacity="0"/>',
            f'  <stop offset="100%" stop-color="{tone["vignette"]}" stop-opacity="{vig_op}"/>',
            "</linearGradient>",
            '<linearGradient id="top-hi" x1="0%" y1="0%" x2="100%" y2="0%">',
            f'  <stop offset="0%" stop-color="#FFFFFF" stop-opacity="{hi_left}"/>',
            f'  <stop offset="48%" stop-color="#FFFFFF" stop-opacity="{hi_right}"/>',
            '  <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>',
            "</linearGradient>",
            '<filter id="grain" x="0%" y="0%" width="100%" height="100%" color-interpolation-filters="sRGB">',
            f'  <feTurbulence type="fractalNoise" baseFrequency="0.86" numOctaves="3" seed="{project["seed"]}" stitchTiles="stitch" result="n"/>',
            '  <feColorMatrix type="saturate" values="0" in="n" result="g"/>',
            '  <feComponentTransfer in="g">',
            '    <feFuncR type="linear" slope="1.35" intercept="-0.18"/>',
            '    <feFuncG type="linear" slope="1.35" intercept="-0.18"/>',
            '    <feFuncB type="linear" slope="1.35" intercept="-0.18"/>',
            f'    <feFuncA type="linear" slope="{grain_slope}"/>',
            "  </feComponentTransfer>",
            "</filter>",
            '<pattern id="grain-tile" width="200" height="200" patternUnits="userSpaceOnUse">',
            '  <rect width="200" height="200" filter="url(#grain)"/>',
            "</pattern>",
        ]
    )

    tx = ox + 72.0
    max_text_w = (ox + CARD_SURFACE_W - 14.0) - tx
    p_name, w_name = _path_text(fonts, project["name"], "schibsted_bold", 15.0, tx, 40.0, ink_primary, tracking=-0.30)
    p_stack, w_stack = _path_text(fonts, project["stack_label"], "jbmono_med", 10.0, tx, 60.0, ink_muted, tracking=0.18)

    for label, width in (("name", w_name), ("stack", w_stack)):
        if width > max_text_w:
            raise ValueError(f"{pid} {label} width {width:.1f}px exceeds {max_text_w:.1f}px")

    if pid not in GLYPH_REGISTRY:
        raise ValueError(f"Missing glyph in GLYPH_REGISTRY for project {pid!r}")
    glyph_svg = GLYPH_REGISTRY[pid](ink_primary, mode=mode)

    body_parts = [
        f'<rect width="{CARD_TILE_W}" height="{CARD_TILE_H}" fill="{canvas}"/>',
        f'<rect x="{fmt(ox)}" y="0" width="{CARD_SURFACE_W}" height="{CARD_TILE_H}" fill="{surface}"/>',
        '<g clip-path="url(#clip-card)">',
        f'  <g class="grad-drift"><rect x="{fmt(ox - 40)}" y="-24" width="{CARD_SURFACE_W + 80}" height="{CARD_TILE_H + 48}" fill="url(#tone-grad)"/></g>',
        f'  <rect x="{fmt(ox)}" y="0" width="{CARD_SURFACE_W}" height="{CARD_TILE_H}" fill="url(#soft-vig)"/>',
        f'  <rect x="{fmt(ox)}" y="0" width="{CARD_SURFACE_W}" height="{CARD_TILE_H}" fill="url(#grain-tile)" style="mix-blend-mode:soft-light"/>',
        f'  <rect x="{fmt(ox)}" y="0" width="{CARD_SURFACE_W}" height="{CARD_TILE_H}" fill="url(#grain-tile)" opacity="{grain_direct_op}"/>',
        "</g>",
        f'<line x1="{fmt(ox + 1)}" y1="1.5" x2="{fmt(ox + CARD_SURFACE_W - 1)}" y2="1.5" stroke="url(#top-hi)" stroke-width="1"/>',
        f'<g transform="translate({fmt(ox + 16)}, 24) scale(0.625)">\n{glyph_svg}\n</g>',
        p_name,
        p_stack,
        f'<rect x="{fmt(ox + 0.5)}" y="0.5" width="{CARD_SURFACE_W - 1}" height="{CARD_TILE_H - 1}" fill="none" stroke="{tone["border"]}" stroke-width="1"/>',
    ]

    svg = "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_TILE_W}" height="{CARD_TILE_H}" '
            f'viewBox="0 0 {CARD_TILE_W} {CARD_TILE_H}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{xml_escape(project["name"])} ({mode.capitalize()} Card)</title>',
            f'<desc id="desc">{xml_escape(project["alt"])}</desc>',
            style,
            f"<defs>\n{defs}\n</defs>",
            "\n".join(body_parts),
            "</svg>",
        ]
    ) + "\n"

    if len(svg.encode("utf-8")) >= 40 * 1024:
        raise ValueError(f"{pid} [{mode}] exceeds 40KB budget ({len(svg.encode('utf-8'))} bytes)")
    return svg


def build_avatar_png(out_path: Path, _assets_src_dir: Path | None = None) -> None:
    """Create deterministic 512x512 studio DC monogram avatar on cool-graphite grain."""
    font_path = Path(__file__).resolve().parents[1] / "fonts" / "SchibstedGrotesk-Variable.ttf"
    if not font_path.exists():
        raise FileNotFoundError(f"Missing required display font: {font_path}")

    size = 512
    ss = 4
    hi = size * ss

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dist = np.sqrt((xx - size * 0.30) ** 2 + (yy - size * 0.28) ** 2) / (size * 0.90)
    t = np.clip(1.0 - dist, 0.0, 1.0)
    falloff = (t * t * (3.0 - 2.0 * t)) ** 1.35

    base = np.array([9.0, 9.0, 11.0], dtype=np.float32)
    peak = np.array([46.0, 56.0, 70.0], dtype=np.float32)
    bg = base[None, None, :] + (peak - base)[None, None, :] * falloff[:, :, None]

    r_center = np.sqrt((xx - size * 0.5) ** 2 + (yy - size * 0.5) ** 2) / (size * 0.5)
    vig = np.clip((r_center - 0.55) / 0.45, 0.0, 1.0)
    bg = bg * (1.0 - 0.16 * (vig[:, :, None] ** 1.6))

    rng = np.random.default_rng(101)
    grain = rng.normal(0.0, 2.35, (size, size, 1)).astype(np.float32)
    ground = np.clip(bg + grain, 0.0, 255.0)

    canvas = Image.new("L", (hi, hi), 0)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(font_path), 780)
    font.set_variation_by_axes([700])

    track = -24
    b_d = draw.textbbox((0, 0), "D", font=font)
    b_c = draw.textbbox((0, 0), "C", font=font)
    w_d = b_d[2] - b_d[0]
    w_c = b_c[2] - b_c[0]
    total_w = w_d + track + w_c

    x_d = (hi - total_w) / 2.0 - b_d[0]
    x_c = (hi - total_w) / 2.0 + w_d + track - b_c[0]
    cap_top = min(b_d[1], b_c[1])
    cap_bot = max(b_d[3], b_c[3])
    y_pos = (hi - (cap_bot - cap_top)) / 2.0 - cap_top - 6

    draw.text((x_d, y_pos), "D", fill=255, font=font)
    draw.text((x_c, y_pos), "C", fill=255, font=font)

    a_512 = canvas.resize((size, size), Image.Resampling.LANCZOS)
    alpha = (np.array(a_512, dtype=np.float32) / 255.0)[:, :, None]
    ink = np.array([242.0, 241.0, 236.0], dtype=np.float32)[None, None, :]
    comp = np.clip(ground * (1.0 - alpha) + ink * alpha, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(comp, mode="RGB").save(out_path, format="PNG", optimize=True)
