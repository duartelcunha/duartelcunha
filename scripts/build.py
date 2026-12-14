"""Deterministic builder for duartelcunha v12: Monochrome Generative Hero + 22 Compact Studio Cards."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

from preview_html import build_preview_html
from svg_cards import build_avatar_png, build_compact_card_svg
from svg_hero import build_hero_svg
from svg_text import FontRegistry

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
PROFILE_PATH = ROOT / "profile.yaml"
ASSETS_DIR = ROOT / "assets"
ASSETS_SRC_DIR = ROOT / "assets_src"
PREVIEW_PATH = ROOT / "preview.html"


def _load_profile() -> dict[str, Any]:
    return yaml.safe_load(PROFILE_PATH.read_text(encoding="utf-8"))


def main() -> int:
    profile = _load_profile()
    fonts = FontRegistry()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    outputs: dict[Path, str] = {
        ASSETS_DIR / "hero-dark.svg": build_hero_svg(profile, fonts, "dark"),
        ASSETS_DIR / "hero-light.svg": build_hero_svg(profile, fonts, "light"),
        PREVIEW_PATH: build_preview_html(profile),
    }

    expected_svgs = {"hero-dark.svg", "hero-light.svg"}
    for project in profile["projects"]:
        for mode in ("dark", "light"):
            fname = f'card-{project["id"]}-{mode}.svg'
            expected_svgs.add(fname)
            outputs[ASSETS_DIR / fname] = build_compact_card_svg(profile, project, fonts, mode)

    # Remove any stale SVG files no longer part of the build
    for existing in ASSETS_DIR.glob("*.svg"):
        if existing.name not in expected_svgs:
            existing.unlink()
            print(f"Removed stale {existing.relative_to(ROOT)}")

    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Built {path.relative_to(ROOT)} ({len(content.encode('utf-8'))} bytes)")

    avatar_path = ASSETS_DIR / "avatar.png"
    build_avatar_png(avatar_path, ASSETS_SRC_DIR)
    print(f"Built {avatar_path.relative_to(ROOT)} ({avatar_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
