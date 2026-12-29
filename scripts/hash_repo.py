"""Write evidence/sha256sums.txt for all non-evidence deliverable files.

Usage: python scripts/hash_repo.py
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "evidence", "__pycache__", ".pytest_cache", "node_modules"}


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    lines = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        lines.append(f"{sha_file(path)}  {relative.as_posix()}")
    out = ROOT / "evidence" / "sha256sums.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT).as_posix()} ({len(lines)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
