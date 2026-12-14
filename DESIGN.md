# DESIGN.md: Duarte Cunha Personal Brand System

Durable visual language for `duartelcunha` across GitHub, portfolio web, desktop software promos, and technical writing. Read this file before updating any UI or visual asset.

## 1. Visual world and core thesis

Monochrome Generative Hero paired with Compact Studio Project Cards. Deep matte carbon (`#09090B`) and warm gallery bone paper (`#F4F4F0`) anchor the system, with mathematically projected 3D dotted topography in the hero and restrained, desaturated single-tone grain cards (`288x88`) carrying unified geometric vector marks for all 11 shipped and active builds.

- Character: quiet, engineered, tactile, and original.
- Tone: direct, plain, and technical, with zero hype.

## 2. Color system

Every text token passes WCAG AA contrast (`>= 4.5:1`) against both base `surface` and the brightest or darkest peak of every project's desaturated gradient (`grad_0`).

### Base surfaces and typography

| Mode | `canvas` | `surface` | `ink_primary` | `ink_secondary` | `ink_muted` (hero / cards) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Dark | `#0D1117` | `#09090B` | `#F2F1EC` | `#B0B4BE` | `#898E99` / `#A3AAB7` |
| Light | `#FFFFFF` | `#F4F4F0` | `#0D0E10` | `#3D4048` | `#565A63` / `#494E58` |

### Project card tones (one desaturated tone per project, low saturation)

Each of the 11 projects carries a dedicated desaturated architectural tone rendered as a smooth 5-stop off-center `radialGradient` paired with a soft diagonal vignette and fine `200px`-tiled monochrome `feTurbulence` grain:

| Project | Dark peak | Light peak | Tone family |
| :--- | :--- | :--- | :--- |
| Racks | `#323D4C` | `#C4CED9` | Cool graphite |
| SimpleCAD | `#3D352B` | `#D7CFC4` | Warm charcoal / paper |
| Multi-Agent Workspace | `#2E3156` | `#C6C9E3` | Index indigo |
| Offline Writing Engine | `#2E3D2B` | `#C9D6C6` | Desaturated olive |
| Local Mobile Assistant | `#223C32` | `#C1D6CE` | Moss green |
| Codebase Mapper | `#293947` | `#C3D0DC` | Slate blue-grey |
| 3D Writing Environment | `#423226` | `#DACBC0` | Sepia umber |
| Audio-Vision Copilot | `#452B28` | `#DDC8C5` | Desaturated rust |
| Local Ops Workspace | `#3E342B` | `#D7CEC5` | Warm bronze-taupe |
| Interactive Portfolio | `#243C42` | `#C1D5DA` | Mineral teal-slate |
| Verification Harness | `#273844` | `#C3D0D9` | Deep petrol steel |

## 3. Typography

Two focused voices, self-hosted in `fonts/` and converted deterministically into SVG vector paths via `fontTools`:

1. Display and titles (`Schibsted Grotesk`, weights `700` Bold and `400` Regular):
   - Hero name `48px` Bold (`-1.45` tracking), role `17px` Regular, domain `13.2px` Regular.
   - Compact card title `15px` Bold (`-0.30` tracking) on a strict `4px` baseline grid (`y = 40`).
2. Technical metadata (`JetBrains Mono`, weights `500` Medium and `400` Regular):
   - Hero footer `11px` Regular.
   - Compact card stack line `10px` Medium (`y = 60`, max 3 stack tokens).

## 4. SVG rendering pipeline

GitHub README `<img>` embeds strip JavaScript and block external font requests while running self-contained inline CSS `@keyframes` and native SVG `<filter>` primitives inside local `.svg` files. This repository uses a deterministic Python pipeline (`scripts/build.py`, `scripts/glyphs.py`, `scripts/svg_text.py`) backed by local fonts (`fonts/SchibstedGrotesk-Variable.ttf` and `fonts/JetBrainsMono-Variable.ttf`):

- Zero external URLs or runtime font fallbacks.
- 24 SVGs total (`2` Hero `< 180 KB` + `22` Compact Cards `< 40 KB`), bit-for-bit SHA-256 deterministic.
- Live 60fps GPU-composited CSS `@keyframes` motion with full `prefers-reduced-motion` support.
- Dual-theme `<picture>` switching matching GitHub Dark (`#0D1117`) and Light (`#FFFFFF`) cleanly.

## 5. Signature visual structure

1. Hero (`880x250`, Dark + Light):
   - Pure monochrome generative 3D dotted halftone topography with 2 subtle iso-elevation contour hairlines and organic bi-axial 3-tier parallax (`6.0s` infinite).
2. Compact Studio Cards (`288x88`, 3-per-row `33%`, Dark + Light, `0px` radius, `1px` border):
   - Uniform `282x88` card surface with 3-up canvas gutter math (`ox = 0 / 3 / 6` yielding uniform `9px` interior seams).
   - Smooth 5-stop off-center `radialGradient` + soft linear vignette + `200px`-tiled `feTurbulence` grain + `1px` top inner specular hairline (`y = 1.5`).
   - Minimal content only: `40px` left geometric vector mark + Bold `15px` Name + Mono `10px` Stack (max 3 items). Zero descriptions, zero meta rows, zero HUD chrome.
3. Unified `24u` (`64x64`) Vector Mark System (`scripts/glyphs.py`):
   - Every mark shares one `48x48` live optical area (`[8..56]`), round caps/joins, balanced stroke weight (`2.5px` to `2.8px` in master space, scaled `0.625` to `40px`), exact trimmed joins, and subtle tonal interior fills.

## 6. Motion principles

- Always-visible base state: every typographic element, hairline, and glyph starts visible at frame 0 (never `opacity: 0`, `stroke-dashoffset: 1`, `scale(0)`, or clipped offscreen).
- Hero: organic bi-axial 3-tier parallax (`6.0s cubic-bezier(0.45, 0.05, 0.55, 0.95)`) + subtle frame-0-safe kinetic settle (`520ms`).
- Cards: slow off-center radial gradient drift (`14s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite`, per-card staggered negative phase delays) + one-time staggered glyph stroke draw over a visible frame-0 base.
- Every SVG ships `@media (prefers-reduced-motion: reduce)` freezing all transforms and loops cleanly.

## 7. Hard bans (anti-slop rules)

- Never include GPS coordinates, corner crop brackets, decorative `::` corner dots, fake UI wireframes, icons, or HUD chrome.
- Never use `Antonio`, `Space Grotesk`, `Syne`, `Inter` as display, `DM Sans`, `Outfit`, or `Plus Jakarta Sans`.
- Never use `shields.io` badge walls, `github-readme-stats` widgets, or emoji bullet lists.
- Never use em-dashes (U+2014), en-dashes (U+2013), arrow glyphs, bold-label bullet spam, "not X, but Y" copy patterns, or inflated buzzwords.
- Never name, link, or hint at private repositories, client names, local paths, or internal tools. Public repository links are restricted strictly to `Racks` and `SimpleCAD`.
