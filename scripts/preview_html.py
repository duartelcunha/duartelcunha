"""GitHub-faithful dual-theme HTML preview builder for duartelcunha v12."""

from __future__ import annotations

import html
from typing import Any, Literal


def _render_card_row_html(projects: list[dict[str, Any]], mode: Literal["dark", "light"]) -> str:
    items: list[str] = []
    for proj in projects:
        img = f'<img src="./assets/card-{proj["id"]}-{mode}.svg" width="33%" alt="{html.escape(proj["alt"])}">'
        if proj.get("url"):
            items.append(f'<a href="{html.escape(proj["url"])}">{img}</a>')
        else:
            items.append(f'<span class="card-static">{img}</span>')
    return f'<div class="showcase-row">{"".join(items)}</div>'


def _render_profile_surface(profile: dict[str, Any], mode: Literal["dark", "light"]) -> str:
    ident = profile["identity"]
    contact = profile["contact"]
    label = "GitHub Dark (#0D1117)" if mode == "dark" else "GitHub Light (#FFFFFF)"

    hero_img = f"./assets/hero-{mode}.svg"
    open_source = [p for p in profile["projects"] if p["group"] == "open_source"]
    priv_1 = [p for p in profile["projects"] if p["group"] == "private_row_1"]
    priv_2 = [p for p in profile["projects"] if p["group"] == "private_row_2"]
    priv_3 = [p for p in profile["projects"] if p["group"] == "private_row_3"]

    stack_rows = "\n".join(
        f'                <tr><td>{html.escape(row["area"])}</td><td>{html.escape(row["tools"].rstrip("."))}</td></tr>'
        for row in profile["stack_lines"]
    )

    pinned_meta = [
        ("Racks", "Fast desktop organizer for Windows. Drag anything in, no duplicates, no data loss.", "C#", "#178600", "22"),
        ("SimpleCAD", "Offline 2D and 3D interior floorplan studio. CAD, SAT collision detection, cable routing, and Win32 WebView2 shell.", "JavaScript", "#f1e05a", ""),
    ]
    pinned_cards = []
    for name, desc, lang, dot, stars in pinned_meta:
        star_html = f'<span class="pin-stat">&#9734; {stars}</span>' if stars else ""
        pinned_cards.append(
            f'<div class="pin-card">'
            f'<div class="pin-top"><a href="https://github.com/duartelcunha/{name}">{name}</a>'
            f'<span class="pin-badge">Public</span></div>'
            f'<p class="pin-desc">{html.escape(desc)}</p>'
            f'<div class="pin-foot"><span class="pin-lang">'
            f'<i style="background:{dot}"></i>{lang}</span>{star_html}</div>'
            f"</div>"
        )

    return f"""  <section class="surface theme-{mode}" data-theme="{mode}">
    <div class="surface-bar">
      <span>{label}</span>
      <span>github.com/{html.escape(ident["handle"])}</span>
    </div>
    <div class="gh-layout">
      <aside class="gh-sidebar">
        <img class="avatar-circle" src="./assets/avatar.png" alt="{html.escape(ident["name"])} avatar">
        <div class="id-block">
          <h1>{html.escape(ident["name"])}</h1>
          <p class="handle">{html.escape(ident["handle"])}</p>
        </div>
        <p class="bio">{html.escape(ident["bio"])}</p>
        <ul class="meta-list">
          <li>{html.escape(ident["company"])}</li>
          <li>{html.escape(profile["meta"]["location"])}</li>
          <li><a href="{html.escape(contact["linkedin_url"])}">linkedin.com/in/duartecunha-it</a></li>
          <li><a href="mailto:{html.escape(contact["email"])}">{html.escape(contact["email"])}</a></li>
        </ul>
      </aside>
      <main class="gh-main">
        <div class="gh-readme-box">
          <div class="gh-box-header">
            <span><strong>{html.escape(ident["handle"])}</strong> / README.md</span>
          </div>
          <article class="markdown-body">
            <div class="hero-wrap">
              <img src="{hero_img}" width="100%" alt="{html.escape(ident["name"])} animated hero">
            </div>
            <p class="intro">{html.escape(ident["intro"])}</p>
            <h3>Open source</h3>
            {_render_card_row_html(open_source, mode)}
            <h3>Private builds</h3>
            {_render_card_row_html(priv_1, mode)}
            {_render_card_row_html(priv_2, mode)}
            {_render_card_row_html(priv_3, mode)}
            <h3>Stack</h3>
            <table class="stack-table">
              <thead>
                <tr><th>Area</th><th>Tools</th></tr>
              </thead>
              <tbody>
{stack_rows}
              </tbody>
            </table>
            <h3>Contact</h3>
            <p>{html.escape(contact["availability"])} Reach me by <a href="mailto:{html.escape(contact["email"])}">email</a> or on <a href="{html.escape(contact["linkedin_url"])}">{html.escape(contact["linkedin_label"])}</a>.</p>
          </article>
        </div>
        <div class="pinned-section">
          <h2>Pinned</h2>
          <div class="pin-grid">
            {"".join(pinned_cards)}
          </div>
        </div>
      </main>
    </div>
  </section>"""


def build_preview_html(profile: dict[str, Any]) -> str:
    dark_surface = _render_profile_surface(profile, "dark")
    light_surface = _render_profile_surface(profile, "light")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>duartelcunha // v12 Compact Studio Profile</title>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      background: #080b10;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }}
    .surface {{
      padding: 28px 24px 48px;
      border-bottom: 1px solid #2b323b;
    }}
    .theme-dark {{
      --bg: #0d1117;
      --bg-subtle: #161b22;
      --border: #30363d;
      --border-muted: #21262d;
      --text: #e6edf3;
      --muted: #8b949e;
      --link: #58a6ff;
      --sel-bg: #f2f1ec;
      --sel-fg: #09090b;
      background: var(--bg);
      color: var(--text);
    }}
    .theme-light {{
      --bg: #ffffff;
      --bg-subtle: #f6f8fa;
      --border: #d0d7de;
      --border-muted: #d8dee4;
      --text: #1f2328;
      --muted: #59636e;
      --link: #0969da;
      --sel-bg: #0d0e10;
      --sel-fg: #f4f4f0;
      background: var(--bg);
      color: var(--text);
    }}
    .surface ::selection {{
      background: var(--sel-bg);
      color: var(--sel-fg);
    }}
    .surface a:focus-visible {{
      outline: 2px solid var(--text);
      outline-offset: 2px;
    }}
    .surface-bar {{
      max-width: 1180px;
      margin: 0 auto 20px;
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--muted);
      border-bottom: 1px solid var(--border-muted);
      padding-bottom: 10px;
    }}
    .gh-layout {{
      max-width: 1180px;
      margin: 0 auto;
      display: grid;
      grid-template-columns: 260px minmax(0, 1fr);
      gap: 28px;
      align-items: start;
    }}
    .gh-sidebar {{
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-width: 0;
    }}
    .avatar-circle {{
      width: 240px;
      height: 240px;
      border-radius: 50%;
      border: 1px solid var(--border);
      display: block;
    }}
    .id-block h1 {{
      margin: 4px 0 0;
      font-size: 24px;
      font-weight: 600;
      line-height: 1.25;
    }}
    .id-block .handle {{
      margin: 0;
      font-size: 18px;
      font-weight: 300;
      color: var(--muted);
    }}
    .bio {{
      margin: 4px 0 0;
      font-size: 14px;
      line-height: 1.5;
      color: var(--text);
    }}
    .meta-list {{
      list-style: none;
      margin: 4px 0 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 13.5px;
      color: var(--muted);
      overflow-wrap: anywhere;
    }}
    .meta-list a {{
      color: var(--text);
      text-decoration: none;
    }}
    .meta-list a:hover {{
      color: var(--link);
      text-decoration: underline;
      text-underline-offset: 3px;
    }}
    .gh-main {{
      display: flex;
      flex-direction: column;
      gap: 24px;
      min-width: 0;
    }}
    .gh-readme-box {{
      padding: 24px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 6px;
      min-width: 0;
    }}
    .gh-box-header {{
      margin-bottom: 16px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px;
      color: var(--muted);
    }}
    .gh-box-header strong {{
      color: var(--text);
      font-weight: 600;
    }}
    .markdown-body {{
      font-size: 15px;
      color: var(--text);
      min-width: 0;
    }}
    .hero-wrap {{
      margin: 0 0 18px;
      width: 100%;
    }}
    .hero-wrap img {{
      display: block;
      width: 100%;
      height: auto;
    }}
    .markdown-body h3 {{
      margin: 22px 0 10px;
      font-size: 16px;
      font-weight: 600;
      line-height: 1.3;
    }}
    .markdown-body p {{
      margin: 0 0 14px;
      max-width: 72ch;
    }}
    .markdown-body p:last-child {{
      margin-bottom: 0;
    }}
    .showcase-row {{
      margin: 0 0 9px;
      font-size: 0;
      line-height: 0;
    }}
    .showcase-row a,
    .showcase-row .card-static {{
      display: inline-block;
      width: 33.3333%;
      vertical-align: top;
      text-decoration: none;
    }}
    .showcase-row img {{
      display: block;
      width: 100%;
      height: auto;
    }}
    .stack-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 0 0 18px;
      font-size: 14px;
      line-height: 1.55;
    }}
    .stack-table th,
    .stack-table td {{
      padding: 8px 12px;
      border: 1px solid var(--border);
      text-align: left;
      vertical-align: top;
    }}
    .stack-table thead th {{
      font-weight: 600;
      background: var(--bg-subtle);
    }}
    .stack-table tbody tr:nth-child(2n) {{
      background: var(--bg-subtle);
    }}
    .stack-table tbody td:first-child {{
      white-space: nowrap;
      font-weight: 500;
      width: 168px;
    }}
    .markdown-body a {{
      color: var(--link);
      text-decoration: none;
    }}
    .markdown-body a:hover {{
      text-decoration: underline;
      text-underline-offset: 3px;
    }}
    .pinned-section h2 {{
      margin: 0 0 10px;
      font-size: 16px;
      font-weight: 500;
    }}
    .pin-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }}
    .pin-card {{
      padding: 16px;
      border: 1px solid var(--border);
      border-radius: 6px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      min-width: 0;
    }}
    .pin-top {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    .pin-top a {{
      color: var(--link);
      font-weight: 600;
      font-size: 14px;
      text-decoration: none;
    }}
    .pin-badge {{
      font-size: 11px;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 0 7px;
      line-height: 18px;
    }}
    .pin-desc {{
      margin: 0;
      font-size: 12.5px;
      color: var(--muted);
      flex: 1;
    }}
    .pin-foot {{
      display: flex;
      gap: 14px;
      font-size: 12px;
      color: var(--muted);
    }}
    .pin-lang {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }}
    .pin-lang i {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      display: inline-block;
    }}
    @media (max-width: 860px) {{
      .surface {{ padding: 18px 14px 32px; }}
      .gh-layout {{ grid-template-columns: 1fr; gap: 18px; }}
      .avatar-circle {{ width: 96px; height: 96px; }}
      .gh-readme-box {{ padding: 14px; }}
      .pin-grid {{ grid-template-columns: 1fr; }}
      .stack-table {{ font-size: 13px; }}
      .stack-table th, .stack-table td {{ padding: 7px 9px; }}
      .stack-table tbody td:first-child {{ white-space: normal; width: 112px; }}
    }}
  </style>
</head>
<body>
{dark_surface}
{light_surface}
</body>
</html>
"""
