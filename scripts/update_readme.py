#!/usr/bin/env python3
"""Update GitHub profile README stats and project tables from the GraphQL API."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from html import escape
from pathlib import Path
from typing import Any

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"

STATS_START_MARKER = "<!-- PROFILE:STATS:START -->"
STATS_END_MARKER = "<!-- PROFILE:STATS:END -->"
TABLE_START_MARKER = "<!-- PROFILE:TABLE:START -->"
TABLE_END_MARKER = "<!-- PROFILE:TABLE:END -->"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      nodes {
        name
        url
        isArchived
        stargazerCount
        forkCount
        pushedAt
        primaryLanguage {
          name
        }
        latestRelease {
          tagName
          publishedAt
          url
          isDraft
          isPrerelease
        }
      }
    }
  }
}
""".strip()


def resolve_token() -> str:
    """Obtain a GitHub token from GITHUB_TOKEN or fall back to `gh auth token`."""
    env_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if env_token:
        return env_token

    try:
        proc = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(
            "GitHub token not found: GITHUB_TOKEN is unset and `gh auth token` failed."
        ) from exc

    token = proc.stdout.strip()
    if proc.returncode != 0 or not token:
        stderr = proc.stderr.strip()
        detail = f" ({stderr})" if stderr else ""
        raise RuntimeError(
            f"GitHub token not found: GITHUB_TOKEN is unset and `gh auth token` returned no token{detail}."
        )
    return token


def fetch_repositories(user: str, token: str) -> list[dict[str, Any]]:
    """Fetch public, non-fork owned repositories for the user via GitHub GraphQL."""
    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": user}}
    ).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "elijah7x-readme-updater/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace").strip()
        except OSError:
            pass
        detail = f": {body[:300]}" if body else ""
        raise RuntimeError(f"GitHub GraphQL API returned HTTP {exc.code}{detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Failed to reach GitHub GraphQL API: {exc}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON from GitHub GraphQL API: {exc}") from exc

    errors = data.get("errors")
    if errors:
        messages = "; ".join(
            str(err.get("message") or err)
            for err in errors
            if isinstance(err, dict)
        ) or str(errors)
        raise RuntimeError(f"GitHub GraphQL API error: {messages}")

    user_data = (data.get("data") or {}).get("user")
    if not isinstance(user_data, dict):
        raise RuntimeError(f"GitHub user not found in GraphQL response: {user}")

    nodes = (user_data.get("repositories") or {}).get("nodes") or []
    return [node for node in nodes if isinstance(node, dict)]


def build_profile_sections(user: str, repos: list[dict[str, Any]]) -> tuple[str, str]:
    """Compute the stats line and HTML table from repository nodes."""
    total_stars = sum(int(repo.get("stargazerCount") or 0) for repo in repos)
    total_forks = sum(int(repo.get("forkCount") or 0) for repo in repos)
    stats_text = f"{total_stars:,} stars, {total_forks:,} forks across public projects"

    release_candidates: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for repo in repos:
        if repo.get("isArchived"):
            continue
        release = repo.get("latestRelease")
        if not isinstance(release, dict) or release.get("isDraft"):
            continue
        published_at = str(release.get("publishedAt") or "")
        if not published_at:
            continue
        release_candidates.append((published_at, repo, release))

    release_candidates.sort(key=lambda item: item[0], reverse=True)
    release_lines: list[str] = []
    for published_at, repo, release in release_candidates[:6]:
        release_url = str(release.get("url") or repo.get("url") or "")
        repo_name = str(repo.get("name") or "")
        tag_name = str(release.get("tagName") or "")
        date_nb = escape(published_at[:10]).replace("-", "&#8209;")
        release_lines.append(
            f'· <a href="{escape(release_url)}">{escape(repo_name)} {escape(tag_name)}</a>'
            f" — {date_nb}"
        )

    user_lower = user.lower()
    recent_candidates = [
        repo
        for repo in repos
        if not repo.get("isArchived")
        and str(repo.get("name") or "").lower() != user_lower
    ]
    recent_candidates.sort(key=lambda repo: str(repo.get("pushedAt") or ""), reverse=True)
    recent_lines: list[str] = []
    for repo in recent_candidates[:6]:
        repo_url = str(repo.get("url") or "")
        repo_name = str(repo.get("name") or "")
        pushed_at = str(repo.get("pushedAt") or "")
        date_nb = escape(pushed_at[:10]).replace("-", "&#8209;")
        primary_lang = repo.get("primaryLanguage")
        lang_name = (
            str(primary_lang.get("name") or "").strip()
            if isinstance(primary_lang, dict)
            else ""
        )
        if lang_name:
            recent_lines.append(
                f'· <a href="{escape(repo_url)}">{escape(repo_name)}</a>'
                f" · {escape(lang_name)} — {date_nb}"
            )
        else:
            recent_lines.append(
                f'· <a href="{escape(repo_url)}">{escape(repo_name)}</a>'
                f" — {date_nb}"
            )

    releases_cell = "<br />".join(release_lines)
    recent_cell = "<br />".join(recent_lines)
    table_html = (
        "<table>"
        "<thead><tr>"
        '<th align="left" width="420">Latest Releases</th>'
        '<th align="left" width="420">Recently Updated</th>'
        "</tr></thead>"
        "<tbody><tr>"
        f'<td valign="top">{releases_cell}</td>'
        f'<td valign="top">{recent_cell}</td>'
        "</tr></tbody>"
        "</table>"
    )
    return stats_text, table_html


def replace_between_markers(
    content: str,
    start_marker: str,
    end_marker: str,
    replacement: str,
) -> str:
    """Replace only the text between exact start and end markers."""
    start_idx = content.find(start_marker)
    if start_idx == -1:
        raise ValueError(f"Missing required marker in README: {start_marker}")

    after_start = start_idx + len(start_marker)
    end_idx = content.find(end_marker, after_start)
    if end_idx == -1:
        raise ValueError(f"Missing required marker in README: {end_marker}")

    if content.find(start_marker, after_start) != -1:
        raise ValueError(f"Duplicate marker in README: {start_marker}")

    if content.find(end_marker, end_idx + len(end_marker)) != -1:
        raise ValueError(f"Duplicate marker in README: {end_marker}")

    return content[:after_start] + replacement + content[end_idx:]


def update_readme_content(content: str, stats_text: str, table_html: str) -> str:
    """Apply stats and table replacements to README content."""
    updated = replace_between_markers(
        content,
        STATS_START_MARKER,
        STATS_END_MARKER,
        stats_text,
    )
    updated = replace_between_markers(
        updated,
        TABLE_START_MARKER,
        TABLE_END_MARKER,
        f"\n{table_html}\n",
    )
    return updated


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    default_readme = Path(__file__).resolve().parent.parent / "README.md"
    parser = argparse.ArgumentParser(
        description="Update GitHub profile README stats and project tables."
    )
    parser.add_argument(
        "--user",
        default="elijah7x",
        help="GitHub username to query (default: elijah7x)",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=default_readme,
        help=f"Path to README.md (default: {default_readme})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch data and render updates without writing README.md",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    args = parse_args(argv)
    readme_path: Path = args.readme

    try:
        if not readme_path.is_file():
            raise FileNotFoundError(f"README not found: {readme_path}")

        original = readme_path.read_text(encoding="utf-8")
        # Validate required markers before making network requests.
        update_readme_content(original, "", "")
        token = resolve_token()
        repos = fetch_repositories(args.user, token)
        stats_text, table_html = build_profile_sections(args.user, repos)
        updated = update_readme_content(original, stats_text, table_html)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    changed = updated != original
    if args.dry_run:
        status = "would update" if changed else "no changes"
        print(f"[dry-run] {readme_path} ({status})")
        print(f"Stats: {stats_text}")
        print(f"Table: {table_html}")
        return 0

    if changed:
        readme_path.write_text(updated, encoding="utf-8")
        print(f"Updated {readme_path}")
    else:
        print(f"No changes to {readme_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
