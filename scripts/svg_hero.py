"""Deterministic monochrome generative hero SVG builder and shared geometry/color helpers."""

from __future__ import annotations

import math
from typing import Any, Literal

import numpy as np

from svg_text import FontRegistry, xml_escape

HERO_W = 880
HERO_H = 250


def fmt(val: float) -> str:
    rounded = round(val, 2)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:.2f}".rstrip("0").rstrip(".")


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _rgb_to_hex(rgb: np.ndarray) -> str:
    r, g, b = (int(np.clip(round(float(v)), 0, 255)) for v in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _srgb_lum(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)
    ch = [c / 255.0 for c in (r, g, b)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _wcag_ratio(c1: str, c2: str) -> float:
    l1, l2 = _srgb_lum(c1), _srgb_lum(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def _path_text(
    fonts: FontRegistry,
    text: str,
    font_key: str,
    size: float,
    x: float,
    y: float,
    fill: str,
    *,
    tracking: float = 0.0,
    align: str = "left",
    css_class: str = "",
) -> tuple[str, float]:
    d, w = fonts.render_text_path(text, font_key, size, x, y, tracking=tracking, align=align)
    cls = f' class="{css_class}"' if css_class else ""
    return f'<path d="{d}" fill="{fill}"{cls}/>', w


def _build_animated_topography_svg(theme: dict[str, str]) -> str:
    """Compute 3D perspective-projected dotted halftone topography spanning the full right half
    with 2 subtle iso-elevation contour hairlines and bi-axial 3-tier parallax."""
    bg_rgb = np.array(_hex_to_rgb(theme["surface"]), dtype=np.float32)
    dot_low = np.array(_hex_to_rgb(theme["dot_low"]), dtype=np.float32)
    dot_mid = np.array(_hex_to_rgb(theme["dot_mid"]), dtype=np.float32)
    dot_high = np.array(_hex_to_rgb(theme["dot_high"]), dtype=np.float32)

    nx, nz = 48, 28
    u_vals = np.linspace(-1.42, 1.42, nx)
    v_vals = np.linspace(-0.95, 0.95, nz)

    pitch = math.radians(33.5)
    yaw = math.radians(-21.0)
    cos_p, sin_p = math.cos(pitch), math.sin(pitch)
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)

    focal = 3.22
    cam_z = 3.28
    ox = 360.0
    tw, th = 520.0, float(HERO_H)
    cx = ox + tw * 0.54
    cy = th * 0.63
    scale = tw * 0.62

    row_groups: list[tuple[float, int, list[str], list[tuple[float, float]]]] = []

    for j, v in enumerate(v_vals):
        circles: list[str] = []
        crest_pts: list[tuple[float, float]] = []
        depth_sum = 0.0
        count = 0
        for u in u_vals:
            r1 = math.hypot(u - 0.12, v + 0.05)
            r2 = math.hypot(u + 0.56, v - 0.16)
            ridge = 0.24 * math.exp(-((u * 0.60 - v * 0.84) ** 2) * 3.8)
            wave = (
                0.30 * math.cos(r1 * 4.3) * math.exp(-r1 * r1 * 1.08)
                + 0.18 * math.sin(u * 2.85 + v * 2.25) * math.exp(-r2 * r2 * 0.82)
                + ridge
            )

            x1 = u * cos_y + v * sin_y
            z1 = -u * sin_y + v * cos_y
            y2 = wave * cos_p - z1 * sin_p
            z2 = wave * sin_p + z1 * cos_p

            depth = z2 + cam_z
            if depth <= 0.4:
                continue

            persp = focal / depth
            px = cx + x1 * persp * scale
            py = cy - y2 * persp * scale

            if px < ox + 4 or px > HERO_W - 6 or py < 8 or py > HERO_H - 8:
                continue

            left_fade = float(np.clip((px - (ox + tw * 0.03)) / (tw * 0.22), 0.0, 1.0))
            edge_fade = (
                float(np.clip((HERO_W - px) / (tw * 0.06), 0.0, 1.0))
                * float(np.clip(py / (th * 0.10), 0.0, 1.0))
                * float(np.clip((th - py) / (th * 0.10), 0.0, 1.0))
            )
            fade = left_fade * edge_fade
            if fade < 0.06:
                continue

            elev = float(np.clip((wave + 0.20) / 0.58, 0.0, 1.0))
            depth_norm = float(np.clip((persp - 0.72) / 0.50, 0.0, 1.0))
            vis = (0.36 + 0.64 * depth_norm) * fade

            intensity = float(np.clip(0.28 + 0.72 * (elev ** 0.76), 0.0, 1.0)) * vis
            rad = (0.76 + 2.15 * (elev ** 1.05)) * (0.58 + 0.42 * vis)

            if intensity < 0.40:
                t_m = intensity / 0.40
                col = bg_rgb * (1.0 - t_m) + dot_mid * t_m
            else:
                t_m = (intensity - 0.40) / 0.60
                col = dot_mid * (1.0 - t_m) + dot_high * t_m

            if elev < 0.18:
                k = elev / 0.18
                col = dot_low * (1.0 - k) + col * k

            circles.append(f'<circle cx="{fmt(px)}" cy="{fmt(py)}" r="{fmt(rad)}" fill="{_rgb_to_hex(col)}"/>')
            if j in (11, 16) and fade > 0.38:
                crest_pts.append((px, py))
            depth_sum += depth
            count += 1

        if circles:
            row_groups.append((depth_sum / count, j, circles, crest_pts))

    row_groups.sort(key=lambda item: -item[0])
    total_rows = max(1, len(row_groups))

    parts: list[str] = []
    for idx, (_avg_d, j, circles, crest_pts) in enumerate(row_groups):
        ratio = idx / total_rows
        if ratio < 0.33:
            wave_cls = "wave-far"
        elif ratio < 0.67:
            wave_cls = "wave-mid"
        else:
            wave_cls = "wave-near"
        delay = fmt(-(j * 0.22))
        contour = ""
        if len(crest_pts) >= 4:
            pts_str = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in crest_pts)
            contour = (
                f'<polyline points="{pts_str}" fill="none" stroke="{theme["border"]}" '
                f'stroke-width="0.75" opacity="0.48"/>'
            )
        parts.append(f'<g class="{wave_cls}" style="animation-delay:{delay}s">{contour}{"".join(circles)}</g>')
    return "\n".join(parts)


def build_hero_svg(
    profile: dict[str, Any],
    fonts: FontRegistry,
    mode: Literal["dark", "light"],
) -> str:
    """Build live animated Monochrome Generative Minimalism hero SVG (880x250)."""
    t = profile["themes"][mode]
    ident = profile["identity"]

    style = """
  <style>
    .wave-far {
      animation: waveFar 6.0s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite;
    }
    .wave-mid {
      animation: waveMid 6.0s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite;
    }
    .wave-near {
      animation: waveNear 6.0s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite;
    }
    .settle-1 {
      animation: typeSettle 520ms cubic-bezier(0.16, 1, 0.3, 1) 0ms both;
    }
    .settle-2 {
      animation: typeSettle 520ms cubic-bezier(0.16, 1, 0.3, 1) 65ms both;
    }
    .settle-3 {
      animation: typeSettle 520ms cubic-bezier(0.16, 1, 0.3, 1) 130ms both;
    }
    .settle-4 {
      animation: typeSettle 520ms cubic-bezier(0.16, 1, 0.3, 1) 195ms both;
    }
    .rule-settle {
      transform-origin: 36px 188px;
      animation: ruleSettle 560ms cubic-bezier(0.16, 1, 0.3, 1) 110ms both;
    }
    @keyframes waveFar {
      0%, 100% { transform: translate(0px, 0px); }
      50% { transform: translate(1.2px, -2.4px); }
    }
    @keyframes waveMid {
      0%, 100% { transform: translate(0px, 0px); }
      50% { transform: translate(2.0px, -4.4px); }
    }
    @keyframes waveNear {
      0%, 100% { transform: translate(0px, 0px); }
      50% { transform: translate(2.8px, -6.6px); }
    }
    @keyframes typeSettle {
      from { transform: translateY(5px); opacity: 0.90; }
      to { transform: translateY(0px); opacity: 1; }
    }
    @keyframes ruleSettle {
      from { transform: scaleX(0.90); opacity: 0.90; }
      to { transform: scaleX(1); opacity: 1; }
    }
    @media (prefers-reduced-motion: reduce) {
      .wave-far, .wave-mid, .wave-near, .settle-1, .settle-2, .settle-3, .settle-4, .rule-settle {
        animation: none !important;
        transform: none !important;
        opacity: 1 !important;
      }
    }
  </style>""".strip()

    defs = '<clipPath id="clip-hero"><rect x="1" y="1" width="878" height="248"/></clipPath>'

    lx = 36.0
    p_name, w_name = _path_text(fonts, ident["name"], "schibsted_bold", 48.0, lx - 1.5, 94, t["ink_primary"], tracking=-1.45)
    p_role, w_role = _path_text(fonts, ident["role_short"], "schibsted_reg", 17.0, lx, 128, t["ink_secondary"], tracking=-0.15)
    p_domain, w_dom = _path_text(fonts, ident["domain_line"], "schibsted_reg", 13.2, lx, 154, t["ink_muted"], tracking=-0.05)
    p_foot, w_foot = _path_text(fonts, ident["footer_left"], "jbmono_reg", 11.0, lx, 216, t["ink_muted"], tracking=0.25)

    for label, width in (("hero_name", w_name), ("hero_role", w_role), ("hero_domain", w_dom), ("hero_foot", w_foot)):
        if lx + width > 358.0:
            raise ValueError(f"{label} width {width:.1f}px intrudes into topography zone (max {358.0 - lx:.1f}px)")

    body_parts = [
        f'<rect width="{HERO_W}" height="{HERO_H}" fill="{t["surface"]}"/>',
        f'<g clip-path="url(#clip-hero)">{_build_animated_topography_svg(t)}</g>',
        f'<g class="settle-1">{p_name}</g>',
        f'<g class="settle-2">{p_role}</g>',
        f'<g class="settle-3">{p_domain}</g>',
        f'<line x1="36" y1="188" x2="326" y2="188" stroke="{t["divider"]}" stroke-width="1" class="rule-settle"/>',
        f'<g class="settle-4">{p_foot}</g>',
        f'<rect x="0.5" y="0.5" width="{HERO_W - 1}" height="{HERO_H - 1}" fill="none" stroke="{t["border"]}" stroke-width="1"/>',
    ]

    desc = f'{ident["name"]}, {ident["role_short"]} at {ident["company"]}, {profile["meta"]["location"]}.'
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{HERO_W}" height="{HERO_H}" '
            f'viewBox="0 0 {HERO_W} {HERO_H}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{xml_escape(ident["name"])} ({mode.capitalize()} Generative Hero)</title>',
            f'<desc id="desc">{xml_escape(desc)}</desc>',
            style,
            f"<defs>{defs}</defs>",
            "\n".join(body_parts),
            "</svg>",
        ]
    ) + "\n"
