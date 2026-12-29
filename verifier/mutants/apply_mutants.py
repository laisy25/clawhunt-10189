"""Apply 10 semantic mutants to a temporary copy and check each is caught.

Each mutant changes one rule (or one data copy) while leaving valid syntax.  A
designated Node or pytest check must fail on the mutant; baseline results are
already recorded in evidence/.  The mutation runner never edits the working
tree.

Usage:
    python verifier/mutants/apply_mutants.py --out evidence/mutants.json --txt evidence/mutants.txt
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MUTANTS = [
    {
        "id": "M01",
        "title": "出口不校验夜光兰即可进入",
        "file": "reference/src/rules.js",
        "old": '    if (ch === "E" && state.mask !== runtime.allMask) return invalid("exit-locked");\n',
        "new": "    // MUTANT M01: exit-lock check removed\n",
        "check": {
            "kind": "node",
            "pattern": "出口通关前锁住",
            "file": "reference/tests/rules.test.mjs",
            "description": "Node: 出口未集齐三盆兰时不可进入",
        },
    },
    {
        "id": "M02",
        "title": "剪藤次数用完后仍可进入枯枝",
        "file": "reference/src/rules.js",
        "old": '      if (cuts <= 0) return invalid("no-cut");\n',
        "new": "      // MUTANT M02: cut limit removed\n",
        "check": {
            "kind": "node",
            "pattern": "枯枝首次进入",
            "file": "reference/tests/rules.test.mjs",
            "description": "Node: 无剪藤次数时枯枝视为墙",
        },
    },
    {
        "id": "M03",
        "title": "单向藤帘忽略进入方向",
        "file": "reference/src/rules.js",
        "old": '    if (ow >= 0 && ow !== actionIndex) return invalid("oneway");\n',
        "new": "    // MUTANT M03: one-way entry check removed\n",
        "check": {
            "kind": "node",
            "pattern": "单向藤帘",
            "file": "reference/tests/rules.test.mjs",
            "description": "Node: 单向藤帘只接受箭头方向进入",
        },
    },
    {
        "id": "M04",
        "title": "等待时巡逻不前进（相位推进错误）",
        "file": "reference/src/rules.js",
        "old": '  if (action === "W") {\n    const tmod = (state.tmod + 1) % runtime.cycle;\n',
        "new": '  if (action === "W") {\n    const tmod = state.tmod; // MUTANT M04\n',
        "check": {
            "kind": "node",
            "pattern": "等候消耗一回合并让巡逻前进",
            "file": "reference/tests/rules.test.mjs",
            "description": "Node: 等待消耗一回合并推进追迹",
        },
    },
    {
        "id": "M05",
        "title": "引路成功不扣次数",
        "file": "reference/src/main.js",
        "old": "    hintCharges -= 1;\n",
        "new": "    // MUTANT M05: hint charge not consumed\n",
        "check": {
            "kind": "pytest",
            "node_id": "tests/test_browser.py::test_hint_matches_oracle_and_consumes_one_charge",
            "description": "Playwright: 引路成功后剩余次数应减一",
        },
    },
    {
        "id": "M06",
        "title": "更差成绩覆盖最佳",
        "file": "reference/src/progress.js",
        "old": "  const updated = !Number.isInteger(previous) || turns < previous;\n",
        "new": "  const updated = true; // MUTANT M06\n",
        "check": {
            "kind": "node",
            "pattern": "更好成绩更新",
            "file": "reference/tests/progress.test.mjs",
            "description": "Node: 更差成绩不得覆盖最佳",
        },
    },
    {
        "id": "M07",
        "title": "2 星阈值少 1 回合",
        "file": "reference/src/rules.js",
        "old": "  if (turns <= optimalTurns + runtime.star2Extra) return 2;\n",
        "new": "  if (turns <= optimalTurns + runtime.star2Extra - 1) return 2; // MUTANT M07\n",
        "check": {
            "kind": "node",
            "pattern": "评星阈值",
            "file": "reference/tests/rules.test.mjs",
            "description": "Node: 最优 +4 仍应为 2 星",
        },
    },
    {
        "id": "M08",
        "title": "引路求解忽略巡逻碰撞",
        "file": "reference/src/rules.js",
        "old": "      if (!result.ok || result.caught) continue;\n",
        "new": "      if (!result.ok) continue; // MUTANT M08\n",
        "check": {
            "kind": "node",
            "pattern": "hint 求解不会给出被巡逻抓住的路径",
            "file": "reference/tests/rules.test.mjs",
            "description": "Node: 引路路径必须逐步避开追迹",
        },
    },
    {
        "id": "M09",
        "title": "无安全路线时仍扣引路次数",
        "file": "reference/src/main.js",
        "old": '    if (!solution) {\n      hintMessage = "暂无安全路线：当前状态下已无法安全收齐夜光兰。可重开本关。";\n',
        "new": '    if (!solution) {\n      hintCharges = Math.max(0, hintCharges - 1); // MUTANT M09\n      hintMessage = "暂无安全路线：当前状态下已无法安全收齐夜光兰。可重开本关。";\n',
        "check": {
            "kind": "pytest",
            "node_id": "tests/test_browser.py::test_hint_no_route_does_not_consume_charge",
            "description": "Playwright: 无安全路线时不扣引路次数",
        },
    },
    {
        "id": "M10",
        "title": "参考数据副本偏离输入（且清单失配）",
        "file": "reference/data/levels.json",
        "old": '"name": "雨篱初径"',
        "new": '"name": "雨篱初径（改）"',
        "check": {
            "kind": "pytest",
            "node_id": "tests/test_pack.py::test_reference_data_is_byte_identical_to_input_and_manifest_matches",
            "description": "pytest: 副本必须与 input 字节一致且匹配清单",
        },
    },
]


def sanitize(text: str, temp_root: Path) -> str:
    text = text.replace(str(temp_root), "<tmp>")
    text = re.sub(r"[A-Za-z]:\\\\Users\\\\[^\\\s]+", "<user>", text)
    text = re.sub(r"[A-Za-z]:\\Users\\[^\\\s]+", "<user>", text)
    return text


def copy_workspace(destination: Path) -> None:
    ignore = shutil.ignore_patterns(
        ".git", "evidence", "__pycache__", ".pytest_cache", "node_modules", "project_work"
    )
    shutil.copytree(ROOT, destination, ignore=ignore)


def apply_patch(repo: Path, mutant: dict) -> None:
    path = repo / mutant["file"]
    text = path.read_text(encoding="utf-8")
    count = text.count(mutant["old"])
    if count != 1:
        raise RuntimeError(f"{mutant['id']}: expected exactly one patch site in {mutant['file']}, found {count}")
    path.write_text(text.replace(mutant["old"], mutant["new"], 1), encoding="utf-8", newline="\n")


def run_check(repo: Path, check: dict) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env.pop("PYTEST_ADDOPTS", None)
    if check["kind"] == "node":
        node = shutil.which("node")
        if node is None:
            raise RuntimeError("node is not available")
        command = [
            node,
            "--test",
            "--test-name-pattern",
            check["pattern"],
            check["file"],
        ]
    else:
        env["GLASSHOUSE_BROWSER"] = "chromium"
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:asyncio",
            check["node_id"],
        ]
    return subprocess.run(
        command,
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="")
    parser.add_argument("--txt", default="")
    args = parser.parse_args()

    results = []
    for mutant in MUTANTS:
        temp_root = Path(tempfile.mkdtemp(prefix="glasshouse-mut-"))
        repo = temp_root / "repo"
        try:
            copy_workspace(repo)
            apply_patch(repo, mutant)
            completed = run_check(repo, mutant["check"])
            output = sanitize((completed.stdout or "") + (completed.stderr or ""), temp_root)
            infra = any(
                marker in output
                for marker in ("SyntaxError", "IndentationError", "ModuleNotFoundError", "ImportError", "ERR_MODULE_NOT_FOUND")
            )
            caught = completed.returncode != 0 and not infra
            excerpt_lines = [line for line in output.splitlines() if line.strip()][-8:]
            entry = {
                "id": mutant["id"],
                "title": mutant["title"],
                "file": mutant["file"],
                "check": mutant["check"]["description"],
                "patch": {
                    "old": mutant["old"].strip(),
                    "new": mutant["new"].strip(),
                },
                "caught": caught,
                "returncode": completed.returncode,
                "syntax_or_import_hint": infra,
                "excerpt": "\n".join(excerpt_lines),
            }
            results.append(entry)
            print(
                f"{mutant['id']} {'CAUGHT' if caught else 'ESCAPED'}: {mutant['title']} "
                f"[{mutant['check']['description']}]",
                flush=True,
            )
        except Exception as error:  # keep the run diagnosable
            results.append(
                {
                    "id": mutant["id"],
                    "title": mutant["title"],
                    "file": mutant["file"],
                    "check": mutant["check"]["description"],
                    "caught": False,
                    "returncode": None,
                    "error": sanitize(str(error), temp_root),
                    "excerpt": "",
                }
            )
            print(f"{mutant['id']} ERROR: {error}", flush=True)
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

    caught = sum(1 for item in results if item["caught"])
    doc = {
        "total": len(results),
        "caught": caught,
        "all_caught": caught == len(results),
        "note": "每个变异体只改一处语义；由指定的 Node 或 Playwright 检查捕获。",
        "mutants": results,
    }
    summary_lines = [
        f"MUTANTS: {caught}/{len(results)} caught",
        "",
    ]
    for item in results:
        summary_lines.append(
            f"{item['id']} {'CAUGHT' if item['caught'] else 'ESCAPED'} | {item['title']} | {item['check']}"
        )
    summary = "\n".join(summary_lines) + "\n"
    print(summary)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if args.txt:
        out = Path(args.txt)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(summary, encoding="utf-8", newline="\n")
    return 0 if doc["all_caught"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
