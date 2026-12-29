"""Validate the 30-item yes/no rubric and its traceability coverage.

Usage: python scripts/rubric_lint.py [--root .]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROW = re.compile(
    r"^\|\s*([VFQD]\d+)\s*\|\s*(视觉|功能|定量|交付合规)\s*\|\s*(\d+)\s*\|\s*(是|否)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$"
)
EXPECTED_CATEGORIES = {"视觉": 8, "功能": 12, "定量": 6, "交付合规": 4}
EXPECTED_WEIGHTS = {"视觉": 22, "功能": 38, "定量": 25, "交付合规": 15}


def parse(root: Path) -> tuple[list[dict], list[str]]:
    path = root / "rubric.md"
    errors: list[str] = []
    if not path.exists():
        return [], ["rubric.md 不存在"]
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        match = ROW.match(line)
        if not match:
            # Only flag lines that look like an item row but are malformed.
            if re.match(r"^\|\s*[VFQD]\d+\s*\|", line):
                errors.append(f"rubric.md:{line_number}: 行格式不符合六列表格")
            continue
        item_id, category, weight, gate, criterion, method = match.groups()
        rows.append(
            {
                "id": item_id,
                "category": category,
                "weight": int(weight),
                "gate": gate == "是",
                "criterion": criterion,
                "method": method,
                "line": line_number,
            }
        )
    return rows, errors


def lint(root: Path) -> tuple[list[str], list[dict]]:
    rows, errors = parse(root)
    if len(rows) != 30:
        errors.append(f"rubric 条目数应为 30，实际 {len(rows)}")
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        errors.append("rubric 编号重复")
    for prefix, expected_range in (("V", 8), ("F", 12), ("Q", 6), ("D", 4)):
        found = sorted(int(item[1:]) for item in ids if item.startswith(prefix))
        expected = list(range(1, expected_range + 1))
        if found != expected:
            errors.append(f"{prefix} 组编号应为 {prefix}1–{prefix}{expected_range}，实际 {found}")
    by_category: dict[str, int] = {}
    weight_by_category: dict[str, int] = {}
    for row in rows:
        by_category[row["category"]] = by_category.get(row["category"], 0) + 1
        weight_by_category[row["category"]] = weight_by_category.get(row["category"], 0) + row["weight"]
        if "是" not in row["criterion"] or "否" not in row["criterion"]:
            errors.append(f"{row['id']}: 判据缺少明确的“是/否”")
        if "反例" not in row["method"]:
            errors.append(f"{row['id']}: 检查方法缺少反例")
        if "检查" not in row["method"] and "验证" not in row["method"]:
            errors.append(f"{row['id']}: 检查方法未说明如何检查")
        if not (1 <= row["weight"] <= 10):
            errors.append(f"{row['id']}: 权重应在 1–10")
    if by_category != EXPECTED_CATEGORIES:
        errors.append(f"类别数量应为 {EXPECTED_CATEGORIES}，实际 {by_category}")
    if weight_by_category != EXPECTED_WEIGHTS:
        errors.append(f"类别权重应为 {EXPECTED_WEIGHTS}，实际 {weight_by_category}")
    total_weight = sum(row["weight"] for row in rows)
    if total_weight != 100:
        errors.append(f"权重总和应为 100，实际 {total_weight}")
    gate_count = sum(1 for row in rows if row["gate"])
    if gate_count != 8:
        errors.append(f"阻断闸门应为 8 条，实际 {gate_count}")
    trace = root / "docs" / "TRACEABILITY.md"
    if not trace.exists():
        errors.append("docs/TRACEABILITY.md 不存在")
    else:
        text = trace.read_text(encoding="utf-8")
        for item_id in ids:
            if not re.search(rf"\b{re.escape(item_id)}\b", text):
                errors.append(f"TRACEABILITY.md 未覆盖 {item_id}")
    return errors, rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    errors, rows = lint(root)
    if errors:
        print("RUBRIC LINT FAILED")
        for error in errors:
            print("-", error)
        return 1
    gates = [row["id"] for row in rows if row["gate"]]
    print(
        f"RUBRIC LINT OK: {len(rows)} items, weight 100, "
        f"gates {len(gates)} ({', '.join(gates)}), categories "
        f"V=8 F=12 Q=6 D=4, traceability covers all IDs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
