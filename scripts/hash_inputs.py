"""Write input/SHA256SUMS for all shipped input assets.

Usage: python scripts/hash_inputs.py
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "input/README.md",
    "input/VISUAL_SPEC.md",
    "input/config.json",
    "input/levels.json",
    "input/tokens.json",
    "input/render_reference.py",
    "input/reference/level-1-desktop.png",
    "input/reference/level-1-mobile.png",
    "input/reference/level-2-hint.png",
    "input/reference/win-state.png",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    lines = []
    for relative in FILES:
        target = ROOT / relative
        if not target.is_file():
            raise SystemExit(f"missing input asset: {relative}")
        lines.append(f"{sha256(target)}  {relative}")
    out = ROOT / "input" / "SHA256SUMS"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT).as_posix()} ({len(lines)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
