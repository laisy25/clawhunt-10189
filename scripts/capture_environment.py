"""Write evidence/environment.txt without local paths or usernames.

Usage: python scripts/capture_environment.py
"""
from __future__ import annotations

import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def package_version(name: str) -> str:
    try:
        return version(name)
    except Exception:
        return "not installed"


def browser_versions() -> list[str]:
    lines = []
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            for engine in ("chromium", "firefox"):
                try:
                    browser = getattr(playwright, engine).launch(headless=True)
                    lines.append(f"{engine}: {browser.version}")
                    browser.close()
                except Exception as error:
                    lines.append(f"{engine}: unavailable ({type(error).__name__})")
    except Exception as error:
        lines.append(f"playwright browser probe failed: {type(error).__name__}")
    return lines


def main() -> int:
    node_version = "not installed"
    try:
        node_version = subprocess.check_output(["node", "--version"], text=True).strip()
    except Exception:
        pass
    lines = [
        "GLASSHOUSE · 雨夜温室 · 提灯寻兰 — verification environment",
        f"os: {platform.system()} {platform.release()}",
        f"python: {sys.version.split()[0]}",
        f"node: {node_version}",
        f"pytest: {package_version('pytest')}",
        f"playwright: {package_version('playwright')}",
        "browsers:",
        *[f"  - {line}" for line in browser_versions()],
        "reference runtime: modern browser + local static HTTP server; no external network, no build step",
        "reference runtime dependencies: none (HTML + CSS + native ES modules + Canvas)",
        "verification dependencies are not redistributed: pytest, Playwright, Chromium/Firefox, Node",
    ]
    out = ROOT / "evidence" / "environment.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
