// 最佳回合的存取。storage 可以是 localStorage 或测试替身；任何异常都降级为仅本页有效。

function safeParse(raw) {
  if (!raw) return {};
  try {
    const value = JSON.parse(raw);
    if (!value || typeof value !== "object" || Array.isArray(value)) return {};
    const out = {};
    for (const [levelId, turns] of Object.entries(value)) {
      if (Number.isInteger(turns) && turns > 0) out[levelId] = turns;
    }
    return out;
  } catch {
    return {};
  }
}

export function readBestMap(storage, key) {
  try {
    const raw = storage.getItem(key);
    return { map: safeParse(raw), available: true };
  } catch {
    return { map: {}, available: false };
  }
}

export function updateBestMap(storage, key, currentMap, levelId, turns) {
  if (!Number.isInteger(turns) || turns <= 0) {
    return { map: { ...currentMap }, updated: false, available: true };
  }
  const previous = currentMap[levelId];
  const nextMap = { ...currentMap };
  const updated = !Number.isInteger(previous) || turns < previous;
  if (updated) nextMap[levelId] = turns;
  let available = true;
  try {
    storage.setItem(key, JSON.stringify(nextMap));
  } catch {
    available = false;
  }
  return { map: nextMap, updated, available };
}
