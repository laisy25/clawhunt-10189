"""Render the four reference PNGs from the reference implementation.

The reference is deterministic: the game state is turn-based, the page is opened
with ?still=1, transitions are disabled through prefers-reduced-motion, and no
random source is used.  `--check` renders into a temporary directory and
compares the bytes with the committed PNGs.

Usage:
    python input/render_reference.py            # write input/reference/*.png
    python input/render_reference.py --check    # verify byte-for-byte reproducibility
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.static_server import StaticServer  # noqa: E402
from verifier import oracle  # noqa: E402

OUT_DIR = ROOT / "input" / "reference"
KEY = {"U": "ArrowUp", "R": "ArrowRight", "D": "ArrowDown", "L": "ArrowLeft", "W": "Space"}
IMAGE_NAMES = (
    "level-1-desktop.png",
    "level-1-mobile.png",
    "level-2-hint.png",
    "win-state.png",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def settle(page) -> None:
    page.wait_for_selector('html[data-ready="1"]', timeout=15000)
    page.evaluate("document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true")
    page.evaluate("document.activeElement && document.activeElement.blur ? document.activeElement.blur() : null")


def render_all(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    _config, levels = oracle.compile_inputs(ROOT)
    win_actions = levels[0].optimal().actions
    with StaticServer(ROOT) as server:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)

            def context_for(width: int, height: int, *, mobile: bool = False):
                kwargs = {
                    "viewport": {"width": width, "height": height},
                    "device_scale_factor": 1,
                    "reduced_motion": "reduce",
                }
                if mobile:
                    kwargs.update({"is_mobile": True, "has_touch": True})
                return browser.new_context(**kwargs)

            ctx = context_for(1440, 900)
            page = ctx.new_page()
            page.goto(server.base_url + "/reference/index.html?still=1", wait_until="networkidle")
            settle(page)
            page.screenshot(path=str(out_dir / "level-1-desktop.png"), full_page=False)
            ctx.close()

            ctx = context_for(390, 844, mobile=True)
            page = ctx.new_page()
            page.goto(server.base_url + "/reference/index.html?still=1", wait_until="networkidle")
            settle(page)
            page.screenshot(path=str(out_dir / "level-1-mobile.png"), full_page=False)
            ctx.close()

            ctx = context_for(1440, 900)
            page = ctx.new_page()
            page.goto(server.base_url + "/reference/index.html?still=1&level=2", wait_until="networkidle")
            settle(page)
            page.get_by_test_id("hint-btn").click()
            page.wait_for_function(
                "document.querySelector('[data-testid=\"hint-actions\"]').dataset.actions.length > 0",
                timeout=5000,
            )
            page.evaluate("document.activeElement && document.activeElement.blur ? document.activeElement.blur() : null")
            page.screenshot(path=str(out_dir / "level-2-hint.png"), full_page=False)
            ctx.close()

            ctx = context_for(1440, 900)
            page = ctx.new_page()
            page.goto(server.base_url + "/reference/index.html?still=1", wait_until="networkidle")
            settle(page)
            for action in win_actions:
                page.keyboard.press(KEY[action])
            page.wait_for_selector('html[data-phase="won"]', timeout=8000)
            page.evaluate("document.activeElement && document.activeElement.blur ? document.activeElement.blur() : null")
            page.wait_for_timeout(120)
            page.screenshot(path=str(out_dir / "win-state.png"), full_page=False)
            ctx.close()

            browser.close()
    return [out_dir / name for name in IMAGE_NAMES]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="render to temp and compare with committed PNGs")
    args = parser.parse_args()

    if not args.check:
        paths = render_all(OUT_DIR)
        for path in paths:
            print(f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}")
        return 0

    temp = Path(tempfile.mkdtemp(prefix="glasshouse-ref-"))
    try:
        rendered = render_all(temp)
        mismatches = []
        for path in rendered:
            committed = OUT_DIR / path.name
            same = committed.is_file() and committed.read_bytes() == path.read_bytes()
            print(f"{'OK  ' if same else 'DIFF'} {path.name}  {sha256(path)}")
            if not same:
                mismatches.append(path.name)
        if mismatches:
            print(f"REFERENCE IMAGES DIFFER: {', '.join(mismatches)}")
            return 1
        print(f"REFERENCE IMAGES OK: {len(rendered)}/{len(rendered)} byte-identical")
        return 0
    finally:
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
