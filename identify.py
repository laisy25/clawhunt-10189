"""Fingerprints for the Glasshouse task pack.

The key is built from the task brief (brief.md) and the three data files
(input/levels.json, input/config.json, input/tokens.json).  It is intended for
same-structure deduplication checks; cross_check.py covers packs with other
directory shapes.

Usage:
    python identify.py                 # JSON to stdout
    python identify.py --text          # human-readable
    python identify.py --compare ../another-pack
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

DATA_FILES = (
    "input/levels.json",
    "input/config.json",
    "input/tokens.json",
)


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compute(root: Path) -> dict:
    root = root.resolve()
    brief_path = root / "brief.md"
    missing = [str(path.relative_to(root)) for path in [brief_path, *[root / name for name in DATA_FILES]] if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing files: " + ", ".join(missing))
    brief_bytes = brief_path.read_bytes()
    files = {}
    data_accum = hashlib.sha256()
    for relative in [str(brief_path.relative_to(root)), *DATA_FILES]:
        path = root / relative
        raw = path.read_bytes()
        files[relative] = {"sha256": sha_bytes(raw), "bytes": len(raw)}
        if relative in DATA_FILES:
            data_accum.update(relative.encode("utf-8"))
            data_accum.update(b"\0")
            data_accum.update(raw)
            data_accum.update(b"\0")
    brief = sha_bytes(brief_bytes)
    data = data_accum.hexdigest()
    key = sha_bytes((brief + "\0" + data).encode("ascii"))
    return {
        "schema": "glasshouse-identify-v1",
        "title": "雨夜温室 · 提灯寻兰",
        "files": files,
        "brief": brief,
        "data": data,
        "key": key,
        "note": "brief=sha256(brief.md); data=sha256(sorted name+NUL+bytes+NUL over input/levels.json,config.json,tokens.json); key=sha256(brief+NUL+data).",
    }


def text_report(doc: dict) -> str:
    lines = [
        "Glasshouse · 雨夜温室 · 提灯寻兰",
        f"brief  {doc['brief']}",
        f"data   {doc['data']}",
        f"key    {doc['key']}",
        "",
        "files:",
    ]
    for name, meta in doc["files"].items():
        lines.append(f"{meta['sha256']}  {name}  ({meta['bytes']} bytes)")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--json", action="store_true", help="emit JSON (default)")
    parser.add_argument("--out", default="", help="write output to a file")
    parser.add_argument("--compare", default="")
    args = parser.parse_args()
    root = Path(args.root)
    doc = compute(root)
    if args.compare:
        other_root = Path(args.compare).resolve()
        try:
            other = compute(other_root)
        except FileNotFoundError as error:
            print(f"COMPARE UNRUNNABLE: {error}")
            print("This pack has a different structure; use cross_check.py for file-level comparison.")
            return 2
        same_brief = doc["brief"] == other["brief"]
        same_data = doc["data"] == other["data"]
        same_key = doc["key"] == other["key"]
        if same_brief or same_data or same_key:
            print(
                f"MATCH brief={same_brief} data={same_data} key={same_key} "
                f"other_brief={other['brief']} other_data={other['data']}"
            )
            return 1
        print("no identical brief/data/key fingerprint")
        print(f"ours  brief={doc['brief']} data={doc['data']} key={doc['key']}")
        print(f"other brief={other['brief']} data={other['data']} key={other['key']}")
        return 0
    if args.text:
        text = text_report(doc)
    else:
        text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    print(text, end="")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
