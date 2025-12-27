#!/usr/bin/env python3

from __future__ import annotations

import os
import sys
import argparse
import csv
import urllib.error
import urllib.request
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
    parser = argparse.ArgumentParser(description="Audit local HTML refs + optional external media URLs.")
    parser.add_argument(
        "--check-media",
        action="store_true",
        help="Validate URLs in _resources/MEDIA.csv (tracks/audio only).",
    )
    parser.add_argument(
        "--media-csv",
        default="_resources/MEDIA.csv",
        help="Path to MEDIA.csv relative to repo root.",
    )
    args = parser.parse_args()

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

    media_rows_total = 0
    media_audio_rows = 0
    media_audio_ok = 0
    media_audio_missing = 0
    media_audio_errors = 0
    media_audio_examples: list[str] = []

    def check_url_exists(url: str) -> tuple[bool, str]:
        request = urllib.request.Request(url, method="HEAD")
        request.add_header("User-Agent", "TheWordSmithBird-audit/1.0")
        try:
            with urllib.request.urlopen(request, timeout=20) as resp:
                return 200 <= resp.status < 400, f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            if e.code == 405:
                range_request = urllib.request.Request(url, method="GET")
                range_request.add_header("Range", "bytes=0-0")
                range_request.add_header("User-Agent", "TheWordSmithBird-audit/1.0")
                try:
                    with urllib.request.urlopen(range_request, timeout=20) as resp:
                        return 200 <= resp.status < 400, f"GET+Range HTTP {resp.status}"
                except Exception as inner:
                    return False, f"GET+Range failed: {inner}"
            if e.code == 404:
                return False, "HTTP 404"
            return False, f"HTTP {e.code}"
        except Exception as e:
            return False, str(e)

    if args.check_media:
        media_path = repo_root / args.media_csv
        if not media_path.exists():
            print(f"\nMEDIA.csv not found: {args.media_csv}")
        else:
            try:
                raw = media_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception as e:
                print(f"\nFailed to read MEDIA.csv: {e}")
                raw = []

            data_lines = [ln for ln in raw if ln.strip() and not ln.lstrip().startswith("#")]
            if data_lines:
                reader = csv.DictReader(data_lines)
                for row in reader:
                    media_rows_total += 1
                    url = (row.get("url") or "").strip()
                    row_type = (row.get("type") or "").strip().lower()
                    if not url:
                        continue

                    is_audio = Path(url.split("?", 1)[0]).suffix.lower() in exts["audio"]
                    if row_type == "track" or is_audio:
                        media_audio_rows += 1
                        ok, reason = check_url_exists(url)
                        if ok:
                            media_audio_ok += 1
                        else:
                            if reason == "HTTP 404":
                                media_audio_missing += 1
                            else:
                                media_audio_errors += 1
                            if len(media_audio_examples) < 15:
                                sku = (row.get("sku") or "").strip()
                                title = (row.get("title") or "").strip()
                                media_audio_examples.append(f"{sku} {title} -> {url} ({reason})")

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

    if existing_media.get("audio"):
        print("\npolicy note: audio binaries should not be stored in this repo; use _resources/MEDIA.csv URLs instead.")

    if args.check_media:
        print("\nMEDIA.csv audio URL check:")
        print(f"- rows_total: {media_rows_total}")
        print(f"- audio_rows: {media_audio_rows}")
        print(f"- ok: {media_audio_ok}")
        print(f"- missing_404: {media_audio_missing}")
        print(f"- other_errors: {media_audio_errors}")
        if media_audio_examples:
            print("- examples:")
            for ex in media_audio_examples:
                print(f"  - {ex}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
