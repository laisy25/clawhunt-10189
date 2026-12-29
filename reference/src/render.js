// 雨夜温室 · 提灯寻兰 —— Canvas 场景渲染。只读 runtime/state，不改规则。
import { applyAction } from "./rules.js";

const TAU = Math.PI * 2;

function hash2(x, y, seed = 0) {
  let h = Math.imul(x + 374761393, 668265263) ^ Math.imul(y + 1274126177, 2246822519) ^ (seed | 0);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h = Math.imul(h ^ (h >>> 16), 2246822519);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

function roundRect(ctx, x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

function drawLeaf(ctx, cx, cy, rx, ry, rot, fill, alpha = 1) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(rot);
  ctx.globalAlpha = alpha;
  ctx.beginPath();
  ctx.ellipse(0, 0, rx, ry, 0, 0, TAU);
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.restore();
}

function drawArrow(ctx, cx, cy, dir, size, color, width = 0.035) {
  const dx = dir === "R" ? 1 : dir === "L" ? -1 : 0;
  const dy = dir === "D" ? 1 : dir === "U" ? -1 : 0;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  ctx.moveTo(cx - dx * size, cy - dy * size);
  ctx.lineTo(cx + dx * size, cy + dy * size);
  ctx.moveTo(cx + dx * size - dy * size * 0.72, cy + dy * size - dx * size * 0.72);
  ctx.lineTo(cx + dx * size, cy + dy * size);
  ctx.lineTo(cx + dx * size + dy * size * 0.72, cy + dy * size + dx * size * 0.72);
  ctx.stroke();
  ctx.restore();
}

export function createRenderer(canvas, tokens) {
  const ctx = canvas.getContext("2d");
  const C = tokens.color;
  let view = { cols: 19, rows: 13, scale: 1 };

  function prepare(runtime) {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    const pw = Math.max(1, Math.round(rect.width * dpr));
    const ph = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== pw || canvas.height !== ph) {
      canvas.width = pw;
      canvas.height = ph;
    }
    view = {
      cols: runtime.cols,
      rows: runtime.rows,
      scale: pw / runtime.cols,
    };
    const sx = pw / runtime.cols;
    const sy = ph / runtime.rows;
    ctx.setTransform(sx, 0, 0, sy, 0, 0);
    return { rect, dpr };
  }

  function drawBackground(runtime) {
    const { cols, rows } = runtime;
    const g = ctx.createLinearGradient(0, 0, cols, rows);
    g.addColorStop(0, C.bgGlow);
    g.addColorStop(0.55, C.bg);
    g.addColorStop(1, C.bgDeep);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, cols, rows);
  }

  function drawFloorAndWalls(runtime) {
    const { cols, rows } = runtime;
    for (let y = 0; y < rows; y += 1) {
      for (let x = 0; x < cols; x += 1) {
        const pos = y * cols + x;
        const ch = runtime.tiles[pos];
        const h = hash2(x, y, 7);
        if (ch === "#") {
          const grad = ctx.createLinearGradient(x, y, x, y + 1);
          grad.addColorStop(0, C.leafHi);
          grad.addColorStop(0.22, C.leaf);
          grad.addColorStop(1, C.leafDark);
          roundRect(ctx, x + 0.035, y + 0.035, 0.93, 0.93, 0.16);
          ctx.fillStyle = grad;
          ctx.fill();
          // 柔和叶簇，保持绿篱的体块感而不淹没通道
          const n = 2 + Math.floor(h * 2);
          for (let i = 0; i < n; i += 1) {
            const a = hash2(x * 7 + i, y * 5 + i, 11);
            const b = hash2(x * 3 + i, y * 5 + i, 17);
            drawLeaf(
              ctx,
              x + 0.2 + a * 0.58,
              y + 0.24 + b * 0.5,
              0.1 + a * 0.06,
              0.04 + b * 0.025,
              (a - 0.5) * 2.2,
              i % 2 ? C.moss : C.leafHi,
              0.11 + b * 0.12,
            );
          }
          ctx.strokeStyle = "rgba(120,177,143,0.16)";
          ctx.lineWidth = 0.03;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.moveTo(x + 0.2, y + 0.13);
          ctx.lineTo(x + 0.78, y + 0.13);
          ctx.stroke();
          ctx.strokeStyle = "rgba(2,10,8,0.5)";
          ctx.lineWidth = 0.024;
          roundRect(ctx, x + 0.09, y + 0.09, 0.82, 0.82, 0.12);
          ctx.stroke();
        } else {
          // 石径：较亮的青石砖，与深色绿篱形成清楚的通道
          const base = h > 0.5 ? C.stoneHi : C.stone;
          roundRect(ctx, x + 0.055, y + 0.055, 0.89, 0.89, 0.15);
          ctx.fillStyle = base;
          ctx.fill();
          ctx.strokeStyle = "rgba(5,21,18,0.75)";
          ctx.lineWidth = 0.032;
          roundRect(ctx, x + 0.075, y + 0.075, 0.85, 0.85, 0.14);
          ctx.stroke();
          ctx.strokeStyle = "rgba(180,220,198,0.14)";
          ctx.lineWidth = 0.025;
          ctx.beginPath();
          ctx.moveTo(x + 0.16, y + 0.15);
          ctx.lineTo(x + 0.84, y + 0.15);
          ctx.stroke();
          ctx.globalAlpha = 0.55;
          ctx.strokeStyle = "rgba(217,240,227,0.18)";
          ctx.lineWidth = 0.018;
          ctx.beginPath();
          if (h > 0.5) {
            ctx.moveTo(x + 0.22, y + 0.74);
            ctx.lineTo(x + 0.48, y + 0.62);
            ctx.lineTo(x + 0.62, y + 0.68);
          } else {
            ctx.moveTo(x + 0.28, y + 0.25);
            ctx.lineTo(x + 0.46, y + 0.35);
          }
          ctx.stroke();
          ctx.globalAlpha = 1;
          if (h > 0.9) {
            drawLeaf(ctx, x + 0.68, y + 0.28, 0.1, 0.045, -0.6, C.moss, 0.3);
          }
        }
      }
    }
  }

  function drawPatrolLoops(runtime) {
    if (!runtime.patrols.length) return;
    runtime.patrols.forEach((patrol, index) => {
      const color = index % 2 === 0 ? C.danger : C.gold;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.globalAlpha = 0.24;
      ctx.lineWidth = 0.035;
      ctx.setLineDash([0.12, 0.1]);
      ctx.lineCap = "round";
      ctx.beginPath();
      patrol.loop.forEach((pos, i) => {
        const x = (pos % runtime.cols) + 0.5;
        const y = Math.floor(pos / runtime.cols) + 0.5;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.stroke();
      ctx.setLineDash([]);
      // 闭环方向的小箭头
      ctx.globalAlpha = 0.5;
      for (let i = 0; i < patrol.loop.length; i += 1) {
        const p0 = patrol.loop[i];
        const p1 = patrol.loop[(i + 1) % patrol.loop.length];
        const x0 = (p0 % runtime.cols) + 0.5;
        const y0 = Math.floor(p0 / runtime.cols) + 0.5;
        const x1 = (p1 % runtime.cols) + 0.5;
        const y1 = Math.floor(p1 / runtime.cols) + 0.5;
        const mx = (x0 + x1) / 2;
        const my = (y0 + y1) / 2;
        const dir = x1 > x0 ? "R" : x1 < x0 ? "L" : y1 > y0 ? "D" : "U";
        drawArrow(ctx, mx, my, dir, 0.11, color, 0.028);
      }
      ctx.restore();
    });
  }

  function drawArrowTiles(runtime) {
    const dirOf = { "^": "U", ">": "R", "v": "D", "<": "L" };
    for (let y = 0; y < runtime.rows; y += 1) {
      for (let x = 0; x < runtime.cols; x += 1) {
        const ch = runtime.tiles[y * runtime.cols + x];
        if (!(ch in dirOf)) continue;
        ctx.save();
        roundRect(ctx, x + 0.14, y + 0.14, 0.72, 0.72, 0.18);
        ctx.fillStyle = "rgba(10,39,31,0.76)";
        ctx.fill();
        ctx.strokeStyle = "rgba(93,155,120,0.62)";
        ctx.lineWidth = 0.028;
        ctx.stroke();
        // 藤帘纹理
        ctx.strokeStyle = "rgba(93,155,120,0.28)";
        ctx.lineWidth = 0.018;
        for (let i = 0; i < 4; i += 1) {
          ctx.beginPath();
          ctx.moveTo(x + 0.26 + i * 0.14, y + 0.26);
          ctx.lineTo(x + 0.22 + i * 0.14, y + 0.74);
          ctx.stroke();
        }
        drawArrow(ctx, x + 0.5, y + 0.5, dirOf[ch], 0.21, C.gold, 0.06);
        ctx.restore();
      }
    }
  }

  function drawBreakables(runtime, state) {
    runtime.breakables.forEach((pos, bit) => {
      drawOneBreakable(pos, (state.breaks & (1 << bit)) !== 0);
    });
  }

  function drawOneBreakable(pos, open) {
    const x = (pos % view.cols) + 0.5;
    const y = Math.floor(pos / view.cols) + 0.5;
    ctx.save();
    roundRect(ctx, x - 0.38, y - 0.38, 0.76, 0.76, 0.16);
    ctx.fillStyle = open ? "rgba(19,53,45,0.65)" : "rgba(24,34,24,0.92)";
    ctx.fill();
    ctx.strokeStyle = open ? "rgba(93,155,120,0.45)" : "rgba(226,162,76,0.62)";
    ctx.lineWidth = 0.03;
    ctx.stroke();
    if (open) {
      ctx.strokeStyle = "rgba(93,155,120,0.65)";
      ctx.lineWidth = 0.035;
      ctx.beginPath();
      ctx.arc(x - 0.22, y + 0.18, 0.1, 0.1, Math.PI * 1.4);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(x + 0.22, y - 0.18, 0.1, Math.PI, Math.PI * 2.2);
      ctx.stroke();
    } else {
      // 交错枯枝
      ctx.strokeStyle = C.amber;
      ctx.lineWidth = 0.045;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x - 0.28, y + 0.3);
      ctx.bezierCurveTo(x - 0.1, y + 0.1, x + 0.1, y + 0.1, x + 0.28, y - 0.3);
      ctx.moveTo(x + 0.28, y + 0.3);
      ctx.bezierCurveTo(x + 0.1, y + 0.06, x - 0.06, y - 0.02, x - 0.28, y - 0.3);
      ctx.stroke();
      ctx.strokeStyle = "rgba(255,207,122,0.55)";
      ctx.lineWidth = 0.02;
      ctx.beginPath();
      ctx.moveTo(x - 0.16, y + 0.22);
      ctx.lineTo(x + 0.16, y - 0.22);
      ctx.stroke();
      drawLeaf(ctx, x + 0.22, y + 0.22, 0.11, 0.05, -0.8, C.leafHi, 0.65);
    }
    ctx.restore();
  }

  function drawExit(runtime, state) {
    const pos = runtime.exit;
    const x = (pos % runtime.cols) + 0.5;
    const y = Math.floor(pos / runtime.cols) + 0.5;
    const open = state.mask === runtime.allMask;
    ctx.save();
    const glow = ctx.createRadialGradient(x, y, 0.05, x, y, open ? 1.8 : 1.05);
    glow.addColorStop(0, open ? "rgba(255,211,122,0.55)" : "rgba(255,211,122,0.15)");
    glow.addColorStop(1, "rgba(255,211,122,0)");
    ctx.fillStyle = glow;
    ctx.fillRect(x - 1.9, y - 1.9, 3.8, 3.8);
    // 拱门
    ctx.beginPath();
    ctx.moveTo(x - 0.32, y + 0.38);
    ctx.lineTo(x - 0.32, y - 0.07);
    ctx.arc(x, y - 0.07, 0.32, Math.PI, 0);
    ctx.lineTo(x + 0.32, y + 0.38);
    ctx.closePath();
    ctx.fillStyle = open ? "rgba(255,207,122,0.92)" : "rgba(23,45,37,0.95)";
    ctx.fill();
    ctx.strokeStyle = open ? C.lanternHi : "rgba(169,201,186,0.65)";
    ctx.lineWidth = 0.035;
    ctx.stroke();
    if (!open) {
      ctx.strokeStyle = "rgba(169,201,186,0.7)";
      ctx.lineWidth = 0.03;
      for (let i = -1; i <= 1; i += 1) {
        ctx.beginPath();
        ctx.moveTo(x + i * 0.13, y - 0.22);
        ctx.lineTo(x + i * 0.13, y + 0.28);
        ctx.stroke();
      }
      ctx.beginPath();
      ctx.arc(x, y + 0.06, 0.04, 0, TAU);
      ctx.fillStyle = C.muted;
      ctx.fill();
    } else {
      ctx.beginPath();
      ctx.moveTo(x - 0.12, y + 0.3);
      ctx.lineTo(x, y + 0.06);
      ctx.lineTo(x + 0.12, y + 0.3);
      ctx.strokeStyle = "rgba(7,26,23,0.8)";
      ctx.lineWidth = 0.04;
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawOrchids(runtime, state, time) {
    runtime.orchidPositions.forEach((pos, bit) => {
      if (pos >= 0) drawOneOrchid(pos, bit, runtime, state, time);
    });
  }

  function drawOneOrchid(pos, bit, runtime, state, time) {
    const x = (pos % runtime.cols) + 0.5;
    const y = Math.floor(pos / runtime.cols) + 0.5;
    const collected = (state.mask & (1 << bit)) !== 0;
    ctx.save();
    if (collected) {
      ctx.globalAlpha = 0.35;
      ctx.strokeStyle = C.moss;
      ctx.lineWidth = 0.03;
      ctx.beginPath();
      ctx.moveTo(x, y + 0.3);
      ctx.quadraticCurveTo(x - 0.08, y + 0.1, x, y - 0.02);
      ctx.stroke();
      drawLeaf(ctx, x - 0.12, y + 0.18, 0.11, 0.045, 0.5, C.moss, 0.8);
      drawLeaf(ctx, x + 0.13, y + 0.12, 0.1, 0.04, -0.5, C.moss, 0.7);
      ctx.restore();
      return;
    }
    const pulse = 0.88 + (time ? Math.sin(time / 640 + bit) * 0.07 : 0);
    const halo = ctx.createRadialGradient(x, y, 0.02, x, y, 1.05 * pulse);
    halo.addColorStop(0, "rgba(213,255,247,0.46)");
    halo.addColorStop(0.42, "rgba(104,217,197,0.2)");
    halo.addColorStop(1, "rgba(104,217,197,0)");
    ctx.fillStyle = halo;
    ctx.fillRect(x - 1.2, y - 1.2, 2.4, 2.4);
    for (let i = 0; i < 5; i += 1) {
      const a = -Math.PI / 2 + (i * TAU) / 5;
      drawLeaf(
        ctx,
        x + Math.cos(a) * 0.215,
        y + Math.sin(a) * 0.215,
        0.18,
        0.092,
        a + Math.PI / 2,
        i % 2 ? C.orchid : C.orchidDeep,
        0.97,
      );
    }
    ctx.beginPath();
    ctx.arc(x, y, 0.1, 0, TAU);
    ctx.fillStyle = C.lanternHi;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(x, y, 0.035, 0, TAU);
    ctx.fillStyle = "rgba(7,26,23,0.7)";
    ctx.fill();
    ctx.strokeStyle = "rgba(213,255,247,0.65)";
    ctx.lineWidth = 0.028;
    ctx.beginPath();
    ctx.moveTo(x, y + 0.12);
    ctx.quadraticCurveTo(x - 0.03, y + 0.28, x + 0.03, y + 0.4);
    ctx.stroke();
    drawLeaf(ctx, x - 0.16, y + 0.32, 0.13, 0.052, 0.55, C.moss, 0.75);
    drawLeaf(ctx, x + 0.16, y + 0.33, 0.12, 0.048, -0.55, C.moss, 0.65);
    ctx.restore();
  }

  function drawPlayer(runtime, state, time, phase) {
    const pos = state.pos;
    const x = (pos % runtime.cols) + 0.5;
    const y = Math.floor(pos / runtime.cols) + 0.5;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    const glow = ctx.createRadialGradient(x, y, 0.03, x, y, 2.65);
    glow.addColorStop(0, "rgba(255,207,122,0.5)");
    glow.addColorStop(0.32, "rgba(255,207,122,0.2)");
    glow.addColorStop(1, "rgba(255,207,122,0)");
    ctx.fillStyle = glow;
    ctx.fillRect(x - 2.8, y - 2.8, 5.6, 5.6);
    ctx.globalCompositeOperation = "source-over";
    // 斗篷与提灯
    ctx.beginPath();
    ctx.arc(x - 0.05, y - 0.01, 0.34, 0, TAU);
    ctx.fillStyle = C.leafDark;
    ctx.fill();
    ctx.strokeStyle = phase === "caught" ? C.danger : C.moss;
    ctx.lineWidth = 0.055;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x + 0.16, y + 0.03, 0.16, 0, TAU);
    ctx.fillStyle = C.lantern;
    ctx.fill();
    ctx.strokeStyle = C.lanternHi;
    ctx.lineWidth = 0.03;
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x + 0.16, y - 0.15);
    ctx.quadraticCurveTo(x + 0.23, y - 0.28, x + 0.31, y - 0.26);
    ctx.strokeStyle = C.lanternHi;
    ctx.lineWidth = 0.034;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x + 0.11, y + 0.01, 0.052, 0, TAU);
    ctx.fillStyle = C.lanternHi;
    ctx.fill();
    if (phase === "caught") {
      ctx.strokeStyle = C.danger;
      ctx.globalAlpha = 0.8;
      ctx.lineWidth = 0.035;
      ctx.beginPath();
      ctx.arc(x, y, 0.45, 0, TAU);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawPatrols(runtime, state, time, phase) {
    const positions = runtime.patrolAt[state.tmod];
    for (let i = 0; i < positions.length; i += 1) {
      const pos = positions[i];
      const x = (pos % runtime.cols) + 0.5;
      const y = Math.floor(pos / runtime.cols) + 0.5;
      const color = i % 2 === 0 ? C.danger : C.gold;
      const bob = time ? Math.sin(time / 420 + i) * 0.035 : 0;
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const glow = ctx.createRadialGradient(x, y + bob, 0.02, x, y + bob, 1.0);
      glow.addColorStop(0, i % 2 === 0 ? "rgba(255,157,108,0.58)" : "rgba(244,198,106,0.55)");
      glow.addColorStop(1, i % 2 === 0 ? "rgba(255,157,108,0)" : "rgba(244,198,106,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(x - 1.2, y - 1.2, 2.4, 2.4);
      ctx.globalCompositeOperation = "source-over";
      ctx.beginPath();
      ctx.ellipse(x - 0.14, y + bob - 0.03, 0.14, 0.085, -0.6, 0, TAU);
      ctx.fillStyle = "rgba(255,240,200,0.28)";
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(x + 0.14, y + bob - 0.03, 0.14, 0.085, 0.6, 0, TAU);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, y + bob, 0.17, 0, TAU);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x - 0.045, y + bob - 0.045, 0.055, 0, TAU);
      ctx.fillStyle = C.lanternHi;
      ctx.fill();
      ctx.strokeStyle = "rgba(7,26,23,0.6)";
      ctx.lineWidth = 0.018;
      ctx.beginPath();
      ctx.moveTo(x - 0.05, y + bob - 0.13);
      ctx.lineTo(x - 0.1, y + bob - 0.22);
      ctx.moveTo(x + 0.05, y + bob - 0.13);
      ctx.lineTo(x + 0.1, y + bob - 0.22);
      ctx.stroke();
      ctx.restore();
    }
  }

  function drawAtmosphere(runtime, state, time) {
    const { cols, rows } = runtime;
    // 薄雾
    for (let i = 0; i < 3; i += 1) {
      const mx = cols * (0.2 + i * 0.3) + (time ? Math.sin(time / 3600 + i) * 0.8 : 0);
      const my = rows * (0.3 + (i % 2) * 0.35);
      const g = ctx.createRadialGradient(mx, my, 0.1, mx, my, cols * 0.34);
      g.addColorStop(0, "rgba(155,214,255,0.055)");
      g.addColorStop(1, "rgba(155,214,255,0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, cols, rows);
    }
    // 雨丝
    const count = Math.round((cols * rows) / 9);
    ctx.save();
    ctx.strokeStyle = C.rain;
    ctx.lineCap = "round";
    for (let i = 0; i < count; i += 1) {
      const a = hash2(i, 3, 31);
      const b = hash2(i, 7, 37);
      const speed = 1.4 + a * 1.8;
      const px = a * (cols + 4) - 2;
      const py = ((b * (rows + 2) + (time ? (time / 1000) * speed : 0)) % (rows + 2)) - 1;
      const len = 0.22 + b * 0.34;
      ctx.globalAlpha = 0.07 + a * 0.1;
      ctx.lineWidth = 0.018;
      ctx.beginPath();
      ctx.moveTo(px, py);
      ctx.lineTo(px - len * 0.34, py + len);
      ctx.stroke();
    }
    ctx.restore();
    // 萤尘
    for (let i = 0; i < 18; i += 1) {
      const a = hash2(i, 11, 43);
      const b = hash2(i, 13, 47);
      const x = a * cols + (time ? Math.sin(time / 2300 + i) * 0.28 : 0);
      const y = b * rows + (time ? Math.cos(time / 2900 + i * 1.3) * 0.22 : 0);
      const g = ctx.createRadialGradient(x, y, 0, x, y, 0.13);
      g.addColorStop(0, "rgba(255,226,160,0.5)");
      g.addColorStop(1, "rgba(255,226,160,0)");
      ctx.fillStyle = g;
      ctx.fillRect(x - 0.15, y - 0.15, 0.3, 0.3);
    }
    // 四角暗角
    const vg = ctx.createRadialGradient(cols / 2, rows / 2, Math.min(cols, rows) * 0.28, cols / 2, rows / 2, Math.max(cols, rows) * 0.78);
    vg.addColorStop(0, "rgba(2,10,8,0)");
    vg.addColorStop(0.72, "rgba(2,10,8,0.18)");
    vg.addColorStop(1, "rgba(2,10,8,0.67)");
    ctx.fillStyle = vg;
    ctx.fillRect(0, 0, cols, rows);
  }

  function drawHintOverlay(runtime, state, actions) {
    if (!actions || !actions.length) return;
    let preview = state;
    const visited = [];
    for (const action of actions) {
      const result = applyAction(runtime, preview, action);
      if (!result.ok) break;
      preview = result.state;
      if (action !== "W") visited.push({ pos: preview.pos, wait: false });
      else visited.push({ pos: preview.pos, wait: true });
    }
    ctx.save();
    visited.forEach((item, index) => {
      if (item.wait) return;
      const x = (item.pos % runtime.cols) + 0.5;
      const y = Math.floor(item.pos / runtime.cols) + 0.5;
      ctx.globalAlpha = 0.9 - index * 0.18;
      ctx.strokeStyle = C.gold;
      ctx.lineWidth = 0.035;
      ctx.beginPath();
      ctx.arc(x, y, 0.3 - index * 0.03, 0, TAU);
      ctx.stroke();
      ctx.fillStyle = C.gold;
      ctx.beginPath();
      ctx.arc(x, y, 0.055, 0, TAU);
      ctx.fill();
    });
    ctx.restore();
  }

  function draw(runtime, state, options = {}) {
    if (!canvas.isConnected) return;
    const { rect } = prepare(runtime);
    if (rect.width < 2 || rect.height < 2) return;
    const time = options.still ? 0 : (options.time || 0);
    drawBackground(runtime);
    drawFloorAndWalls(runtime);
    drawPatrolLoops(runtime);
    drawArrowTiles(runtime);
    drawBreakables(runtime, state);
    drawExit(runtime, state);
    drawOrchids(runtime, state, time);
    drawPatrols(runtime, state, time, options.phase);
    drawPlayer(runtime, state, time, options.phase);
    drawHintOverlay(runtime, state, options.hintActions);
    drawAtmosphere(runtime, state, time);
  }

  return { draw, view };
}
