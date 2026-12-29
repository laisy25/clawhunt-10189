// 雨夜温室 · 提灯寻兰 —— 规则内核（纯函数、无 DOM、可被 Node 与浏览器共用）
// 回合制：每次有效操作消耗 1 回合；巡逻在回合末沿闭环前进 1 格；按回合末坐标判碰撞。

export const ACTIONS = Object.freeze(["W", "U", "R", "D", "L"]);

export const ACTION_LABEL = Object.freeze({
  U: "上", R: "右", D: "下", L: "左", W: "停",
});

const DELTA = Object.freeze({
  U: [0, -1], R: [1, 0], D: [0, 1], L: [-1, 0],
});

const ONE_WAY_ACTION = Object.freeze({
  "^": "U", ">": "R", "v": "D", "<": "L",
});

const KEY_BITS = Object.freeze({
  pos: 9, mask: 3, cuts: 2, breaks: 3, time: 5,
});
const POS_MASK = (1 << KEY_BITS.pos) - 1;
const MASK_MASK = (1 << KEY_BITS.mask) - 1;
const CUTS_MASK = (1 << KEY_BITS.cuts) - 1;
const BREAKS_MASK = (1 << KEY_BITS.breaks) - 1;
const TIME_MASK = (1 << KEY_BITS.time) - 1;

function gcd(a, b) {
  let x = Math.abs(a), y = Math.abs(b);
  while (y) { [x, y] = [y, x % y]; }
  return x || 1;
}

function lcm(a, b) { return Math.abs(a * b) / gcd(a, b); }

export function compileLevel(level, config) {
  if (!level || !level.size || !Array.isArray(level.map)) {
    throw new Error("关卡数据缺少 size/map");
  }
  const cols = level.size.cols, rows = level.size.rows;
  if (!Number.isInteger(cols) || !Number.isInteger(rows) || cols <= 0 || rows <= 0) {
    throw new Error("关卡尺寸非法");
  }
  if (level.map.length !== rows) throw new Error("map 行数与 size.rows 不一致");
  const tiles = new Array(cols * rows).fill("#");
  let start = -1, exit = -1;
  const orchidBits = new Map();
  const breakables = [];
  const breakableBits = new Map();
  const oneWay = new Map();
  const seenOrchids = new Set();

  for (let y = 0; y < rows; y += 1) {
    const row = level.map[y];
    if (typeof row !== "string" || row.length !== cols) {
      throw new Error(`map 第 ${y} 行长度应为 ${cols}`);
    }
    for (let x = 0; x < cols; x += 1) {
      const ch = row[x];
      const pos = y * cols + x;
      tiles[pos] = ch;
      if (ch === "S") {
        if (start >= 0) throw new Error("出现多个出生点");
        start = pos;
      } else if (ch === "E") {
        if (exit >= 0) throw new Error("出现多个出口");
        exit = pos;
      } else if (ch >= "1" && ch <= "9") {
        const bit = ch.charCodeAt(0) - 49;
        if (seenOrchids.has(bit)) throw new Error("兰花编号重复");
        seenOrchids.add(bit);
        orchidBits.set(pos, bit);
      } else if (ch === "B") {
        const bit = breakables.length;
        breakables.push(pos);
        breakableBits.set(pos, bit);
      } else if (ch === "^" || ch === ">" || ch === "v" || ch === "<") {
        oneWay.set(pos, ONE_WAY_ACTION[ch]);
      } else if (ch !== "#" && ch !== ".") {
        throw new Error(`未知地图字符: ${ch}`);
      }
    }
  }
  if (start < 0) throw new Error("缺少出生点 S");
  if (exit < 0) throw new Error("缺少出口 E");
  const rule = config && config.rules ? config.rules : {};
  const orchidCount = rule.orchidCount || 3;
  if (seenOrchids.size !== orchidCount) {
    throw new Error(`兰花数量应为 ${orchidCount}，实际 ${seenOrchids.size}`);
  }
  const allMask = (1 << orchidCount) - 1;

  const cuts = Number.isInteger(rule.cutCharges) ? rule.cutCharges : 2;
  const hints = Number.isInteger(rule.hintCharges) ? rule.hintCharges : 2;
  const cutCharges = Math.max(0, cuts);
  const hintCharges = Math.max(0, hints);
  const star2Extra = Number.isInteger(rule.star2Extra) ? rule.star2Extra : 4;
  const hintPreview = Number.isInteger(rule.hintPreview) ? rule.hintPreview : 3;
  if (cutCharges > CUTS_MASK) throw new Error("剪藤次数超出状态编码上限");
  if (breakables.length > BREAKS_MASK) throw new Error("枯枝数量超出状态编码上限");
  if (cols * rows > POS_MASK + 1) throw new Error("地图尺寸超出状态编码上限");

  const patrols = (level.patrols || []).map((p) => {
    if (!p || !Array.isArray(p.loop) || p.loop.length < 2) {
      throw new Error("巡逻数据非法");
    }
    const loop = p.loop.map(([x, y]) => {
      if (!Number.isInteger(x) || !Number.isInteger(y)) throw new Error("巡逻坐标非法");
      const pos = y * cols + x;
      if (x < 0 || y < 0 || x >= cols || y >= rows) throw new Error("巡逻越界");
      return pos;
    });
    for (let i = 0; i < loop.length; i += 1) {
      const a = loop[i], b = loop[(i + 1) % loop.length];
      const ax = a % cols, ay = Math.floor(a / cols);
      const bx = b % cols, by = Math.floor(b / cols);
      if (Math.abs(ax - bx) + Math.abs(ay - by) !== 1) {
        throw new Error("巡逻闭环相邻格不相邻");
      }
    }
    const phase = Number.isInteger(p.phase) ? p.phase : 0;
    return {
      id: p.id || "P",
      name: p.name || "守夜萤",
      loop,
      phase: ((phase % loop.length) + loop.length) % loop.length,
    };
  });

  let cycle = 1;
  for (const p of patrols) cycle = lcm(cycle, p.loop.length);
  if (cycle > TIME_MASK + 1) throw new Error("巡逻周期超出状态编码上限");

  const patrolAt = [];
  const patrolHit = [];
  for (let t = 0; t < cycle; t += 1) {
    const positions = [];
    const hit = new Uint8Array(cols * rows);
    for (const p of patrols) {
      const pos = p.loop[(p.phase + t) % p.loop.length];
      positions.push(pos);
      hit[pos] = 1;
    }
    patrolAt.push(positions);
    patrolHit.push(hit);
  }

  const orchidBitAt = new Int8Array(cols * rows).fill(-1);
  for (const [pos, bit] of orchidBits) orchidBitAt[pos] = bit;
  const orchidPositions = new Array(orchidCount).fill(-1);
  for (const [pos, bit] of orchidBits) orchidPositions[bit] = pos;
  const breakableBitAt = new Int8Array(cols * rows).fill(-1);
  for (const [pos, bit] of breakableBits) breakableBitAt[pos] = bit;
  const oneWayAt = new Int8Array(cols * rows).fill(-1);
  const actionIndex = Object.fromEntries(ACTIONS.map((a, i) => [a, i]));
  for (const [pos, action] of oneWay) oneWayAt[pos] = actionIndex[action];

  return {
    id: level.id || "",
    name: level.name || "",
    subtitle: level.subtitle || "",
    cols, rows, start, exit, tiles,
    orchidBitAt, breakableBitAt, oneWayAt,
    breakables,
    allMask,
    cutCharges,
    hintCharges,
    star2Extra,
    hintPreview,
    patrols, cycle, patrolAt, patrolHit,
    orchidPositions,
    level: level.name || level.id || "",
  };
}

export function initialState(runtime) {
  return {
    pos: runtime.start,
    mask: 0,
    cuts: runtime.cutCharges,
    breaks: 0,
    tmod: 0,
    turns: 0,
  };
}

export function patrolPositions(runtime, tmod) {
  return runtime.patrolAt[((tmod % runtime.cycle) + runtime.cycle) % runtime.cycle];
}

export function packState(runtime, state) {
  return (state.pos & POS_MASK)
    | ((state.mask & MASK_MASK) << KEY_BITS.pos)
    | ((state.cuts & CUTS_MASK) << (KEY_BITS.pos + KEY_BITS.mask))
    | ((state.breaks & BREAKS_MASK) << (KEY_BITS.pos + KEY_BITS.mask + KEY_BITS.cuts))
    | ((state.tmod & TIME_MASK) << (KEY_BITS.pos + KEY_BITS.mask + KEY_BITS.cuts + KEY_BITS.breaks));
}

export function unpackState(runtime, key) {
  return {
    pos: key & POS_MASK,
    mask: (key >> KEY_BITS.pos) & MASK_MASK,
    cuts: (key >> (KEY_BITS.pos + KEY_BITS.mask)) & CUTS_MASK,
    breaks: (key >> (KEY_BITS.pos + KEY_BITS.mask + KEY_BITS.cuts)) & BREAKS_MASK,
    tmod: (key >> (KEY_BITS.pos + KEY_BITS.mask + KEY_BITS.cuts + KEY_BITS.breaks)) & TIME_MASK,
    turns: 0,
  };
}

function invalid(reason) {
  return { ok: false, reason };
}

export function applyAction(runtime, state, action) {
  const actionIndex = ACTIONS.indexOf(action);
  if (action === "W") {
    const tmod = (state.tmod + 1) % runtime.cycle;
    const next = { ...state, tmod, turns: state.turns + 1 };
    const hit = runtime.patrolHit[tmod];
    return {
      ok: true,
      state: next,
      caught: hit[state.pos] === 1,
      won: false,
      cut: false,
      orchid: -1,
      action,
    };
  }
  if (action === "U" || action === "R" || action === "D" || action === "L") {
    const [dx, dy] = DELTA[action];
    const x = (state.pos % runtime.cols) + dx;
    const y = Math.floor(state.pos / runtime.cols) + dy;
    if (x < 0 || y < 0 || x >= runtime.cols || y >= runtime.rows) return invalid("wall");
    const pos = y * runtime.cols + x;
    const ch = runtime.tiles[pos];
    if (ch === "#") return invalid("wall");
    if (ch === "E" && state.mask !== runtime.allMask) return invalid("exit-locked");
    const ow = runtime.oneWayAt[pos];
    if (ow >= 0 && ow !== actionIndex) return invalid("oneway");
    let cuts = state.cuts;
    let breaks = state.breaks;
    let cut = false;
    const bbit = runtime.breakableBitAt[pos];
    if (bbit >= 0 && (breaks & (1 << bbit)) === 0) {
      if (cuts <= 0) return invalid("no-cut");
      cuts -= 1;
      breaks |= 1 << bbit;
      cut = true;
    }
    let mask = state.mask;
    let orchid = -1;
    const obit = runtime.orchidBitAt[pos];
    if (obit >= 0 && (mask & (1 << obit)) === 0) {
      mask |= 1 << obit;
      orchid = obit;
    }
    const tmod = (state.tmod + 1) % runtime.cycle;
    const next = { ...state, pos, mask, cuts, breaks, tmod, turns: state.turns + 1 };
    const caught = runtime.patrolHit[tmod][pos] === 1;
    return {
      ok: true,
      state: next,
      caught,
      won: !caught && pos === runtime.exit && mask === runtime.allMask,
      cut,
      orchid,
      action,
    };
  }
  return invalid("unknown");
}

export function solve(runtime, state) {
  if (state.pos === runtime.exit && state.mask === runtime.allMask) {
    return { actions: [], turns: 0 };
  }
  const startKey = packState(runtime, state);
  const parent = new Map();
  parent.set(startKey, null);
  const queue = [startKey];
  let head = 0;
  while (head < queue.length) {
    const key = queue[head];
    head += 1;
    const current = unpackState(runtime, key);
    for (const action of ACTIONS) {
      const result = applyAction(runtime, current, action);
      if (!result.ok || result.caught) continue;
      const next = result.state;
      const nextKey = packState(runtime, next);
      if (parent.has(nextKey)) continue;
      parent.set(nextKey, [key, action]);
      if (result.won) {
        const actions = [];
        let traceKey = nextKey;
        while (true) {
          const entry = parent.get(traceKey);
          if (!entry) break;
          actions.push(entry[1]);
          traceKey = entry[0];
        }
        actions.reverse();
        return { actions, turns: actions.length };
      }
      queue.push(nextKey);
    }
  }
  return null;
}

export function optimalForLevel(runtime) {
  if (!runtime._optimal) runtime._optimal = solve(runtime, initialState(runtime));
  return runtime._optimal;
}

export function starsFor(runtime, turns, optimalTurns) {
  if (!Number.isFinite(optimalTurns)) return 0;
  if (turns <= optimalTurns) return 3;
  if (turns <= optimalTurns + runtime.star2Extra) return 2;
  return 1;
}

export function formatActions(actions, count) {
  const n = Number.isInteger(count) ? count : actions.length;
  return actions.slice(0, n).map((a) => ACTION_LABEL[a]).join(" ");
}

export function replay(runtime, actions) {
  let state = initialState(runtime);
  const events = [];
  for (const action of actions) {
    const result = applyAction(runtime, state, action);
    if (!result.ok) return { ok: false, reason: result.reason, state, events };
    state = result.state;
    events.push(result);
    if (result.caught || result.won) break;
  }
  return { ok: true, state, events };
}
