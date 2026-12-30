"""Build the publishable site: a picker page plus one folder per entry in sites.json.

Usage:
    python scripts/assemble_site.py    # writes _site/
"""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUG_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
REQUIRED_KEYS = ("slug", "title", "description", "source", "files")

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Data Flora</title>
  <style>
    body {{ margin: 0; font-family: system-ui, sans-serif; background: #f6f7f9; color: #1d2330; }}
    main {{ max-width: 760px; margin: 0 auto; padding: 48px 20px; }}
    ul {{ list-style: none; padding: 0; display: grid; gap: 16px;
         grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }}
    a {{ display: block; height: 100%; box-sizing: border-box; padding: 20px; background: #fff;
        border: 1px solid #dde1e8; border-radius: 10px; color: inherit; text-decoration: none; }}
    a:hover, a:focus-visible {{ border-color: #3b6fd4; }}
    h2 {{ margin: 0 0 8px; font-size: 1.1rem; }}
    p {{ margin: 0; color: #555e6e; }}
  </style>
</head>
<body>
  <main>
    <h1>Data Flora</h1>
    <p>Choose a site.</p>
    <ul>
{cards}
    </ul>
  </main>
</body>
</html>
"""

CARD = '      <li><a href="./{slug}/"><h2>{title}</h2><p>{description}</p></a></li>'


def load_sites(root: Path) -> list[dict]:
    """Read sites.json and fail loudly on anything that would publish a broken site."""
    sites = json.loads((root / "sites.json").read_text(encoding="utf-8"))
    if not sites:
        raise ValueError("sites.json lists no sites")

    seen: set[str] = set()
    for site in sites:
        missing = [key for key in REQUIRED_KEYS if not site.get(key)]
        if missing:
            raise ValueError(f"site entry {site.get('slug', '?')!r} is missing: {', '.join(missing)}")
        slug = site["slug"]
        if not SLUG_PATTERN.fullmatch(slug):
            raise ValueError(f"slug {slug!r} must be lowercase words joined by hyphens")
        if slug in seen:
            raise ValueError(f"slug {slug!r} is used twice")
        seen.add(slug)

        if "index.html" not in site["files"]:
            raise ValueError(f"site {slug!r} must publish an index.html")
        source = (root / site["source"]).resolve()
        expand_files(root, site)
    return sites


def expand_files(root: Path, site: dict) -> list[str]:
    """Turn a site's file list (names or patterns like sheets/*.jpg) into real files."""
    slug = site["slug"]
    source = (root / site["source"]).resolve()
    if not source.is_relative_to(root.resolve()):
        raise ValueError(f"site {slug!r}: source folder is outside the repository")
    names: list[str] = []
    for pattern in site["files"]:
        if pattern.startswith("/") or ".." in Path(pattern).parts:
            raise ValueError(f"site {slug!r}: {pattern!r} is outside its source folder")
        matches = sorted(path for path in source.glob(pattern) if path.is_file())
        if not matches:
            raise ValueError(f"site {slug!r}: {site['source']}/{pattern} does not exist")
        for path in matches:
            if not path.resolve().is_relative_to(source):
                raise ValueError(f"site {slug!r}: {pattern!r} is outside its source folder")
            names.append(path.relative_to(source).as_posix())
    return names


def render_picker(sites: list[dict]) -> str:
    cards = "\n".join(
        CARD.format(
            slug=site["slug"],
            title=html.escape(site["title"]),
            description=html.escape(site["description"]),
        )
        for site in sites
    )
    return PAGE.format(cards=cards)


def assemble(root: Path, output: Path) -> None:
    sites = load_sites(root)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for site in sites:
        for name in expand_files(root, site):
            target = output / site["slug"] / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / site["source"] / name, target)
    (output / "index.html").write_text(render_picker(sites), encoding="utf-8")


if __name__ == "__main__":
    assemble(ROOT, ROOT / "_site")
    print("Written _site/")
