# reference/ —— 参考成品

这是「雨夜温室 · 提灯寻兰」的可运行参考实现：**原生 HTML + CSS + ES 模块 + Canvas**，运行时零构建、零外网、零第三方依赖。它既是题目的参考解，也是 rubric 中视觉/功能/定量检查的对象。

## 运行

在**仓库根目录**启动本地静态服务器：

```bash
python -m http.server 8080
# 打开 http://127.0.0.1:8080/reference/
```

为什么需要 HTTP：页面使用 ES 模块与 `fetch()` 读取 `data/`；直接双击 `index.html` 的 `file://` 通常会被浏览器的模块/同源策略拦截。任意静态服务器都可以；不需要 Node、npm、构建步骤或网络。

- 打开即进入第 1 关，无需开始页；右上/顶部可切三关。
- `?still=1` 冻结环境动画（规则/操作不受影响，便于截图与低功耗）；`?level=1|2|3` 直达关卡（`level` 范围 1–3）。
- 本参考不包含音频；浏览器无需额外权限。

## 操作

| 输入 | 动作 |
| --- | --- |
| 方向键 / `W` `A` `S` `D` | 逐格移动（上/左/下/右） |
| 空格（棋盘/页面获得焦点时）或“等候”按钮 / 方向键中央“停” | 等待一回合 |
| `H` 或“引路”按钮 | 使用一次引路（每关每局 2 次） |
| `R` 或“重开本关”按钮 | 本局重置，保留本关最佳 |
| 触屏方向键与按钮 | 与键盘等价；窄屏下 D-pad 与三枚主按钮同卡出现在棋盘之后 |

空格的细节：如果焦点在一个按钮上，空格会激活该按钮（浏览器标准行为）；点击“引路/等候/重开”或做一次移动后，焦点会回到棋盘。这是为了既保留按钮可达性，又让空格等待可用。

## 规则与数据

规则以 `../input/README.md` 和 `../brief.md` 为准。实现要点：

- `src/rules.js`：纯函数规则内核（无 DOM）。`compileLevel` 读入 `levels.json` + `config.json`；`applyAction` 完成“玩家动作 → 追迹前进 → 回合末碰撞/采集/剪藤/胜利”；`solve` 用状态图 BFS 求最短安全动作序列；`starsFor` 实现 3/2/1 星阈值。
- `src/render.js`：Canvas 场景（绿篱、石径、追迹闭环、藤帘箭头、枯枝、出口、夜光兰、提灯人、雨、薄雾、萤尘、引路圆环），只读渲染。
- `src/main.js`：加载数据、令牌主题、HUD、引路面板、键盘/触屏/按钮、最佳成绩、覆盖层与焦点管理、`aria-live`、`?still`/`?level`、动画循环。
- `src/progress.js`：`localStorage` 最佳存取；读写抛错时降级为内存并让界面提示。
- `data/`：`input/levels.json`、`config.json`、`tokens.json` 的字节副本；`manifest.json` 记录哈希。**不要只改副本**；改输入后运行 `python scripts/sync_data.py` 同步。`tests/test_pack.py` 会检查一致。

游戏是回合制：不依赖实时时钟、不依赖 `requestAnimationFrame` 推进规则；追迹按 `(phase + t) mod loop.length` 前进，回合末按坐标判碰撞。`tests/scenarios.json` 中“无安全路线”和“被追迹抓住”的场景路径由独立 oracle 复核。

## 自测

```bash
# Node 规则/进度自测（20 条；Node 20+）
node --test reference/tests/rules.test.mjs reference/tests/progress.test.mjs

# Chromium 全流程（从仓库根目录；需 pytest + Playwright + Chromium）
python -m pytest -q tests/test_browser.py

# Firefox 冒烟四个关键流程
$env:GLASSHOUSE_BROWSER = "firefox"; python -m pytest -q -m smoke   # PowerShell
# GLASSHOUSE_BROWSER=firefox python -m pytest -q -m smoke             # bash
```

浏览器测试用本地静态服务器、独立 oracle 和真实键盘/点击驱动；关闭 `file://` 限制、无外部网络请求。完整验收（含静态/数据/场景/证据）见 `../tests/README.md` 与 `../evidence/`。

## 文件地图

```
index.html          页面骨架、HUD、面板、覆盖层、ARIA 语义
styles.css          响应式布局、主题变量（由 tokens.json 注入）、动效降级
src/rules.js        规则内核：compileLevel / applyAction / solve / starsFor
src/render.js       Canvas 与图元
src/main.js         控制器、输入、状态、持久化、焦点与可访问性
src/progress.js     最佳成绩的 localStorage 封装
data/               input 的三份 JSON 副本 + manifest.json
tests/              Node 自测（rules / progress）
```

## 已知限制

- 这是题包内的紧凑参考实现，不是生产级展陈系统：无后端/账号/云存档、无音效、无社交/排行；一次只在本机浏览器里玩一个页面。
- 参考图与环境动画在 `?still=1` 或 reduced-motion 下冻结；正常模式的环境粒子只是视觉，不参与规则。
- 参考成品以 Chromium 为全流程目标，Firefox 做冒烟；未对 WebKit/Safari 与真机做逐像素保证。
- 450/600 等任意视口宽度不是独立设计基准；主要基准是 1440×900、768×1024、390×844 与 320 宽。
