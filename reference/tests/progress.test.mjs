import test from "node:test";
import assert from "node:assert/strict";
import { readBestMap, updateBestMap } from "../src/progress.js";

function storageOf(initial = {}) {
  const rows = new Map(Object.entries(initial));
  return {
    rows,
    getItem(key) {
      return rows.has(key) ? rows.get(key) : null;
    },
    setItem(key, value) {
      rows.set(key, value);
    },
  };
}

test("读取最佳成绩：合法记录保留，脏数据忽略", () => {
  const storage = storageOf({
    k: JSON.stringify({ L1: 85, L2: 104, bad: "x", zero: 0, neg: -2, float: 1.5 }),
  });
  const result = readBestMap(storage, "k");
  assert.equal(result.available, true);
  assert.deepEqual(result.map, { L1: 85, L2: 104 });
});

test("损坏的 JSON 不抛出，返回空表", () => {
  const storage = storageOf({ k: "{not-json" });
  assert.deepEqual(readBestMap(storage, "k"), { map: {}, available: true });
});

test("getItem 抛错时标记不可用", () => {
  const result = readBestMap(
    {
      getItem() {
        throw new Error("blocked");
      },
    },
    "k",
  );
  assert.deepEqual(result, { map: {}, available: false });
});

test("更好成绩更新，更差成绩不覆盖，返回新对象", () => {
  const storage = storageOf({ k: JSON.stringify({ L1: 90 }) });
  const base = { L1: 90 };
  const better = updateBestMap(storage, "k", base, "L1", 85);
  assert.equal(better.updated, true);
  assert.equal(better.available, true);
  assert.deepEqual(better.map, { L1: 85 });
  assert.deepEqual(base, { L1: 90 }, "input map must not be mutated");
  const worse = updateBestMap(storage, "k", better.map, "L1", 99);
  assert.equal(worse.updated, false);
  assert.deepEqual(worse.map, { L1: 85 });
  assert.deepEqual(JSON.parse(storage.getItem("k")), { L1: 85 });
});

test("setItem 失败时保留内存结果并标记不可用", () => {
  const result = updateBestMap(
    {
      getItem() {
        return null;
      },
      setItem() {
        throw new Error("quota");
      },
    },
    "k",
    {},
    "L1",
    85,
  );
  assert.equal(result.updated, true);
  assert.equal(result.available, false);
  assert.deepEqual(result.map, { L1: 85 });
});

test("首次成绩总是写入", () => {
  const storage = storageOf();
  const result = updateBestMap(storage, "k", {}, "L2", 104);
  assert.equal(result.updated, true);
  assert.deepEqual(result.map, { L2: 104 });
});
