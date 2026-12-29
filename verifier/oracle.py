"""雨夜温室 · 提灯寻兰 —— 独立验收 oracle。

只读 input/levels.json、input/config.json；不 import、不读取 reference/ 的实现。
规则与题面一致：回合制；合法操作消耗一回合并让巡逻沿闭环前进一格；回合末按坐标判碰撞；
出口需集齐三盆夜光兰；枯枝首入消耗一次剪藤；单向藤帘只允许按箭头方向进入。

命令行：
    python verifier/oracle.py --root . --out evidence/oracle.json --txt evidence/oracle.txt
"""

from __future__ import annotations

import argparse
import json
import math
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

ACTIONS = ("W", "U", "R", "D", "L")
ACTION_LABEL = {"U": "上", "R": "右", "D": "下", "L": "左", "W": "停"}
DELTA = {"U": (0, -1), "R": (1, 0), "D": (0, 1), "L": (-1, 0)}
ONE_WAY = {"^": "U", ">": "R", "v": "D", "<": "L"}

POS_BITS = 9
MASK_BITS = 3
CUTS_BITS = 2
BREAKS_BITS = 3
TIME_BITS = 5
POS_MOD = 1 << POS_BITS
MASK_MOD = 1 << MASK_BITS
CUTS_MOD = 1 << CUTS_BITS
BREAKS_MOD = 1 << BREAKS_BITS
TIME_MOD = 1 << TIME_BITS


def pack_state(pos: int, mask: int, cuts: int, breaks: int, tmod: int) -> int:
    return (
        (pos & (POS_MOD - 1))
        | ((mask & (MASK_MOD - 1)) << POS_BITS)
        | ((cuts & (CUTS_MOD - 1)) << (POS_BITS + MASK_BITS))
        | ((breaks & (BREAKS_MOD - 1)) << (POS_BITS + MASK_BITS + CUTS_BITS))
        | ((tmod & (TIME_MOD - 1)) << (POS_BITS + MASK_BITS + CUTS_BITS + BREAKS_BITS))
    )


def unpack_state(key: int) -> tuple[int, int, int, int, int]:
    pos = key & (POS_MOD - 1)
    mask = (key >> POS_BITS) & (MASK_MOD - 1)
    cuts = (key >> (POS_BITS + MASK_BITS)) & (CUTS_MOD - 1)
    breaks = (key >> (POS_BITS + MASK_BITS + CUTS_BITS)) & (BREAKS_MOD - 1)
    tmod = (key >> (POS_BITS + MASK_BITS + CUTS_BITS + BREAKS_BITS)) & (TIME_MOD - 1)
    return pos, mask, cuts, breaks, tmod


@dataclass(frozen=True)
class State:
    """公开状态。turns 是已发生的回合计，不进入搜索键。"""

    pos: int
    mask: int
    cuts: int
    breaks: int
    tmod: int
    turns: int = 0

    def as_tuple(self) -> tuple[int, int, int, int, int]:
        return (self.pos, self.mask, self.cuts, self.breaks, self.tmod)


@dataclass(frozen=True)
class Step:
    ok: bool
    state: State | None = None
    caught: bool = False
    won: bool = False
    cut: bool = False
    orchid: int = -1
    reason: str = ""


@dataclass(frozen=True)
class SolveResult:
    actions: tuple[str, ...]

    @property
    def turns(self) -> int:
        return len(self.actions)


@dataclass
class Patrol:
    id: str
    name: str
    loop: list[int]
    phase: int


@dataclass
class OracleLevel:
    id: str
    name: str
    subtitle: str
    cols: int
    rows: int
    tiles: str
    start: int
    exit: int
    orchid_bits: dict[int, int]
    breakable_bits: dict[int, int]
    one_way: dict[int, str]
    patrols: list[Patrol]
    cycle: int
    patrol_hit: list[bytearray]
    cut_charges: int
    hint_charges: int
    star2_extra: int
    hint_preview: int
    all_mask: int
    raw_map: list[str]

    def __post_init__(self) -> None:
        self._optimal: SolveResult | None | object = _UNSET

    def apply(self, state: State, action: str) -> Step:
        if action == "W":
            tmod = (state.tmod + 1) % self.cycle
            next_state = State(
                pos=state.pos,
                mask=state.mask,
                cuts=state.cuts,
                breaks=state.breaks,
                tmod=tmod,
                turns=state.turns + 1,
            )
            caught = self.patrol_hit[tmod][state.pos] == 1
            return Step(ok=True, state=next_state, caught=caught)
        if action not in DELTA:
            return Step(ok=False, reason="unknown")

        dx, dy = DELTA[action]
        x = (state.pos % self.cols) + dx
        y = (state.pos // self.cols) + dy
        if x < 0 or y < 0 or x >= self.cols or y >= self.rows:
            return Step(ok=False, reason="wall")
        pos = y * self.cols + x
        ch = self.tiles[pos]
        if ch == "#":
            return Step(ok=False, reason="wall")
        if ch == "E" and state.mask != self.all_mask:
            return Step(ok=False, reason="exit-locked")
        allowed = self.one_way.get(pos)
        if allowed is not None and allowed != action:
            return Step(ok=False, reason="oneway")

        cuts = state.cuts
        breaks = state.breaks
        cut = False
        bbit = self.breakable_bits.get(pos)
        if bbit is not None and not (breaks & (1 << bbit)):
            if cuts <= 0:
                return Step(ok=False, reason="no-cut")
            cuts -= 1
            breaks |= 1 << bbit
            cut = True

        mask = state.mask
        orchid = -1
        obit = self.orchid_bits.get(pos)
        if obit is not None and not (mask & (1 << obit)):
            mask |= 1 << obit
            orchid = obit

        tmod = (state.tmod + 1) % self.cycle
        next_state = State(pos, mask, cuts, breaks, tmod, state.turns + 1)
        caught = self.patrol_hit[tmod][pos] == 1
        won = (not caught) and pos == self.exit and mask == self.all_mask
        return Step(
            ok=True,
            state=next_state,
            caught=caught,
            won=won,
            cut=cut,
            orchid=orchid,
        )

    def initial_state(self) -> State:
        return State(self.start, 0, self.cut_charges, 0, 0, 0)

    def patrol_positions(self, turns: int) -> list[int]:
        tmod = turns % self.cycle
        out = []
        for patrol in self.patrols:
            out.append(patrol.loop[(patrol.phase + tmod) % len(patrol.loop)])
        return out

    def solve(self, state: State | None = None) -> SolveResult | None:
        if state is None:
            state = self.initial_state()
        if state.pos == self.exit and state.mask == self.all_mask:
            return SolveResult(())
        start_key = pack_state(*state.as_tuple())
        parent: dict[int, tuple[int, str] | None] = {start_key: None}
        queue: deque[int] = deque([start_key])
        while queue:
            key = queue.popleft()
            pos, mask, cuts, breaks, tmod = unpack_state(key)
            current = State(pos, mask, cuts, breaks, tmod, 0)
            for action in ACTIONS:
                step = self.apply(current, action)
                if not step.ok or step.caught:
                    continue
                assert step.state is not None
                next_key = pack_state(*step.state.as_tuple())
                if next_key in parent:
                    continue
                parent[next_key] = (key, action)
                if step.won:
                    actions: list[str] = []
                    trace = next_key
                    while True:
                        entry = parent.get(trace)
                        if entry is None:
                            break
                        prev_key, act = entry
                        actions.append(act)
                        trace = prev_key
                    actions.reverse()
                    return SolveResult(tuple(actions))
                queue.append(next_key)
        return None

    def optimal(self) -> SolveResult | None:
        if self._optimal is _UNSET:
            self._optimal = self.solve()
        return self._optimal  # type: ignore[return-value]

    def replay(self, actions: Iterable[str]) -> tuple[State, list[Step]]:
        state = self.initial_state()
        steps: list[Step] = []
        for action in actions:
            step = self.apply(state, action)
            if not step.ok or step.state is None:
                raise ValueError(f"非法动作 {action}: {step.reason}")
            state = step.state
            steps.append(step)
            if step.caught or step.won:
                break
        return state, steps


_UNSET = object()


def compile_inputs(root: Path) -> tuple[dict, list[OracleLevel]]:
    levels_path = root / "input" / "levels.json"
    config_path = root / "input" / "config.json"
    level_doc = json.loads(levels_path.read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))
    rules = config.get("rules", {})
    compiled = [compile_level(level, rules) for level in level_doc["levels"]]
    return config, compiled


def compile_level(level: dict, rules: dict) -> OracleLevel:
    cols = int(level["size"]["cols"])
    rows = int(level["size"]["rows"])
    raw_map = list(level["map"])
    if len(raw_map) != rows:
        raise ValueError(f"{level.get('id')}: map 行数不等于 rows")
    tiles_chars: list[str] = []
    start = exit_pos = -1
    orchid_bits: dict[int, int] = {}
    breakable_bits: dict[int, int] = {}
    one_way: dict[int, str] = {}
    for y, row in enumerate(raw_map):
        if len(row) != cols:
            raise ValueError(f"{level.get('id')}: 第 {y} 行长度 {len(row)} != {cols}")
        for x, ch in enumerate(row):
            pos = y * cols + x
            if ch == "S":
                if start >= 0:
                    raise ValueError(f"{level.get('id')}: 多个出生点")
                start = pos
            elif ch == "E":
                if exit_pos >= 0:
                    raise ValueError(f"{level.get('id')}: 多个出口")
                exit_pos = pos
            elif ch in "123456789":
                bit = int(ch) - 1
                if bit in orchid_bits.values():
                    raise ValueError(f"{level.get('id')}: 兰花编号重复")
                orchid_bits[pos] = bit
            elif ch == "B":
                if pos in breakable_bits:
                    raise ValueError(f"{level.get('id')}: 枯枝重复")
                breakable_bits[pos] = len(breakable_bits)
            elif ch in ONE_WAY:
                one_way[pos] = ONE_WAY[ch]
            elif ch not in "#.":
                raise ValueError(f"{level.get('id')}: 未知字符 {ch!r}")
            tiles_chars.append(ch)
    if start < 0:
        raise ValueError(f"{level.get('id')}: 缺少出生点")
    if exit_pos < 0:
        raise ValueError(f"{level.get('id')}: 缺少出口")
    if len(orchid_bits) != int(rules.get("orchidCount", 3)):
        raise ValueError(f"{level.get('id')}: 兰花数量不等于规则值")
    if cols * rows >= POS_MOD:
        raise ValueError("地图过大，超出状态编码")

    patrols: list[Patrol] = []
    for index, raw in enumerate(level.get("patrols", []) or []):
        loop_xy = raw.get("loop", [])
        if not isinstance(loop_xy, list) or len(loop_xy) < 2:
            raise ValueError(f"{level.get('id')}: 巡逻 {index} 闭环太短")
        loop: list[int] = []
        for pair in loop_xy:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError(f"{level.get('id')}: 巡逻坐标格式错误")
            x, y = int(pair[0]), int(pair[1])
            if not (0 <= x < cols and 0 <= y < rows):
                raise ValueError(f"{level.get('id')}: 巡逻越界")
            pos = y * cols + x
            if tiles_chars[pos] != ".":
                raise ValueError(
                    f"{level.get('id')}: 巡逻只能走地面 '.'，位于 ({x},{y}) 的是 {tiles_chars[pos]!r}"
                )
            if pos in loop:
                raise ValueError(f"{level.get('id')}: 巡逻闭环重复格")
            loop.append(pos)
        for i, pos in enumerate(loop):
            nxt = loop[(i + 1) % len(loop)]
            ax, ay = pos % cols, pos // cols
            bx, by = nxt % cols, nxt // cols
            if abs(ax - bx) + abs(ay - by) != 1:
                raise ValueError(f"{level.get('id')}: 巡逻闭环相邻格不相邻")
        phase_raw = raw.get("phase", 0)
        if not isinstance(phase_raw, int):
            raise ValueError(f"{level.get('id')}: 巡逻相位必须是整数")
        phase = phase_raw % len(loop)
        patrols.append(Patrol(raw.get("id", f"P{index + 1}"), raw.get("name", "守夜萤"), loop, phase))

    cycle = 1
    for patrol in patrols:
        cycle = math.lcm(cycle, len(patrol.loop))
    if cycle > TIME_MOD:
        raise ValueError(f"{level.get('id')}: 巡逻周期 {cycle} 超出状态编码")

    patrol_hit: list[bytearray] = []
    for t in range(cycle):
        hit = bytearray(cols * rows)
        for patrol in patrols:
            pos = patrol.loop[(patrol.phase + t) % len(patrol.loop)]
            hit[pos] = 1
        patrol_hit.append(hit)

    level_obj = OracleLevel(
        id=str(level.get("id", "")),
        name=str(level.get("name", "")),
        subtitle=str(level.get("subtitle", "")),
        cols=cols,
        rows=rows,
        tiles="".join(tiles_chars),
        start=start,
        exit=exit_pos,
        orchid_bits=orchid_bits,
        breakable_bits=breakable_bits,
        one_way=one_way,
        patrols=patrols,
        cycle=cycle,
        patrol_hit=patrol_hit,
        cut_charges=int(rules.get("cutCharges", 2)),
        hint_charges=int(rules.get("hintCharges", 2)),
        star2_extra=int(rules.get("star2Extra", 4)),
        hint_preview=int(rules.get("hintPreview", 3)),
        all_mask=(1 << int(rules.get("orchidCount", 3))) - 1,
        raw_map=raw_map,
    )
    return level_obj


def validate_level(level: OracleLevel) -> list[str]:
    problems: list[str] = []
    initial = level.initial_state()
    if level.patrol_hit[0][initial.pos]:
        problems.append("出生点在初始回合与巡逻重叠")
    if level.exit < 0:
        problems.append("出口缺失")
    if level.tiles[level.exit] != "E":
        problems.append("出口坐标不是 E")
    for bit in range(level.all_mask.bit_length()):
        if bit not in level.orchid_bits.values():
            problems.append(f"缺少兰花位 {bit + 1}")
    if not level.patrols:
        problems.append("没有巡逻（本题要求至少一条巡逻闭环）")
    if level.cut_charges < 0 or level.hint_charges < 0:
        problems.append("次数为负")
    if level.hint_preview < 1:
        problems.append("引路预览步数为 0")
    optimal = level.solve()
    if optimal is None:
        problems.append("关卡无安全通关解")
    return problems


def summarize(level: OracleLevel) -> dict:
    optimal = level.optimal()
    return {
        "id": level.id,
        "name": level.name,
        "size": {"cols": level.cols, "rows": level.rows},
        "patrols": [
            {"id": p.id, "name": p.name, "loop_length": len(p.loop), "phase": p.phase}
            for p in level.patrols
        ],
        "patrol_cycle": level.cycle,
        "orchids": len(level.orchid_bits),
        "breakables": len(level.breakable_bits),
        "one_way": len(level.one_way),
        "optimal_turns": optimal.turns if optimal else None,
        "optimal_actions": list(optimal.actions) if optimal else None,
        "validation": validate_level(level),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="")
    parser.add_argument("--txt", default="")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    config, levels = compile_inputs(root)
    docs = []
    lines = []
    for level in levels:
        summary = summarize(level)
        docs.append(summary)
        lines.append(
            f'{level.id} {level.name}: {level.cols}x{level.rows}, '
            f"optimal={summary['optimal_turns']} turns, "
            f"patrol_cycle={level.cycle}, validation={summary['validation'] or 'OK'}"
        )
        if summary["optimal_actions"]:
            lines.append("  path: " + "".join(summary["optimal_actions"]))
    doc = {
        "source": "verifier/oracle.py — 独立于 reference/ 的 Python 标准库实现",
        "config_rules": config.get("rules", {}),
        "levels": docs,
        "all_valid": all(not d["validation"] for d in docs),
    }
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.txt:
        path = Path(args.txt)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return 0 if doc["all_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
