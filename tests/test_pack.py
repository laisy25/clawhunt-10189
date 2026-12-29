"""Static, integrity and independent-oracle checks for the delivered task pack."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from scripts import rubric_lint
from verifier import oracle

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    "README.md",
    "brief.md",
    "brief/README.md",
    "brief/round-1.md",
    "brief/feedback-1.md",
    "brief/feedback-2.md",
    "rubric.md",
    "SOURCES_AND_LICENSES.md",
    "LICENSE",
    "LICENSE-DOCS.md",
    "identify.py",
    "cross_check.py",
    "requirements.txt",
    "pytest.ini",
    "docs/TRACEABILITY.md",
    "input/README.md",
    "input/VISUAL_SPEC.md",
    "input/levels.json",
    "input/config.json",
    "input/tokens.json",
    "input/render_reference.py",
    "input/SHA256SUMS",
    "input/reference/level-1-desktop.png",
    "input/reference/level-1-mobile.png",
    "input/reference/level-2-hint.png",
    "input/reference/win-state.png",
    "reference/README.md",
    "reference/index.html",
    "reference/styles.css",
    "reference/data/levels.json",
    "reference/data/config.json",
    "reference/data/tokens.json",
    "reference/data/manifest.json",
    "reference/src/rules.js",
    "reference/src/render.js",
    "reference/src/main.js",
    "reference/src/progress.js",
    "reference/tests/rules.test.mjs",
    "reference/tests/progress.test.mjs",
    "verifier/oracle.py",
    "verifier/README.md",
    "verifier/mutants/apply_mutants.py",
    "verifier/mutants/README.md",
    "scripts/clean_run.py",
    "scripts/static_server.py",
    "scripts/sync_data.py",
    "scripts/rubric_lint.py",
    "scripts/hash_repo.py",
    "tests/README.md",
    "tests/conftest.py",
    "tests/helpers.py",
    "tests/scenarios.json",
    "tests/test_browser.py",
    "tests/test_pack.py",
    "evidence/INDEX.md",
    "evidence/environment.txt",
    "evidence/tests.txt",
    "evidence/firefox-smoke.txt",
    "evidence/node-tests.txt",
    "evidence/oracle.txt",
    "evidence/oracle.json",
    "evidence/mutants.txt",
    "evidence/mutants.json",
    "evidence/clean-run.txt",
    "evidence/reference-images.txt",
    "evidence/identify.txt",
    "evidence/identify.json",
    "evidence/cross-check.txt",
    "evidence/rubric-lint.txt",
    "evidence/sha256sums.txt",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:26]
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_required_files_exist_and_are_non_empty():
    missing = [name for name in REQUIRED if not (ROOT / name).exists()]
    assert missing == []
    empty = [
        name
        for name in REQUIRED
        if (ROOT / name).is_file() and (ROOT / name).stat().st_size == 0
    ]
    assert empty == []
    for name in [
        "evidence/screenshots/level-1-desktop.png",
        "evidence/screenshots/level-1-mobile.png",
        "evidence/screenshots/level-2-hint.png",
        "evidence/screenshots/win-state.png",
    ]:
        assert (ROOT / name).is_file() and (ROOT / name).stat().st_size > 1000


def test_reference_data_is_byte_identical_to_input_and_manifest_matches():
    manifest = json.loads((ROOT / "reference" / "data" / "manifest.json").read_text(encoding="utf-8"))
    for name in ("levels.json", "config.json", "tokens.json"):
        source = (ROOT / "input" / name).read_bytes()
        copy = (ROOT / "reference" / "data" / name).read_bytes()
        assert copy == source, name
        entry = manifest["files"][name]
        assert entry["sha256"] == hashlib.sha256(source).hexdigest()
        assert entry["bytes"] == len(source)


def test_reference_images_have_expected_dimensions():
    expected = {
        "level-1-desktop.png": (1440, 900),
        "level-1-mobile.png": (390, 844),
        "level-2-hint.png": (1440, 900),
        "win-state.png": (1440, 900),
    }
    for name, size in expected.items():
        assert png_size(ROOT / "input" / "reference" / name) == size


def test_input_hash_manifest_covers_assets_and_matches():
    path = ROOT / "input" / "SHA256SUMS"
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) >= 10
    verified = 0
    for line in lines:
        parts = line.split()
        assert len(parts) == 2, line
        digest, relative = parts
        target = ROOT / relative
        assert target.is_file(), relative
        assert sha256_file(target) == digest, relative
        verified += 1
    assert verified >= 10


def test_reference_runtime_has_no_external_asset_references():
    files = [
        "reference/index.html",
        "reference/styles.css",
        "reference/src/main.js",
        "reference/src/render.js",
        "reference/src/rules.js",
        "reference/src/progress.js",
    ]
    patterns = [
        re.compile(r"""(?:src|href)\s*=\s*["']https?://"""),
        re.compile(r"""url\(\s*["']?https?://"""),
        re.compile(r"""fetch\(\s*["']https?://"""),
    ]
    for name in files:
        text = (ROOT / name).read_text(encoding="utf-8")
        for pattern in patterns:
            assert not pattern.search(text), f"{name} references an external asset"
    html = (ROOT / "reference" / "index.html").read_text(encoding="utf-8")
    assert "http://127.0.0.1" not in html
    assert "file://" not in html


def test_sources_disclose_origin_license_and_ai_role():
    text = (ROOT / "SOURCES_AND_LICENSES.md").read_text(encoding="utf-8")
    for needle in ["MIT", "CC BY 4.0", "训练", "评测", "改写", "AI", "虚构", "无真人"]:
        assert needle in text, needle
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "AI" in readme and "虚构" in readme
    assert "MIT" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    docs_license = (ROOT / "LICENSE-DOCS.md").read_text(encoding="utf-8")
    assert "CC BY 4.0" in docs_license or "Creative Commons Attribution 4.0" in docs_license


def test_rubric_has_30_binary_items_100_weight_8_gates_and_traceability():
    errors, rows = rubric_lint.lint(ROOT)
    assert errors == []
    assert len(rows) == 30
    assert sum(row["weight"] for row in rows) == 100
    assert sum(1 for row in rows if row["gate"]) == 8
    categories = {}
    for row in rows:
        categories[row["category"]] = categories.get(row["category"], 0) + 1
    assert categories == {"视觉": 8, "功能": 12, "定量": 6, "交付合规": 4}


def test_oracle_validates_all_levels_and_optima(oracle_levels):
    assert [level.id for level in oracle_levels] == ["L1", "L2", "L3"]
    assert [level.optimal().turns for level in oracle_levels] == [85, 104, 144]
    for level in oracle_levels:
        assert oracle.validate_level(level) == []


def test_scenario_fixtures_match_current_rules(oracle_levels, scenarios):
    by_id = {level.id: level for level in oracle_levels}
    no_route = scenarios["no_route"]
    level = by_id[no_route["level"]]
    state = level.initial_state()
    for action in no_route["actions"]:
        step = level.apply(state, action)
        assert step.ok and not step.caught
        state = step.state
    assert state.cuts == 0
    assert level.solve(state) is None
    for level_id, actions in scenarios["caught"].items():
        level = by_id[level_id]
        state = level.initial_state()
        caught = False
        for action in actions:
            step = level.apply(state, action)
            assert step.ok
            state = step.state
            if step.caught:
                caught = True
                break
        assert caught, f"caught fixture {level_id} does not collide"


def test_evidence_reports_and_license_hashes_are_present():
    for name in ["tests.txt", "node-tests.txt", "firefox-smoke.txt", "clean-run.txt", "mutants.txt", "oracle.txt"]:
        text = (ROOT / "evidence" / name).read_text(encoding="utf-8")
        assert len(text.strip()) > 20, name
    mutants = json.loads((ROOT / "evidence" / "mutants.json").read_text(encoding="utf-8"))
    assert mutants["caught"] == mutants["total"] == 10
    oracle_doc = json.loads((ROOT / "evidence" / "oracle.json").read_text(encoding="utf-8"))
    assert oracle_doc["all_valid"] is True
    assert [item["optimal_turns"] for item in oracle_doc["levels"]] == [85, 104, 144]


def test_node_self_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js 20+ is not installed; run the documented node --test command on a verification machine")
    completed = subprocess.run(
        [node, "--test", "reference/tests/rules.test.mjs", "reference/tests/progress.test.mjs"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "fail 0" in completed.stdout
