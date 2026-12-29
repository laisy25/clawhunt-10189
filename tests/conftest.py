"""Pytest fixtures: local server, Playwright browser/page factory, independent oracle."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.static_server import StaticServer  # noqa: E402
from verifier import oracle  # noqa: E402

BEST_KEY = "glasshouse-nightwatch.best.v1"


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def app_config() -> dict:
    return json.loads((ROOT / "input" / "config.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def oracle_levels() -> list:
    _config, levels = oracle.compile_inputs(ROOT)
    return levels


@pytest.fixture(scope="session")
def scenarios(app_config: dict) -> dict:
    raw = json.loads((ROOT / "tests" / "scenarios.json").read_text(encoding="utf-8"))
    no_route = raw["no_route"]
    return {
        "no_route": {
            "level": no_route["level"],
            "actions": no_route["actions"],
        },
        "caught": raw["caught"],
    }


@pytest.fixture(scope="session")
def server():
    srv = StaticServer(ROOT).start()
    yield srv.base_url
    srv.stop()


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(playwright_instance):
    name = os.environ.get("GLASSHOUSE_BROWSER", "chromium")
    engine = getattr(playwright_instance, name)
    instance = engine.launch(headless=True)
    yield instance
    instance.close()


@pytest.fixture
def make_page(browser, server):
    contexts = []

    def factory(
        *,
        viewport: dict | None = None,
        reduced_motion: str = "reduce",
        query: str = "?still=1",
        storage_seed: dict | None = None,
        block_storage: bool = False,
        touch: bool = False,
        device_scale_factor: int = 1,
    ):
        args = {
            "viewport": viewport or {"width": 1440, "height": 900},
            "device_scale_factor": device_scale_factor,
            "reduced_motion": reduced_motion,
        }
        if touch:
            args["has_touch"] = True
        context = browser.new_context(**args)
        if block_storage:
            context.add_init_script(
                """
                (() => {
                  const blocked = () => { throw new Error('storage blocked by test'); };
                  try { Object.defineProperty(Storage.prototype, 'getItem', { value: blocked, configurable: true }); } catch (e) {}
                  try { Object.defineProperty(Storage.prototype, 'setItem', { value: blocked, configurable: true }); } catch (e) {}
                })();
                """
            )
        elif storage_seed is not None:
            payload = json.dumps(json.dumps(storage_seed, ensure_ascii=False), ensure_ascii=False)
            context.add_init_script(
                "(() => { try { localStorage.setItem(%s, %s); } catch (e) {} })();"
                % (json.dumps(BEST_KEY), payload)
            )
        page = context.new_page()
        page.set_default_timeout(15000)
        logs = {"console": [], "errors": [], "failed": [], "requests": []}
        page.on(
            "console",
            lambda msg: logs["console"].append({"type": msg.type, "text": msg.text}),
        )
        page.on("pageerror", lambda err: logs["errors"].append(str(err)))
        page.on("requestfailed", lambda req: logs["failed"].append(f"{req.url} :: {req.failure}"))
        page.on("request", lambda req: logs["requests"].append(req.url))
        page.goto(server + "/reference/index.html" + query, wait_until="networkidle")
        page.wait_for_selector('html[data-ready="1"]', timeout=15000)
        contexts.append(context)
        return page, logs

    yield factory
    for context in contexts:
        context.close()
