"""Clean-environment run: copy reference/ to a temp dir, serve it, block non-local
network access, and play all three levels through the UI using the independent
oracle's shortest safe action sequences.

Usage:
    python scripts/clean_run.py
"""
from __future__ import annotations

import hashlib
import json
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

KEY = {"U": "ArrowUp", "R": "ArrowRight", "D": "ArrowDown", "L": "ArrowLeft", "W": "Space"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    config, levels = oracle.compile_inputs(ROOT)
    temp = Path(tempfile.mkdtemp(prefix="glasshouse-clean-"))
    try:
        # Only reference/ is copied.  The copy must run on its own data.
        shutil.copytree(ROOT / "reference", temp / "reference")
        # Verify the copied data still matches the shipped input before serving.
        for name in ("levels.json", "config.json", "tokens.json"):
            source = (ROOT / "input" / name).read_bytes()
            copied = (temp / "reference" / "data" / name).read_bytes()
            if source != copied:
                print(f"CLEAN RUN FAIL: data copy differs for {name}")
                return 1
        (temp / "reference" / "data").mkdir(exist_ok=True)
        print("clean copy: temporary directory (only reference/ copied)")
        print(f"reference data SHA-256 levels={sha256(temp / 'reference' / 'data' / 'levels.json')}")
        print(f"browser: chromium (Playwright {playwright_version()})")
        with StaticServer(temp) as server:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={"width": 1440, "height": 900},
                    reduced_motion="reduce",
                )
                external_requests: list[str] = []
                errors: list[str] = []
                failed: list[str] = []
                console_errors: list[str] = []
                page = context.new_page()
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.on("requestfailed", lambda req: failed.append(req.url))
                page.on(
                    "console",
                    lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
                )

                def route_handler(route):
                    url = route.request.url
                    if url.startswith(server.base_url) or url.startswith("data:"):
                        route.continue_()
                    else:
                        external_requests.append(url)
                        route.abort()

                page.route("**/*", route_handler)
                page.goto(server.base_url + "/reference/index.html?still=1", wait_until="networkidle")
                page.wait_for_selector('html[data-ready="1"]', timeout=15000)
                print("loaded:", page.get_by_test_id("level-title").inner_text())

                all_ok = True
                for index, level in enumerate(levels):
                    if index:
                        page.get_by_test_id(f"level-chip-{index}").click()
                        page.wait_for_selector(
                            f'html[data-level="{level.id}"][data-phase="playing"]', timeout=5000
                        )
                    optimal = level.optimal()
                    assert optimal is not None
                    for action in optimal.actions:
                        page.keyboard.press(KEY[action])
                    page.wait_for_selector('html[data-phase="won"]', timeout=10000)
                    turns = int(page.get_by_test_id("hud-turns").get_attribute("data-value"))
                    stars = page.get_by_test_id("win-stars").get_attribute("data-stars")
                    best = int(page.get_by_test_id("hud-best").get_attribute("data-value"))
                    ok = turns == optimal.turns and stars == "3" and best == optimal.turns
                    all_ok = all_ok and ok
                    print(
                        f"{level.id} {level.name}: optimal={optimal.turns} ui_turns={turns} "
                        f"stars={stars} best={best} {'OK' if ok else 'FAIL'}"
                    )
                    page.get_by_test_id("win-replay").click()
                    page.wait_for_selector('html[data-phase="playing"]', timeout=5000)

                print("external_requests:", external_requests)
                print("page_errors:", errors)
                print("console_errors:", console_errors)
                print("failed_requests:", failed)
                browser.close()
                if external_requests or errors or console_errors or failed or not all_ok:
                    print("CLEAN RUN FAIL")
                    return 1
                print("CLEAN RUN PASS")
                return 0
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def playwright_version() -> str:
    try:
        from importlib.metadata import version

        return version("playwright")
    except Exception:
        return "unknown"


if __name__ == "__main__":
    raise SystemExit(main())
