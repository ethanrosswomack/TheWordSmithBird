#!/usr/bin/env python3

from __future__ import annotations

import os
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable


class RefExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        for key in ("href", "src"):
            value = attr_map.get(key)
            if value:
                self.refs.append(value)


def is_local_ref(ref: str) -> bool:
    lower = ref.lower()
    return not (
        lower.startswith("#")
        or lower.startswith("http://")
        or lower.startswith("https://")
        or lower.startswith("mailto:")
        or lower.startswith("tel:")
        or lower.startswith("data:")
        or lower.startswith("javascript:")
    )


def strip_query_fragment(ref: str) -> str:
    ref = ref.split("#", 1)[0]
    ref = ref.split("?", 1)[0]
    return ref


@dataclass(frozen=True)
class MissingRef:
    source_html: str
    raw_ref: str
    resolved_path: str


def iter_html_files(root: Path) -> Iterable[Path]:
    yield from root.rglob("*.html")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]

    html_files = list(iter_html_files(repo_root))
    missing: list[MissingRef] = []
    counters = Counter()

    for html_path in html_files:
        try:
            text = html_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        parser = RefExtractor()
        parser.feed(text)

        for raw_ref in parser.refs:
            if not is_local_ref(raw_ref):
                continue

            raw_ref = strip_query_fragment(raw_ref)
            if not raw_ref:
                continue

            counters["local_refs_total"] += 1

            if raw_ref.lower().startswith("joplin://"):
                counters["joplin_refs"] += 1
                continue

            resolved = (html_path.parent / raw_ref).resolve()
            try:
                resolved.relative_to(repo_root)
            except ValueError:
                counters["refs_outside_repo"] += 1
                missing.append(
                    MissingRef(
                        source_html=str(html_path.relative_to(repo_root)),
                        raw_ref=raw_ref,
                        resolved_path=str(resolved),
                    )
                )
                continue

            if not resolved.exists():
                missing.append(
                    MissingRef(
                        source_html=str(html_path.relative_to(repo_root)),
                        raw_ref=raw_ref,
                        resolved_path=str(resolved.relative_to(repo_root)),
                    )
                )

    counters["html_files"] = len(html_files)
    counters["missing_local_refs"] = len(missing)

    exts = {
        "image": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"},
        "audio": {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg"},
        "video": {".mp4", ".mov", ".mkv", ".webm"},
    }

    existing_media = defaultdict(list)
    for category, extensions in exts.items():
        for p in repo_root.rglob("*"):
            if p.is_file() and p.suffix.lower() in extensions:
                existing_media[category].append(str(p.relative_to(repo_root)))

    print(f"repo_root: {repo_root}")
    print(f"html_files: {counters['html_files']}")
    print(f"local_refs_total: {counters['local_refs_total']}")
    print(f"joplin_refs (non-web): {counters['joplin_refs']}")
    print(f"refs_outside_repo: {counters['refs_outside_repo']}")
    print(f"missing_local_refs: {counters['missing_local_refs']}")

    missing_by_ext = Counter()
    for m in missing:
        missing_by_ext[Path(m.raw_ref).suffix.lower() or "(no ext)"] += 1

    if missing:
        print("\nmissing breakdown (by extension):")
        for ext, count in missing_by_ext.most_common():
            print(f"- {ext}: {count}")

        print("\nmissing examples:")
        for m in missing[:30]:
            print(f"- {m.source_html} -> {m.raw_ref} (resolved {m.resolved_path})")

    print("\nmedia files present in repo:")
    for category in ("image", "audio", "video"):
        files = sorted(existing_media.get(category, []))
        print(f"- {category}: {len(files)}")
        for f in files[:10]:
            print(f"  - {f}")
        if len(files) > 10:
            print("  - ...")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
