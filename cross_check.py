"""Compare file contents of this pack against other public task packs.

This checker compares hashes of content files (evidence/, .git/, caches and
node_modules excluded).  Labels are used in reports instead of filesystem
paths, so evidence can be published without local paths.

Usage:
    python cross_check.py --root . --other 9836=../clawhunt-9836 --other 10718=../clawhunt-10718
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

SKIP_DIRS = {".git", "evidence", "__pycache__", ".pytest_cache", "node_modules"}


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect(root: Path) -> dict[str, str]:
    root = root.resolve()
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        result[relative.as_posix()] = sha_file(path)
    return result


def parse_other(value: str) -> tuple[str, Path]:
    if "=" in value:
        label, raw_path = value.split("=", 1)
        return label, Path(raw_path).resolve()
    path = Path(value).resolve()
    return path.name, path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--other", action="append", required=True, help="LABEL=PATH")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    ours = collect(Path(args.root))
    by_hash: dict[str, list[str]] = {}
    for path, digest in ours.items():
        by_hash.setdefault(digest, []).append(path)

    lines = [
        "GLASSHOUSE CROSS-CHECK (content files; evidence/ and caches excluded)",
        f"our content files: {len(ours)}",
        "",
    ]
    total_matches = 0
    for raw in args.other:
        label, other_root = parse_other(raw)
        if not other_root.is_dir():
            lines.append(f"{label}: MISSING DIRECTORY ({label})")
            continue
        theirs = collect(other_root)
        matches = []
        for path, digest in theirs.items():
            if digest in by_hash:
                for our_path in by_hash[digest]:
                    matches.append((our_path, path))
        total_matches += len(matches)
        lines.append(f"{label}: {len(theirs)} content files, identical content hashes: {len(matches)}")
        for our_path, their_path in matches:
            lines.append(f"  ours: {our_path}  <->  {label}: {their_path}")
    lines.append("")
    lines.append(f"TOTAL identical content file pairs: {total_matches}")
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
    return 0 if total_matches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
