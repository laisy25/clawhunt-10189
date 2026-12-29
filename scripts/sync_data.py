"""把 input/ 的数据复制到 reference/data/，并写出 SHA-256 清单。

用法：python scripts/sync_data.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ("levels.json", "config.json", "tokens.json")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    src = ROOT / "input"
    dst = ROOT / "reference" / "data"
    dst.mkdir(parents=True, exist_ok=True)
    manifest = {
        "version": 1,
        "note": "reference/data 是 input/ 的副本；本清单由 scripts/sync_data.py 生成。",
        "files": {},
    }
    for name in FILES:
        text = (src / name).read_text(encoding="utf-8")
        (dst / name).write_text(text, encoding="utf-8", newline="\n")
        manifest["files"][name] = {
            "sha256": sha256_text(text),
            "bytes": len(text.encode("utf-8")),
        }
        print(f"{name}: {manifest['files'][name]['sha256']}")
    (dst / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
