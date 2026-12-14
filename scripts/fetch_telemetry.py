"""Fetch public GitHub telemetry for duartelcunha via GitHub GraphQL API.

Supports two authentication paths without relying on external dependencies:
1. GITHUB_TOKEN environment variable (for GitHub Actions / CI) via urllib.
2. Explicit local GitHub CLI executable (never bare `gh` or 1Password `op`).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "data" / "telemetry.json"
DEFAULT_LOGIN = "duartelcunha"
GH_EXE = Path(r"C:\Program Files\GitHub CLI\gh.exe")

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    repositories(
      first: 100
      ownerAffiliations: OWNER
      privacy: PUBLIC
      isFork: false
      orderBy: { field: UPDATED_AT, direction: DESC }
    ) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
""".strip()

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

SHORT_LABELS = {
    "TypeScript": "TS",
    "JavaScript": "JS",
    "Python": "PY",
    "PowerShell": "PS",
    "Shell": "SH",
    "C#": "C#",
    "Rust": "RS",
    "HTML": "HTML",
    "CSS": "CSS",
    "Other": "OTHER",
}


def query_via_token(login: str, token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "duartelcunha-profile-telemetry/2.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {body}") from exc
    if "errors" in data and data["errors"]:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    return data


def query_via_gh_exe(login: str) -> dict:
    if not GH_EXE.exists():
        raise FileNotFoundError(f"GitHub CLI not found at {GH_EXE} and GITHUB_TOKEN is unset.")
    cmd = [
        str(GH_EXE),
        "api",
        "graphql",
        "-f",
        f"query={GRAPHQL_QUERY}",
        "-f",
        f"login={login}",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"gh.exe api graphql failed ({res.returncode}): {res.stderr.strip()}")
    data = json.loads(res.stdout)
    if "errors" in data and data["errors"]:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    return data


def normalize_languages(repo_nodes: list[dict]) -> list[dict]:
    totals: dict[str, int] = {}
    for repo in repo_nodes:
        edges = (repo.get("languages") or {}).get("edges") or []
        for edge in edges:
            name = ((edge.get("node") or {}).get("name") or "").strip()
            size = int(edge.get("size") or 0)
            if name and size > 0:
                totals[name] = totals.get(name, 0) + size

    total_bytes = sum(totals.values())
    if total_bytes <= 0:
        return [{"name": "Other", "short": "OTHER", "pct": 100.0}]

    sorted_langs = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    top = sorted_langs[:3]
    rest_bytes = sum(v for _, v in sorted_langs[3:])

    buckets: list[tuple[str, int]] = list(top)
    if rest_bytes > 0:
        buckets.append(("Other", rest_bytes))

    result: list[dict] = []
    for name, size in buckets:
        pct = round((size / total_bytes) * 100.0, 1)
        short = SHORT_LABELS.get(name, name[:5].upper())
        result.append({"name": name, "short": short, "pct": pct})

    # Ensure percentages sum strictly to 100.0
    diff = round(100.0 - sum(item["pct"] for item in result), 1)
    if result and diff != 0.0:
        result[0]["pct"] = round(result[0]["pct"] + diff, 1)

    return result


def normalize_payload(raw: dict, login: str) -> dict:
    user = (raw.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"No user object returned for login={login!r}")

    repos = user.get("repositories") or {}
    repo_nodes = repos.get("nodes") or []
    contrib = user.get("contributionsCollection") or {}
    calendar = contrib.get("contributionCalendar") or {}
    raw_weeks = calendar.get("weeks") or []
    recent_weeks = raw_weeks[-26:]

    weeks: list[list[dict]] = []
    peak_day = {"date": "", "count": -1}
    active_days_26w = 0
    latest_date = ""

    for week in recent_weeks:
        days_out: list[dict] = []
        for day in week.get("contributionDays") or []:
            count = int(day.get("contributionCount") or 0)
            level = LEVEL_MAP.get(day.get("contributionLevel") or "NONE", 0)
            d_str = str(day.get("date") or "")
            days_out.append({"date": d_str, "count": count, "level": level})
            if count > 0:
                active_days_26w += 1
            if count > peak_day["count"]:
                peak_day = {"date": d_str, "count": count}
            if d_str > latest_date:
                latest_date = d_str
        weeks.append(days_out)

    if peak_day["count"] < 0:
        peak_day = {"date": latest_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"), "count": 0}

    stars_total = sum(int(node.get("stargazerCount") or 0) for node in repo_nodes)

    return {
        "fetched_at": latest_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source": "github_graphql",
        "login": user.get("login") or login,
        "kpis": {
            "contributions_12m": int(calendar.get("totalContributions") or 0),
            "commits_public": int(contrib.get("totalCommitContributions") or 0),
            "pull_requests": int(contrib.get("totalPullRequestContributions") or 0),
            "public_repos": int(repos.get("totalCount") or len(repo_nodes)),
            "stars_total": stars_total,
        },
        "languages": normalize_languages(repo_nodes),
        "active_days_26w": active_days_26w,
        "peak_day": peak_day,
        "weeks": weeks,
    }


def main() -> int:
    login = os.environ.get("GITHUB_LOGIN", DEFAULT_LOGIN).strip() or DEFAULT_LOGIN
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    if token:
        raw = query_via_token(login, token)
    else:
        raw = query_via_gh_exe(login)

    normalized = normalize_payload(raw, login)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(normalized, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH.relative_to(ROOT)} (contributions_12m={normalized['kpis']['contributions_12m']}, peak={normalized['peak_day']['count']}/d)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
