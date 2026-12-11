#!/usr/bin/env python3
"""Sync upstream nightly config.yaml into music_assistant/config.yaml.

Preserves our custom add-on identity (name, slug, arch, image) while tracking
upstream nightly version and any metadata/schema/permission changes.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def extract_version(yaml_text: str) -> str:
    """Extract the top-level `version:` value from a Home Assistant config.yaml."""
    match = re.search(r"^version:\s*([^\s#]+)", yaml_text, re.MULTILINE)
    if not match:
        raise ValueError("Could not find top-level 'version:' in config.yaml")
    return match.group(1).strip().strip("\"'")


def rewrite_config(
    upstream_yaml: str,
    *,
    name: str,
    slug: str,
    version: str,
    image: str,
    archs: list[str],
) -> str:
    """Rewrite specific top-level keys while preserving all other upstream lines."""
    replacements: dict[str, list[str]] = {
        "name": [f"name: {name}\n"],
        "version": [f"version: {version}\n"],
        "slug": [f"slug: {slug}\n"],
        "arch": ["arch:\n", *(f"  - {a}\n" for a in archs)],
        "image": [f"image: {image}\n"],
    }

    lines = upstream_yaml.splitlines(keepends=True)
    out: list[str] = []
    seen: set[str] = set()
    i = 0

    while i < len(lines):
        line = lines[i]
        m = re.match(r"^([A-Za-z0-9_-]+):", line)
        if m and m.group(1) in replacements:
            key = m.group(1)
            out.extend(replacements[key])
            seen.add(key)
            i += 1
            # Skip any indented continuation lines belonging to this top-level key
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or lines[i].strip() == ""):
                # Keep blank lines only if the next non-blank line is a new top-level key
                if lines[i].strip() == "":
                    out.append(lines[i])
                    i += 1
                    break
                i += 1
            continue

        out.append(line)
        i += 1

    missing = set(replacements) - seen
    if missing:
        raise ValueError(f"Expected top-level keys missing from upstream config.yaml: {sorted(missing)}")

    return "".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_ver = subparsers.add_parser("version", help="Print version from a config.yaml file")
    p_ver.add_argument("path", type=Path)

    p_sync = subparsers.add_parser("sync", help="Generate music_assistant/config.yaml from upstream")
    p_sync.add_argument("--upstream", type=Path, required=True)
    p_sync.add_argument("--output", type=Path, required=True)
    p_sync.add_argument("--version", required=True)
    p_sync.add_argument("--image", required=True)
    p_sync.add_argument("--name", default="Music Assistant")
    p_sync.add_argument("--slug", default="music_assistant")
    p_sync.add_argument("--arch", action="append", default=[])

    args = parser.parse_args()

    if args.command == "version":
        print(extract_version(args.path.read_text(encoding="utf-8")))
        return 0

    if args.command == "sync":
        archs = args.arch or ["amd64"]
        rendered = rewrite_config(
            args.upstream.read_text(encoding="utf-8"),
            name=args.name,
            slug=args.slug,
            version=args.version,
            image=args.image,
            archs=archs,
        )
        args.output.write_text(rendered, encoding="utf-8")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
