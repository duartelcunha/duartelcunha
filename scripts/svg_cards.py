"""Deterministic compact studio card SVG (288x88) and portrait avatar PNG builders."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import numpy as np
from PIL import Image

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


def build_avatar_png(out_path: Path, assets_src_dir: Path) -> None:
    """Create natural, clean dark-studio portrait avatar (512x512) from RGBA cutout."""
    import cv2

    cutout_path = assets_src_dir / "duarte_clean.png"
    if not cutout_path.exists():
        raise FileNotFoundError(f"Missing portrait cutout: {cutout_path}")

    size = 512
    im = Image.open(cutout_path).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    rgba = np.array(im, dtype=np.float32)
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3] / 255.0

    a_u8 = (alpha * 255.0).astype(np.uint8)
    eroded = cv2.erode(a_u8, np.ones((2, 2), np.uint8), iterations=1).astype(np.float32) / 255.0
    alpha_clean = cv2.GaussianBlur(eroded, (3, 3), 0.75)

    fg_mask = alpha_clean > 0.5
    rgb_bal = rgb.copy()
    rgb_bal[:, :, 0] *= 0.94
    rgb_bal[:, :, 1] *= 0.99
    rgb_bal[:, :, 2] *= 1.09
    rgb_bal = np.clip(rgb_bal, 0.0, 255.0)

    r, g, b = rgb_bal[:, :, 0], rgb_bal[:, :, 1], rgb_bal[:, :, 2]
    yy, xx = np.mgrid[0:size, 0:size]
    lens_zone = (xx > size * 0.52) & (xx < size * 0.73) & (yy > size * 0.36) & (yy < size * 0.50)
    glare = np.clip((b - np.maximum(r, g) * 0.95) - 18.0, 0.0, 255.0)
    glare = cv2.GaussianBlur((glare * lens_zone.astype(np.float32)), (9, 9), 2.5)
    g_w = np.clip(glare / 60.0, 0.0, 0.75)
    rgb_bal[:, :, 2] = np.clip(b - glare * 0.85, 0.0, 255.0)
    rgb_bal[:, :, 1] = np.clip(g - glare * 0.25, 0.0, 255.0)
    rgb_bal[:, :, 0] = np.clip(r + g_w * 6.0, 0.0, 255.0)

    bgr_u8 = np.clip(rgb_bal[:, :, ::-1], 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(bgr_u8, cv2.COLOR_BGR2LAB).astype(np.float32)
    l_ch = lab[:, :, 0]
    l_norm = l_ch / 255.0
    l_adj = np.clip(np.power(l_norm, 0.93) * 1.03, 0.0, 1.0) * 255.0
    lab[:, :, 0] = np.where(fg_mask, l_adj, l_ch)
    lab[:, :, 1] = 128.0 + (lab[:, :, 1] - 128.0) * 0.90
    lab[:, :, 2] = 128.0 + (lab[:, :, 2] - 128.0) * 0.86
    fg_rgb = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)[:, :, ::-1].astype(
        np.float32
    )

    dist = np.sqrt(((xx - size * 0.50) / (size * 0.58)) ** 2 + ((yy - size * 0.42) / (size * 0.58)) ** 2)
    falloff = np.clip(1.0 - dist * dist, 0.0, 1.0)
    bg_center = np.array([50.0, 56.0, 66.0], dtype=np.float32)
    bg_edge = np.array([22.0, 26.0, 33.0], dtype=np.float32)
    bg = bg_edge[None, None, :] + (bg_center - bg_edge)[None, None, :] * falloff[:, :, None]

    a3 = alpha_clean[:, :, None]
    comp = bg * (1.0 - a3) + fg_rgb * a3
    rng = np.random.default_rng(202611)
    comp = np.clip(comp + rng.normal(0.0, 1.2, comp.shape), 0.0, 255.0).astype(np.uint8)
    Image.fromarray(comp).save(out_path, format="PNG", optimize=True)
