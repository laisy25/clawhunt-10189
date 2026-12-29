// 雨夜温室 · 提灯寻兰 —— 参考成品 UI 控制器。
import {
  compileLevel, initialState, applyAction, solve, optimalForLevel, starsFor,
  ACTION_LABEL,
} from "./rules.js";
import { readBestMap, updateBestMap } from "./progress.js";
import { createRenderer } from "./render.js";

const $ = (selector, root = document) => root.querySelector(selector);
const DATA_ROOT = new URL("../data/", import.meta.url);

const GLYPH = { W: "◌", U: "↑", R: "→", D: "↓", L: "←" };
const INVALID_MESSAGE = {
  wall: "前方被绿篱挡住。",
  "exit-locked": "出口还锁着：先找齐 3 盆夜光兰。",
  oneway: "藤帘只允许从箭头指向的一侧进入。",
  "no-cut": "剪藤次数已用完。",
  unknown: "这个方向走不了。",
};
const DEFAULT_HINT = "按当前回合，引路会避开守夜萤，给出最短安全路线。";

function applyTheme(tokens) {
  const root = document.documentElement.style;
  const camelToKebab = (s) => s.replace(/[A-Z]/g, (m) => `-${m.toLowerCase()}`);
  for (const [key, value] of Object.entries(tokens.color || {})) {
    root.setProperty(`--c-${camelToKebab(key)}`, value);
  }
  for (const [key, value] of Object.entries(tokens.font || {})) {
    if (typeof value === "string") root.setProperty(`--font-${kebab(key)}`, value);
  }
  const sizes = tokens.font && tokens.font.size ? tokens.font.size : {};
  for (const [key, value] of Object.entries(sizes)) {
    root.setProperty(`--fs-${kebab(key)}`, typeof value === "number" ? `${value}px` : String(value));
  }
  for (const [key, value] of Object.entries(tokens.radius || {})) {
    root.setProperty(`--r-${kebab(key)}`, typeof value === "number" ? `${value}px` : String(value));
  }
  for (const [key, value] of Object.entries(tokens.space || {})) {
    root.setProperty(`--s-${kebab(key)}`, typeof value === "number" ? `${value}px` : String(value));
  }
  if (tokens.size) {
    if (tokens.size.pageMax) root.setProperty("--c-page-max", `${tokens.size.pageMax}px`);
  }
}
function kebab(s) {
  return s.replace(/[A-Z]/g, (m) => `-${m.toLowerCase()}`);
}

function countBits(n) {
  let x = n;
  let c = 0;
  while (x) { c += x & 1; x >>>= 1; }
  return c;
}

function makeEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}

async function fetchJson(name) {
  const res = await fetch(new URL(name, DATA_ROOT), { cache: "no-store" });
  if (!res.ok) throw new Error(`无法载入 ${name}（HTTP ${res.status}）`);
  return res.json();
}

function fatal(message) {
  document.documentElement.dataset.phase = "error";
  const box = document.createElement("p");
  box.className = "noscript";
  box.setAttribute("role", "alert");
  box.textContent = message;
  document.body.appendChild(box);
}

async function main() {
  const params = new URLSearchParams(window.location.search);
  const urlStill = params.get("still") === "1";
  const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  let still = urlStill || motionQuery.matches;
  document.documentElement.dataset.motion = still ? (urlStill ? "still" : "reduced") : "full";

  let config;
  let levelsDoc;
  let tokens;
  try {
    [config, levelsDoc, tokens] = await Promise.all([
      fetchJson("config.json"),
      fetchJson("levels.json"),
      fetchJson("tokens.json"),
    ]);
  } catch (error) {
    fatal(`数据载入失败：${error.message}。请确认 reference/data 完整，并通过本地静态服务器打开参考成品。`);
    return;
  }
  applyTheme(tokens);

  let runtimes;
  try {
    runtimes = levelsDoc.levels.map((level) => compileLevel(level, config));
  } catch (error) {
    fatal(`关卡数据校验失败：${error.message}`);
    return;
  }
  const optima = runtimes.map((runtime) => optimalForLevel(runtime));
  if (optima.some((item) => !item)) {
    fatal("关卡数据中存在无解局面，无法启动参考成品。");
    return;
  }

  const ui = {
    app: $("#app"),
    board: $("#board"),
    boardWrap: $(".board-wrap"),
    levelKicker: $("#level-kicker"),
    levelTitle: $("#level-title"),
    levelChips: Array.from(document.querySelectorAll(".level-chip")),
    hudOrchids: $('[data-testid="hud-orchids"]'),
    hudTurns: $('[data-testid="hud-turns"]'),
    hudBest: $('[data-testid="hud-best"]'),
    hudOptimal: $('[data-testid="hud-optimal"]'),
    hudHints: $('[data-testid="hud-hints"]'),
    hudCuts: $('[data-testid="hud-cuts"]'),
    hintMessage: $('[data-testid="hint-message"]'),
    hintActions: $('[data-testid="hint-actions"]'),
    hintRemaining: $('[data-testid="hint-remaining"]'),
    hintCharges: $('[data-testid="hint-charges-label"]'),
    hintBtn: $("#hint-btn"),
    waitBtn: $("#wait-btn"),
    restartBtn: $("#restart-btn"),
    dpad: $(".dpad"),
    statusLine: $('[data-testid="status-line"]'),
    storageNote: $('[data-testid="storage-note"]'),
    toast: $("#toast"),
    boardLive: $("#board-live"),
    winOverlay: $("#win-overlay"),
    caughtOverlay: $("#caught-overlay"),
    winKicker: $("#win-overlay .modal-kicker"),
    winTitle: $("#win-title"),
    winStars: $('[data-testid="win-stars"]'),
    winSummary: $('[data-testid="win-summary"]'),
    winRecord: $('[data-testid="win-record"]'),
    winNext: $('[data-testid="win-next"]'),
    winReplay: $('[data-testid="win-replay"]'),
    caughtRetry: $('[data-testid="caught-retry"]'),
  };

  let renderer;
  try {
    renderer = createRenderer(ui.board, tokens);
  } catch (error) {
    fatal(`渲染初始化失败：${error.message}`);
    return;
  }

  let storage = null;
  let storageAvailable = true;
  try {
    storage = window.localStorage;
  } catch {
    storageAvailable = false;
  }
  let bestMap = {};
  if (storage) {
    const loaded = readBestMap(storage, config.storage.bestKey);
    bestMap = loaded.map;
    storageAvailable = loaded.available;
  }
  ui.storageNote.hidden = storageAvailable;

  let currentIndex = 0;
  let runtime = runtimes[0];
  let optimal = optima[0];
  let state = initialState(runtime);
  let phase = "playing";
  let hintCharges = runtime.hintCharges;
  let hintResult = null;
  let hintMessage = DEFAULT_HINT;
  let hintRemainingWarning = false;
  let toastTimer = 0;
  let raf = 0;
  let lastPaint = 0;

  function setPhase(nextPhase) {
    phase = nextPhase;
    document.documentElement.dataset.phase = phase;
  }

  function setStatus(text) {
    ui.statusLine.textContent = text;
  }

  function announce(text) {
    ui.boardLive.textContent = text;
  }

  function showToast(text, kind = "") {
    window.clearTimeout(toastTimer);
    ui.toast.textContent = text;
    ui.toast.className = `toast is-visible${kind ? ` is-${kind}` : ""}`;
    toastTimer = window.setTimeout(() => {
      ui.toast.classList.remove("is-visible");
    }, config.timing && config.timing.toastMs ? config.timing.toastMs : 1800);
  }

  function focusBoard() {
    try {
      ui.board.focus({ preventScroll: true });
    } catch {
      ui.board.focus();
    }
  }

  function goalLabel() {
    const total = runtime.orchidPositions.length;
    return `${countBits(state.mask)} / ${total}`;
  }

  function updateHud() {
    const best = Number.isInteger(bestMap[runtime.id]) ? bestMap[runtime.id] : null;
    ui.hudOrchids.textContent = goalLabel();
    ui.hudOrchids.dataset.value = String(countBits(state.mask));
    ui.hudTurns.textContent = String(state.turns);
    ui.hudTurns.dataset.value = String(state.turns);
    ui.hudBest.textContent = best === null ? "—" : String(best);
    ui.hudBest.dataset.value = best === null ? "" : String(best);
    ui.hudOptimal.textContent = optimal ? String(optimal.turns) : "—";
    ui.hudOptimal.dataset.value = optimal ? String(optimal.turns) : "";
    ui.hudHints.textContent = String(hintCharges);
    ui.hudHints.dataset.value = String(hintCharges);
    ui.hudCuts.textContent = String(state.cuts);
    ui.hudCuts.dataset.value = String(state.cuts);
    ui.hintCharges.textContent = `余 ${hintCharges} 次`;
    ui.hintBtn.setAttribute("aria-label", `引路，剩余 ${hintCharges} 次`);
    const x = (state.pos % runtime.cols) + 1;
    const y = Math.floor(state.pos / runtime.cols) + 1;
    const current = runtime.name;
    const status = phase === "won" ? "已回到门口" : phase === "caught" ? "被守夜萤发现" : "提灯寻路中";
    const label = `${current}迷宫：第 ${state.turns} 回合，已采集 ${countBits(state.mask)} / ${runtime.orchidPositions.length} 盆夜光兰，提灯人在第 ${x} 列第 ${y} 行，剪藤剩 ${state.cuts} 次，引路剩 ${hintCharges} 次，${status}。`;
    ui.board.setAttribute("aria-label", label);
  }

  function updateHintPanel() {
    ui.hintMessage.textContent = hintMessage;
    ui.hintMessage.classList.toggle("is-warning", hintRemainingWarning);
    ui.hintActions.replaceChildren();
    ui.hintActions.dataset.actions = hintResult ? hintResult.actions.join(" ") : "";
    ui.hintRemaining.textContent = hintResult
      ? `剩余最少 ${hintResult.remaining} 回合（已走 ${state.turns}）`
      : "";
    ui.hintRemaining.dataset.remaining = hintResult ? String(hintResult.remaining) : "";
    ui.hintRemaining.classList.toggle("is-warning", hintRemainingWarning);
    if (hintResult) {
      hintResult.actions.forEach((action) => {
        const chip = makeEl("span", "hint-chip");
        chip.appendChild(makeEl("span", "chip-glyph", GLYPH[action] || "?"));
        chip.appendChild(makeEl("span", "chip-label", ACTION_LABEL[action] || action));
        ui.hintActions.appendChild(chip);
      });
    }
  }

  function draw(time) {
    renderer.draw(runtime, state, {
      still,
      time: still ? 0 : time,
      phase,
      hintActions: hintResult ? hintResult.actions : [],
    });
  }

  function render() {
    updateHud();
    updateHintPanel();
    draw(performance.now());
  }

  function closeOverlays() {
    ui.winOverlay.hidden = true;
    ui.caughtOverlay.hidden = true;
    ui.app.inert = false;
  }

  function showOverlay(overlay) {
    closeOverlays();
    overlay.hidden = false;
    ui.app.inert = true;
  }

  function openWin(stars, newRecord, storageNowAvailable) {
    setPhase("won");
    setStatus("三盆夜光兰已回到门口。雨还在下，灯可以歇一歇。");
    ui.winTitle.textContent = currentIndex === runtimes.length - 1
      ? "三夜已尽，兰已归位。"
      : "雨停之前，兰已归位。";
    ui.winStars.textContent = "★".repeat(stars) + "☆".repeat(3 - stars);
    ui.winStars.dataset.stars = String(stars);
    ui.winStars.setAttribute("aria-label", `${stars} 星`);
    ui.winSummary.textContent = `本关 ${state.turns} 回合 · 最优 ${optimal.turns} 回合 · 最佳 ${bestMap[runtime.id]} 回合`;
    if (newRecord) {
      ui.winRecord.hidden = false;
      ui.winRecord.textContent = storageNowAvailable
        ? "新纪录 · 本关最佳已刷新"
        : "新纪录 · 本机存储不可用，仅本次有效";
    } else {
      ui.winRecord.hidden = true;
    }
    ui.winNext.textContent = currentIndex === runtimes.length - 1 ? "回到第一夜" : "下一关";
    render();
    showOverlay(ui.winOverlay);
    ui.winNext.focus({ preventScroll: true });
    announce(`通关。${stars} 星，${state.turns} 回合。`);
  }

  function openCaught() {
    setPhase("caught");
    setStatus("守夜萤掠过灯边。这一夜重新来过，最佳成绩不受影响。");
    render();
    showOverlay(ui.caughtOverlay);
    ui.caughtRetry.focus({ preventScroll: true });
    announce("被守夜萤发现了，本关重新开始。");
  }

  function clearHint() {
    hintResult = null;
    hintMessage = DEFAULT_HINT;
    hintRemainingWarning = false;
  }

  function commitBest(turns) {
    const previous = bestMap[runtime.id];
    const improved = !Number.isInteger(previous) || turns < previous;
    if (storage && storageAvailable) {
      const result = updateBestMap(storage, config.storage.bestKey, bestMap, runtime.id, turns);
      bestMap = result.map;
      storageAvailable = result.available;
      if (!storageAvailable) ui.storageNote.hidden = false;
      return result.updated;
    }
    if (improved) {
      bestMap = { ...bestMap, [runtime.id]: turns };
    }
    return improved;
  }

  function handleAction(action) {
    if (phase !== "playing") return;
    const result = applyAction(runtime, state, action);
    if (!result.ok) {
      const text = INVALID_MESSAGE[result.reason] || "这一步走不通。";
      showToast(text);
      setStatus(text);
      announce(text);
      return;
    }
    state = result.state;
    if (hintResult) clearHint();
    if (result.caught) {
      showToast("被守夜萤发现了。", "danger");
      openCaught();
      return;
    }
    if (result.won) {
      const stars = starsFor(runtime, state.turns, optimal.turns);
      const previousBest = bestMap[runtime.id];
      const newRecord = commitBest(state.turns);
      clearHint();
      openWin(stars, newRecord, storageAvailable);
      return;
    }
    let note = "";
    let important = false;
    if (result.orchid >= 0) {
      const bit = result.orchid;
      note = `第 ${bit + 1} 盆夜光兰收入灯下（${countBits(state.mask)} / ${runtime.orchidPositions.length}）。`;
      showToast(note);
      important = true;
    } else if (result.cut) {
      note = `剪开一处枯枝，剪藤余 ${state.cuts} 次。`;
      showToast(note);
      important = true;
    } else if (action === "W") {
      note = "停了一拍，守夜萤向前挪了一格。";
      important = true;
    } else {
      note = "雨声里，灯又向前挪了一格。";
    }
    setStatus(note);
    if (important) announce(note);
    render();
  }

  function activateHint() {
    if (phase !== "playing") return;
    if (hintResult) {
      hintMessage = "这一步已经指出，走一步之后可以再算。";
      hintRemainingWarning = false;
      updateHintPanel();
      setStatus(hintMessage);
      focusBoard();
      return;
    }
    if (hintCharges <= 0) {
      hintMessage = "引路次数已用完，靠提灯辨路吧。";
      hintRemainingWarning = true;
      updateHintPanel();
      setStatus(hintMessage);
      announce(hintMessage);
      focusBoard();
      return;
    }
    const solution = solve(runtime, state);
    if (!solution) {
      hintMessage = "暂无安全路线：当前状态下已无法安全收齐夜光兰。可重开本关。";
      hintRemainingWarning = true;
      hintResult = null;
      updateHintPanel();
      announce(hintMessage);
      setStatus("引路：暂无安全路线。");
      focusBoard();
      return;
    }
    hintCharges -= 1;
    hintResult = {
      actions: solution.actions.slice(0, runtime.hintPreview),
      remaining: solution.turns,
    };
    hintMessage = "引路：按当前回合的安全最短路线，接下来这样走。";
    hintRemainingWarning = false;
    updateHud();
    updateHintPanel();
    const previewText = hintResult.actions.map((action) => ACTION_LABEL[action]).join(" ");
    setStatus(`引路：${previewText} · 还需 ${solution.turns} 回合`);
    draw(performance.now());
    focusBoard();
    announce(`引路给出接下来 ${hintResult.actions.length} 个动作，剩余最少 ${solution.turns} 回合。`);
  }

  function loadLevel(index, { focus = true } = {}) {
    currentIndex = ((index % runtimes.length) + runtimes.length) % runtimes.length;
    runtime = runtimes[currentIndex];
    optimal = optima[currentIndex];
    state = initialState(runtime);
    hintCharges = runtime.hintCharges;
    clearHint();
    setPhase("playing");
    closeOverlays();
    ui.levelKicker.textContent = runtime.subtitle || `第 ${currentIndex + 1} 夜`;
    ui.levelTitle.textContent = runtime.name;
    ui.levelChips.forEach((chip, chipIndex) => {
      const active = chipIndex === currentIndex;
      chip.classList.toggle("is-active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    });
    ui.boardWrap.style.setProperty("--board-ratio", `${runtime.cols} / ${runtime.rows}`);
    document.documentElement.dataset.level = runtime.id;
    document.title = `${runtime.name} · 雨夜温室 · 提灯寻兰`;
    setStatus("灯还亮着。三盆兰在等你。");
    updateHud();
    render();
    if (focus) focusBoard();
    announce(`进入${runtime.subtitle || ""}「${runtime.name}」。`);
  }

  function restart() {
    state = initialState(runtime);
    hintCharges = runtime.hintCharges;
    clearHint();
    setPhase("playing");
    closeOverlays();
    setStatus("灯还亮着。三盆兰在等你。");
    updateHud();
    updateHintPanel();
    draw(performance.now());
    focusBoard();
    announce(`本关重新开始。`);
  }

  function nextLevel() {
    loadLevel(currentIndex === runtimes.length - 1 ? 0 : currentIndex + 1);
  }

  // 事件绑定
  ui.levelChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      loadLevel(Number(chip.dataset.levelIndex));
    });
  });
  ui.hintBtn.addEventListener("click", () => activateHint());
  ui.waitBtn.addEventListener("click", () => {
    handleAction("W");
    if (phase === "playing") focusBoard();
  });
  ui.restartBtn.addEventListener("click", () => restart());
  ui.dpad.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    handleAction(button.dataset.action);
    if (phase === "playing") focusBoard();
  });
  ui.winNext.addEventListener("click", () => nextLevel());
  ui.winReplay.addEventListener("click", () => restart());
  ui.caughtRetry.addEventListener("click", () => restart());

  window.addEventListener("keydown", (event) => {
    if (event.defaultPrevented) return;
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const target = event.target;
    const onButton = target instanceof HTMLElement && target.closest("button, a, input, textarea, select, [contenteditable]");
    if (onButton && (event.key === " " || event.key === "Enter")) return;

    if (phase !== "playing") {
      if (event.key === "r" || event.key === "R") {
        event.preventDefault();
        restart();
      }
      return;
    }
    const key = event.key;
    if (onButton && (key === " " || key === "Enter")) return;
    if (key === "ArrowUp" || key === "w" || key === "W") {
      event.preventDefault();
      handleAction("U");
      if (phase === "playing") focusBoard();
      return;
    }
    if (key === "ArrowRight" || key === "d" || key === "D") {
      event.preventDefault();
      handleAction("R");
      if (phase === "playing") focusBoard();
      return;
    }
    if (key === "ArrowDown" || key === "s" || key === "S") {
      event.preventDefault();
      handleAction("D");
      if (phase === "playing") focusBoard();
      return;
    }
    if (key === "ArrowLeft" || key === "a" || key === "A") {
      event.preventDefault();
      handleAction("L");
      if (phase === "playing") focusBoard();
      return;
    }
    if (key === " ") {
      event.preventDefault();
      handleAction("W");
      if (phase === "playing") focusBoard();
      return;
    }
    if (key === "h" || key === "H") {
      event.preventDefault();
      activateHint();
      return;
    }
    if (key === "r" || key === "R") {
      event.preventDefault();
      restart();
    }
  });

  function frame(time) {
    if (still) return;
    if (time - lastPaint > 33) {
      lastPaint = time;
      draw(time);
    }
    raf = window.requestAnimationFrame(frame);
  }
  function startLoop() {
    if (raf || still) return;
    raf = window.requestAnimationFrame(frame);
  }
  function stopLoop() {
    if (raf) window.cancelAnimationFrame(raf);
    raf = 0;
  }
  const onMotionChange = () => {
    const nextStill = urlStill || motionQuery.matches;
    if (nextStill === still) return;
    still = nextStill;
    document.documentElement.dataset.motion = still ? (urlStill ? "still" : "reduced") : "full";
    if (still) {
      stopLoop();
      draw(performance.now());
    } else {
      startLoop();
    }
  };
  if (motionQuery.addEventListener) motionQuery.addEventListener("change", onMotionChange);
  else if (motionQuery.addListener) motionQuery.addListener(onMotionChange);

  if ("ResizeObserver" in window) {
    const ro = new ResizeObserver(() => draw(performance.now()));
    ro.observe(ui.boardWrap);
  }
  window.addEventListener("resize", () => draw(performance.now()));

  let initialIndex = 0;
  if (params.has("level")) {
    const raw = Number.parseInt(params.get("level"), 10);
    if (Number.isInteger(raw) && raw >= 1 && raw <= runtimes.length) initialIndex = raw - 1;
  }
  setPhase("playing");
  loadLevel(initialIndex, { focus: false });
  document.documentElement.dataset.ready = "1";
  startLoop();
}

main().catch((error) => {
  console.error(error);
  fatal(`参考成品启动失败：${error.message}`);
});
