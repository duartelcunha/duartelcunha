"""Automated profile audit: 24 animated SVGs (2 Hero + 22 Compact Studio Cards), WCAG AA, allowlist, determinism."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml
from PIL import Image

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
ASSETS_DIR = ROOT / "assets"
AVATAR_PATH = ASSETS_DIR / "avatar.png"
PREVIEW_PATH = ROOT / "preview.html"
README_PATH = ROOT / "README.md"
DESIGN_PATH = ROOT / "DESIGN.md"
PROFILE_PATH = ROOT / "profile.yaml"
STATUS_PATH = ROOT / "STATUS.md"
BUILD_SCRIPT = SCRIPTS_DIR / "build.py"

PROJECT_IDS = (
    "racks",
    "simplecad",
    "agents",
    "writing",
    "mobile",
    "mapper",
    "writing3d",
    "copilot",
    "ops",
    "portfolio",
    "harness",
)

TARGET_SVGS: dict[str, tuple[int, int, int]] = {
    "hero-dark.svg": (880, 250, 180 * 1024),
    "hero-light.svg": (880, 250, 180 * 1024),
    **{
        f"card-{pid}-{mode}.svg": (288, 88, 40 * 1024)
        for pid in PROJECT_IDS
        for mode in ("dark", "light")
    },
}

ALLOWED_PUBLIC_REPO_SLUGS = {"Racks", "SimpleCAD"}

FORBIDDEN_SVG_SUBSTRINGS = (
    "http://",
    "https://",
    "@import",
    "@font-face",
    "<script",
    "<foreignobject",
    "shields.io",
    "#0000f2",
    "#00ffff",
    "#ff00ff",
    "#bc13fe",
    "#39ff14",
    "38.72n",
    "9.14w",
    "rack-a",
    "rack-b",
    "cable-flow",
    "reg_marks",
)

EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
BOLD_LABEL_BULLET_RE = re.compile(r"^\s*-\s+\*\*[^*]+:\*\*", re.MULTILINE)
GH_REPO_URL_RE = re.compile(r"github\.com/duartelcunha/([A-Za-z0-9_.-]+)", re.IGNORECASE)


def _srgb_channel(c: int) -> float:
    s = c / 255.0
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def _rel_luminance(hex_color: str) -> float:
    c = hex_color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)


def _contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = _rel_luminance(c1), _rel_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _validate_palette_contrast(path: Path) -> list[str]:
    errors: list[str] = []
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    for mode in ("dark", "light"):
        t = profile["themes"][mode]
        for bg_key in ("surface", "surface_alt"):
            for ink_key in ("ink_primary", "ink_secondary", "ink_muted", "card_ink_muted"):
                ratio = _contrast_ratio(t[ink_key], t[bg_key])
                if ratio < 4.5:
                    errors.append(
                        f"profile.yaml [{mode}]: {ink_key} ({t[ink_key]}) on {bg_key} ({t[bg_key]}) "
                        f"contrast {ratio:.2f}:1 < 4.5:1"
                    )
        for proj in profile["projects"]:
            peak = proj["tones"][mode]["grad_0"]
            for ink_key in ("ink_primary", "card_ink_muted"):
                ratio = _contrast_ratio(t[ink_key], peak)
                if ratio < 4.5:
                    errors.append(
                        f"profile.yaml [{proj['id']}/{mode}]: {ink_key} ({t[ink_key]}) on grad_0 ({peak}) "
                        f"contrast {ratio:.2f}:1 < 4.5:1"
                    )
    if "coords" in profile.get("meta", {}):
        errors.append("profile.yaml: banned GPS coords metadata present")
    if not errors:
        print("OK palette contrast: Hero + all 11 project Dark/Light tones >= 4.5:1 WCAG AA")
    return errors


def _validate_public_repo_allowlist(paths: list[Path]) -> list[str]:
    """Ensure every github.com/duartelcunha/<slug> link points strictly to confirmed public repos."""
    errors: list[str] = []
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for match in GH_REPO_URL_RE.finditer(text):
            slug = match.group(1)
            if slug not in ALLOWED_PUBLIC_REPO_SLUGS:
                errors.append(f"{path.name}: unauthorized github.com/duartelcunha/{slug} link")
    if not errors:
        print("OK URL allowlist: all repository links limited to Racks and SimpleCAD")
    return errors


def _validate_svg(path: Path, spec: tuple[int, int, int]) -> list[str]:
    errors: list[str] = []
    exp_w, exp_h, max_bytes = spec
    raw_bytes = path.read_bytes()
    if len(raw_bytes) >= max_bytes:
        errors.append(f"{path.name}: size {len(raw_bytes)}B >= {max_bytes}B")

    text = raw_bytes.decode("utf-8")
    low = text.lower().replace('xmlns="http://www.w3.org/2000/svg"', "")
    for bad in FORBIDDEN_SVG_SUBSTRINGS:
        if bad in low:
            errors.append(f"{path.name}: forbidden substring {bad!r} found")
    if EMOJI_RE.search(text):
        errors.append(f"{path.name}: emoji codepoint found")
    if "@keyframes" not in text:
        errors.append(f"{path.name}: missing CSS @keyframes animation")
    if "prefers-reduced-motion" not in text:
        errors.append(f"{path.name}: missing prefers-reduced-motion support")
    if "opacity: 0;" in low or "stroke-dashoffset: 1;" in low or "scale(0)" in low:
        errors.append(f"{path.name}: frame-0 hiding rule detected (opacity: 0 / stroke-dashoffset: 1 / scale(0))")

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        return [f"{path.name}: invalid XML: {exc}"]

    if root.attrib.get("width") != str(exp_w) or root.attrib.get("height") != str(exp_h):
        errors.append(
            f"{path.name}: dimensions {root.attrib.get('width')}x{root.attrib.get('height')} != {exp_w}x{exp_h}"
        )
    if root.attrib.get("viewBox") != f"0 0 {exp_w} {exp_h}":
        errors.append(f"{path.name}: unexpected viewBox {root.attrib.get('viewBox')!r}")

    titles = [el for el in root if el.tag.endswith("title") and (el.text or "").strip()]
    descs = [el for el in root if el.tag.endswith("desc") and (el.text or "").strip()]
    if not titles or not descs:
        errors.append(f"{path.name}: missing <title> or <desc>")

    if path.name.startswith("hero-"):
        lines = [el for el in root.iter() if el.tag.split("}")[-1] == "line"]
        if len(lines) != 1:
            errors.append(f"{path.name}: expected exactly 1 divider <line>, found {len(lines)}")
    else:
        if "feturbulence" not in low or "radialgradient" not in low:
            errors.append(f"{path.name}: missing expected feTurbulence grain or radialGradient")

    if not errors:
        print(f"OK {path.name}: {len(raw_bytes)}B (<{max_bytes // 1024}KB) | {exp_w}x{exp_h}")
    return errors


def _validate_readme(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"Missing {path}"]

    text = path.read_text(encoding="utf-8")
    required_items = [
        "prefers-color-scheme: dark",
        "prefers-color-scheme: light",
        "./assets/hero-dark.svg",
        "./assets/hero-light.svg",
        "</a><a ",
        "</picture><picture>",
        'width="33%"',
        "### Open source",
        "### Private builds",
        "### Stack",
        "| Area | Tools |",
        "### Contact",
    ] + [f"./assets/card-{pid}-{mode}.svg" for pid in PROJECT_IDS for mode in ("dark", "light")]

    for required in required_items:
        if required not in text:
            errors.append(f"README.md: missing expected {required!r}")

    for banned in ("shields.io", "github-readme-stats", "Also building", "\u2014", "\u2013", "\u2192", "38.72N", "9.14W"):
        if banned in text:
            errors.append(f"README.md: banned substring {banned!r} found")

    if EMOJI_RE.search(text):
        errors.append("README.md: emoji codepoint found")
    if BOLD_LABEL_BULLET_RE.search(text):
        errors.append("README.md: bold-label bullet spam found")

    if not errors:
        print(f"OK README.md: {len(text.encode('utf-8'))}B | 24 adaptive Dark/Light animated SVGs verified")
    return errors


def _validate_design_doc(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"Missing brand bible: {path}"]
    text = path.read_text(encoding="utf-8")
    for banned in ("\u2014", "\u2013"):
        if banned in text:
            errors.append(f"DESIGN.md: banned substring {banned!r} found")
    if not errors:
        print(f"OK DESIGN.md: {len(text.encode('utf-8'))}B | brand constraints verified")
    return errors


def _hash_outputs() -> dict[str, str]:
    files = [ASSETS_DIR / name for name in TARGET_SVGS] + [PREVIEW_PATH, AVATAR_PATH]
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main() -> int:
    errors: list[str] = []
    errors.extend(_validate_design_doc(DESIGN_PATH))
    errors.extend(_validate_palette_contrast(PROFILE_PATH))
    errors.extend(_validate_public_repo_allowlist([README_PATH, PROFILE_PATH, DESIGN_PATH, PREVIEW_PATH, STATUS_PATH]))

    actual_svgs = {p.name for p in ASSETS_DIR.glob("*.svg")}
    extra_svgs = actual_svgs - set(TARGET_SVGS)
    if extra_svgs:
        errors.append(f"Unexpected stale SVGs in assets/: {sorted(extra_svgs)}")

    for name, spec in TARGET_SVGS.items():
        p = ASSETS_DIR / name
        if not p.exists():
            errors.append(f"Missing generated file: {p}")
            continue
        errors.extend(_validate_svg(p, spec))

    errors.extend(_validate_readme(README_PATH))

    if not AVATAR_PATH.exists():
        errors.append(f"Missing {AVATAR_PATH}")
    else:
        with Image.open(AVATAR_PATH) as im:
            if im.size != (512, 512):
                errors.append(f"avatar.png: size {im.size} != (512, 512)")
            else:
                print(f"OK avatar.png: {AVATAR_PATH.stat().st_size}B | 512x512")

    if not PREVIEW_PATH.exists():
        errors.append(f"Missing {PREVIEW_PATH}")
    else:
        preview = PREVIEW_PATH.read_text(encoding="utf-8")
        for needle in (
            "theme-dark",
            "theme-light",
            "./assets/hero-dark.svg",
            "./assets/hero-light.svg",
            "stack-table",
            *[f"./assets/card-{pid}-dark.svg" for pid in PROJECT_IDS],
            *[f"./assets/card-{pid}-light.svg" for pid in PROJECT_IDS],
        ):
            if needle not in preview:
                errors.append(f"preview.html: missing {needle!r}")

    if not errors:
        h1 = _hash_outputs()
        res = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT)], capture_output=True, text=True, check=False
        )
        if res.returncode != 0:
            errors.append(f"Determinism rebuild failed: {res.stderr}")
        else:
            h2 = _hash_outputs()
            for name, digest in h1.items():
                if h2.get(name) != digest:
                    errors.append(f"Non-deterministic output detected in {name}")
            if not errors:
                print("Determinism check: SHA-256 identical across consecutive builds (24 SVGs + preview + avatar).")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
