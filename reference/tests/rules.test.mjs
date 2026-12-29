import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  ACTIONS,
  compileLevel,
  initialState,
  applyAction,
  solve,
  optimalForLevel,
  starsFor,
} from "../src/rules.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DATA = path.join(HERE, "..", "data");
const config = JSON.parse(fs.readFileSync(path.join(DATA, "config.json"), "utf8"));
const levelsDoc = JSON.parse(fs.readFileSync(path.join(DATA, "levels.json"), "utf8"));
const runtimes = levelsDoc.levels.map((level) => compileLevel(level, config));
const runtimeById = Object.fromEntries(runtimes.map((runtime) => [runtime.id, runtime]));
const EXPECTED_OPTIMAL = { L1: 85, L2: 104, L3: 144 };

const DELTA = { U: [0, -1], R: [1, 0], D: [0, 1], L: [-1, 0] };

function stateAt(runtime, pos, overrides = {}) {
  return {
    pos,
    mask: 0,
    cuts: runtime.cutCharges,
    breaks: 0,
    tmod: 0,
    turns: 0,
    ...overrides,
  };
}

function sourceFor(runtime, targetPos, action) {
  const [dx, dy] = DELTA[action];
  const x = (targetPos % runtime.cols) - dx;
  const y = Math.floor(targetPos / runtime.cols) - dy;
  if (x < 0 || y < 0 || x >= runtime.cols || y >= runtime.rows) return -1;
  const pos = y * runtime.cols + x;
  return runtime.tiles[pos] === "#" ? -1 : pos;
}

function findPassableNeighbor(runtime, pos) {
  for (const action of Object.keys(DELTA)) {
    const [dx, dy] = DELTA[action];
    const x = (pos % runtime.cols) + dx;
    const y = Math.floor(pos / runtime.cols) + dy;
    if (x < 0 || y < 0 || x >= runtime.cols || y >= runtime.rows) continue;
    const next = y * runtime.cols + x;
    if (runtime.tiles[next] !== "#") return { action, pos: next };
  }
  return null;
}

function copyLevel(level) {
  return JSON.parse(JSON.stringify(level));
}

test("三关可编译，初始状态合法，规则次数一致", () => {
  assert.deepEqual(runtimes.map((r) => r.id), ["L1", "L2", "L3"]);
  assert.deepEqual(runtimes.map((r) => r.orchidPositions.length), [3, 3, 3]);
  assert.deepEqual(runtimes.map((r) => r.cutCharges), [2, 2, 2]);
  assert.deepEqual(runtimes.map((r) => r.hintCharges), [2, 2, 2]);
  for (const runtime of runtimes) {
    const state = initialState(runtime);
    assert.equal(state.turns, 0);
    assert.equal(runtime.patrolHit[0][state.pos], 0);
  }
});

test("最优回合、解路径与参考值一致", () => {
  for (const runtime of runtimes) {
    const optimal = optimalForLevel(runtime);
    assert.ok(optimal, `${runtime.id} should be solvable`);
    assert.equal(optimal.turns, EXPECTED_OPTIMAL[runtime.id]);
    assert.equal(optimal.actions.length, optimal.turns);
    assert.equal(solve(runtime, initialState(runtime)).turns, optimal.turns);
    let state = initialState(runtime);
    let last = null;
    for (const action of optimal.actions) {
      const result = applyAction(runtime, state, action);
      assert.ok(result.ok, `${runtime.id} path became invalid at ${action}`);
      assert.equal(result.caught, false, `${runtime.id} path is caught`);
      state = result.state;
      last = result;
    }
    assert.equal(last.won, true);
    assert.equal(state.mask, runtime.allMask);
    assert.equal(state.pos, runtime.exit);
    assert.equal(state.turns, optimal.turns);
  }
});

test("同一状态两次求解结果一致", () => {
  for (const runtime of runtimes) {
    const a = solve(runtime, initialState(runtime)).actions.join("");
    const b = solve(runtime, initialState(runtime)).actions.join("");
    assert.equal(a, b);
  }
});

test("无效方向不消耗回合，也不改变状态", () => {
  const runtime = runtimeById.L1;
  const state = initialState(runtime);
  const result = applyAction(runtime, state, "U");
  assert.equal(result.ok, false);
  assert.equal(result.reason, "wall");
  assert.equal(state.turns, 0);
  assert.equal(state.tmod, 0);
  assert.equal(state.pos, runtime.start);
});

test("等候消耗一回合并让巡逻前进", () => {
  const runtime = runtimeById.L1;
  const state = initialState(runtime);
  const result = applyAction(runtime, state, "W");
  assert.equal(result.ok, true);
  assert.equal(result.state.turns, 1);
  assert.equal(result.state.tmod, 1);
});

test("巡逻按相位沿闭环逐回合前进", () => {
  for (const runtime of runtimes) {
    for (let t = 0; t < runtime.cycle; t += 1) {
      runtime.patrols.forEach((patrol, i) => {
        const expected = patrol.loop[(patrol.phase + t) % patrol.loop.length];
        assert.equal(runtime.patrolAt[t][i], expected);
      });
    }
  }
});

test("回合末与巡逻同格会被发现", () => {
  const runtime = runtimeById.L1;
  const patrol = runtime.patrols[0];
  const target = runtime.patrolAt[1][0];
  assert.ok(patrol.loop.includes(target));
  const state = stateAt(runtime, target, { tmod: 0 });
  const result = applyAction(runtime, state, "W");
  assert.equal(result.ok, true);
  assert.equal(result.caught, true);
  assert.equal(result.won, false);
});

test("出口通关前锁住，集齐三盆兰后可进入并获胜", () => {
  const runtime = runtimeById.L1;
  let source = -1;
  let action = null;
  for (const candidate of ACTIONS.filter((a) => a !== "W")) {
    const pos = sourceFor(runtime, runtime.exit, candidate);
    if (pos >= 0) {
      source = pos;
      action = candidate;
      break;
    }
  }
  assert.ok(source >= 0 && action, "needs a passable neighbor next to exit");
  const locked = applyAction(runtime, stateAt(runtime, source, { mask: 0, tmod: 0 }), action);
  assert.equal(locked.ok, false);
  assert.equal(locked.reason, "exit-locked");
  const opened = applyAction(
    runtime,
    stateAt(runtime, source, { mask: runtime.allMask, tmod: 0 }),
    action,
  );
  assert.equal(opened.ok, true);
  assert.equal(opened.won, true);
  assert.equal(opened.state.pos, runtime.exit);
});

test("兰花进入即采集，重复进入不会重复计数", () => {
  const runtime = runtimeById.L1;
  const pos = runtime.orchidPositions[0];
  const bit = runtime.orchidBitAt[pos];
  let source = -1;
  let action = null;
  for (const candidate of ACTIONS.filter((a) => a !== "W")) {
    const candidateSource = sourceFor(runtime, pos, candidate);
    if (candidateSource >= 0) {
      source = candidateSource;
      action = candidate;
      break;
    }
  }
  assert.ok(source >= 0 && action);
  const first = applyAction(runtime, stateAt(runtime, source, { tmod: 0 }), action);
  assert.equal(first.ok, true);
  assert.equal(first.orchid, bit);
  assert.equal(first.state.mask & (1 << bit), 1 << bit);
  const second = applyAction(
    runtime,
    stateAt(runtime, source, { mask: 1 << bit, tmod: 0 }),
    action,
  );
  assert.equal(second.ok, true);
  assert.equal(second.orchid, -1);
  assert.equal(second.state.mask, 1 << bit);
});

test("枯枝首次进入消耗剪藤，再次进入不再消耗；次数为 0 时不可进入", () => {
  const runtime = runtimeById.L3;
  const pos = runtime.breakables[0];
  const bit = runtime.breakableBitAt[pos];
  let source = -1;
  let action = null;
  for (const candidate of ACTIONS.filter((a) => a !== "W")) {
    const candidateSource = sourceFor(runtime, pos, candidate);
    if (candidateSource >= 0) {
      source = candidateSource;
      action = candidate;
      break;
    }
  }
  assert.ok(source >= 0 && action);
  const first = applyAction(runtime, stateAt(runtime, source, { cuts: 2, breaks: 0 }), action);
  assert.equal(first.ok, true);
  assert.equal(first.cut, true);
  assert.equal(first.state.cuts, 1);
  assert.equal(first.state.breaks, 1 << bit);
  const second = applyAction(
    runtime,
    stateAt(runtime, source, { cuts: 1, breaks: 1 << bit }),
    action,
  );
  assert.equal(second.ok, true);
  assert.equal(second.cut, false);
  assert.equal(second.state.cuts, 1);
  const blocked = applyAction(runtime, stateAt(runtime, source, { cuts: 0, breaks: 0 }), action);
  assert.equal(blocked.ok, false);
  assert.equal(blocked.reason, "no-cut");
});

test("单向藤帘只接受箭头方向进入，离开不受限制", () => {
  const runtime = runtimeById.L1;
  let checkedWrong = false;
  for (let pos = 0; pos < runtime.tiles.length && !checkedWrong; pos += 1) {
    const oneWay = runtime.oneWayAt[pos];
    if (oneWay < 0) continue;
    const allowed = ACTIONS[oneWay];
    for (const action of ACTIONS.filter((a) => a !== "W" && a !== allowed)) {
      const source = sourceFor(runtime, pos, action);
      if (source < 0) continue;
      const result = applyAction(runtime, stateAt(runtime, source), action);
      assert.equal(result.ok, false);
      assert.equal(result.reason, "oneway");
      checkedWrong = true;
      break;
    }
    const allowedSource = sourceFor(runtime, pos, allowed);
    if (allowedSource >= 0) {
      const valid = applyAction(runtime, stateAt(runtime, allowedSource), allowed);
      assert.equal(valid.ok, true);
    }
  }
  assert.equal(checkedWrong, true, "at least one wrong-direction entry is testable");
  const arrowPos = runtime.tiles.findIndex((ch) => ["^", ">", "v", "<"].includes(ch));
  const arrowState = stateAt(runtime, arrowPos);
  for (const action of ACTIONS.filter((a) => a !== "W")) {
    const result = applyAction(runtime, arrowState, action);
    if (result.ok) assert.equal(result.reason, undefined);
  }
});

test("评星阈值：最优 3 星，+4 内 2 星，+5 起 1 星", () => {
  for (const runtime of runtimes) {
    const optimal = optimalForLevel(runtime).turns;
    assert.equal(starsFor(runtime, optimal, optimal), 3);
    assert.equal(starsFor(runtime, optimal + 4, optimal), 2);
    assert.equal(starsFor(runtime, optimal + 5, optimal), 1);
  }
});

test("第三关在两次可选剪藤耗尽且未开关键枯枝时无安全路线", () => {
  const runtime = runtimeById.L3;
  const raw = levelsDoc.levels.find((level) => level.id === "L3");
  const essentialBits = [];
  raw.map.forEach((row, y) => {
    [...row].forEach((ch, x) => {
      if (ch !== "B") return;
      const pos = y * runtime.cols + x;
      const bit = runtime.breakableBitAt[pos];
      const removed = copyLevel(raw);
      removed.map[y] = removed.map[y].slice(0, x) + "#" + removed.map[y].slice(x + 1);
      const noThisB = compileLevel(removed, config);
      if (solve(noThisB, initialState(noThisB)) === null) essentialBits.push(bit);
    });
  });
  assert.equal(essentialBits.length, 1, "L3 should have exactly one essential branch");
  const optionalMask = ((1 << runtime.breakables.length) - 1) & ~(1 << essentialBits[0]);
  const state = stateAt(runtime, runtime.start, { cuts: 0, breaks: optionalMask, mask: 0 });
  assert.equal(solve(runtime, state), null);
});

test("hint 求解不会给出被巡逻抓住的路径", () => {
  for (const runtime of runtimes) {
    const solution = solve(runtime, initialState(runtime));
    let state = initialState(runtime);
    for (const action of solution.actions) {
      const result = applyAction(runtime, state, action);
      assert.equal(result.ok, true);
      assert.equal(result.caught, false);
      state = result.state;
    }
    assert.equal(state.pos, runtime.exit);
    assert.equal(state.mask, runtime.allMask);
  }
});
