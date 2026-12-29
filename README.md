# 雨夜温室 · 提灯寻兰

> Visual Coding 网页游戏 · 迷宫寻路 · 中等 · **ClawHunt #10189** 题包
>
> **一句话**：闭馆后的玻璃温室里，提灯人在 3 张固定迷宫（19×13、21×13、23×15）中找齐 3 盆夜光兰并到达出口；有等待、守夜萤闭环追迹、单向藤帘、2 次剪藤，以及按当前状态做状态图 BFS 的 2 次“引路”，以最优回合评 1–3 星。难度来自可测试的规则与状态，不靠地图面积或文案长度。

本仓库是**一道完整题目**，不是业务系统。四部分、参考实现、可复跑验证与证据都在同一仓库中；代码运行时**零构建、零外网、零运行时依赖**。

## 目录与四部分

| 题目要求的部分 | 交付物 | 说明 |
| --- | --- | --- |
| 1. 原始需求（多轮演进） | `brief.md`、`brief/README.md`、`brief/round-1.md`、`brief/feedback-1.md`、`brief/feedback-2.md` | R1 基础迷宫 → R2 追迹/藤帘/枯枝/引路 → R3 手机/触屏/可访问性/本地最佳；最终口径以 `brief.md` 为准 |
| 2. 输入素材 | `input/` | 三关 JSON、config、tokens、`VISUAL_SPEC.md`、数据字典、4 张 1440×900/390×844 参考图、渲染脚本与 `SHA256SUMS` |
| 3. 参考成品（可运行完整代码 + 构建说明） | `reference/` | 原生 HTML + CSS + ES 模块 + Canvas；零构建、零外网、零运行时依赖；`reference/README.md` 给运行、键位、规则与测试命令 |
| 4. 验收 rubric | `rubric.md`、`docs/TRACEABILITY.md`、`verifier/` | 30 条是/否判据：视觉 8、功能 12、定量 6、交付合规 4；权重 100；8 条阻断闸门；独立 Python oracle、10 个语义变异体 |

配套还有：`tests/`（Chromium + Firefox 验收检查）、`scripts/`（清理环境复跑、数据同步、指纹与哈希）、`evidence/`（原始输出、截图、哈希）、`identify.py`（题面/数据/联合指纹）、`cross_check.py`（与可公开取得的同批题包逐文件查重）。

**评测用法**：给解题者 `brief.md` + `input/`；`reference/` 与 `rubric.md` 由验收方使用。`brief/` 的历史稿只演示演进，不是另一套需求。

## 5 分钟上手

```bash
# 仅运行参考成品：不需要构建、不需要联网
python -m http.server 8080
# 浏览器打开 http://127.0.0.1:8080/reference/
```

键盘：方向键/WASD 移动，空格等待，`H` 引路，`R` 重开本关。手机/窄屏下使用画面底部的方向键与引路/等候/重开按钮。`?still=1` 冻结环境动画；`?level=1|2|3` 直达关卡。

## 实测结果（2026-12-29）

测试环境版本见 `evidence/environment.txt`（Python 3.14.0、Node v24.14.0、pytest 9.2.0、Playwright 1.62.0、Chromium 151、Firefox 153）。原始输出见 `evidence/`。

| 项 | 结果 | 证据 |
| --- | --- | --- |
| 三关全局最优回合（独立 Python oracle） | L1 **85**、L2 **104**、L3 **144**；全部数据校验通过 | `evidence/oracle.txt`、`evidence/oracle.json` |
| Node 规则/进度自测 | **20 / 20** 通过 | `evidence/node-tests.txt` |
| Chromium 验收检查（浏览器 + 静态/数据/场景校验） | 通过；原始列表见文件 | `evidence/tests.txt` |
| 2★ / 1★ 胜利边界（浏览器） | L1 以 **89** 回合通关 → 2★，以 **91** 回合通关 → 1★；摘要、最佳与星数一致 | `tests/test_browser.py::test_win_overlay_star_boundaries_2_and_1`、`evidence/tests.txt` |
| Firefox 冒烟（`-m smoke`） | 通过 | `evidence/firefox-smoke.txt` |
| 10 个语义变异体 | **10 / 10** 被指定检查捕获 | `evidence/mutants.json`、`evidence/mutants.txt` |
| 清理环境复跑（只复制 `reference/`，禁外链） | 三关均按最优回合通关、3★；无外网请求、无 page/console error；**CLEAN RUN PASS** | `evidence/clean-run.txt` |
| 4 张参考图可复现 | **4 / 4** 逐字节一致（同环境） | `evidence/reference-images.txt` |
| 参考图尺寸 | 1440×900 ×3，390×844 ×1 | `input/reference/`、`tests/test_pack.py` |
| 与可公开取得的同批题包逐文件比对 | 内容文件相同数 **0**（对 #9836、#10718） | `evidence/cross-check.txt` |
| 题面/数据/联合指纹 | 见 `evidence/identify.txt`、`evidence/identify.json` | `identify.py` |
| 交付清单哈希 | 非 evidence 文件清单见 `evidence/sha256sums.txt` | `scripts/hash_repo.py` |

> 测试数量不代表题目质量；这里的每个数字都有 `evidence/` 中的原始输出和 `tests/` 中的复现命令。`evidence/tests.txt` 记录的是当次实际运行的版本；最终提交号在平台交付说明中给出（仓库本身无法自包含自己的 commit）。

## 验收标准对照

1. **四部分齐全、放一个目录/仓库**：`brief/`、`input/`、`reference/`、`rubric.md` + `README.md` 映射；`tests/test_pack.py::test_required_files_exist_and_are_non_empty` 逐项检查文件存在且非空。 
2. **参考成品在干净环境启动运行、与原始需求逐条对应、达可交付水准**：运行时零依赖；`scripts/clean_run.py` 只复制 `reference/` 到临时目录、禁外链、在 Chromium 中走完三关（85/104/144 回合、3★、无报错）。功能/视觉对应见 `rubric.md` 与 `docs/TRACEABILITY.md`。 
3. **rubric 对视觉、功能、定量各可判定是/否**：`rubric.md` 30 条全为是/否，含视觉 8、功能 12、定量 6、交付合规 4，每条有判据、检查方法、反例；8 条阻断闸门；`scripts/rubric_lint.py` 验证权重、数量、闸门与追溯覆盖。 
4. **附素材来源与授权说明（覆盖训练并允许改写）**：`SOURCES_AND_LICENSES.md` + `LICENSE`（MIT，代码）+ `LICENSE-DOCS.md`（CC BY 4.0，文档/数据/参考图，含官方法律文本）；明确覆盖 AI 模型训练、评测与改写加工；无真实数据、凭证、个人隐私或第三方未授权素材。 
5. **属指定场景与题型，不与其他单重复**：迷宫寻路·网页游戏·中等；`identify.py` 给出题面/数据/联合 SHA-256；`cross_check.py` 对可公开取得的 #9836、#10718 内容文件比对为 0 相同。**无法查看其他未公开投稿/客户内部版本**，该部分只能由平台侧做最终比对，本包不宣称已证明全量/语义不重复。

## 验证命令

先安装验证工具（只在需要跑测试时；运行成品不需要）：

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium firefox
```

```bash
# Node 规则与进度自测（20 条）
node --test reference/tests/rules.test.mjs reference/tests/progress.test.mjs

# Chromium 全量验收（浏览器 + 静态/数据/场景）
python -m pytest -q

# Firefox 冒烟（observability）
$env:GLASSHOUSE_BROWSER = "firefox"; python -m pytest -q -m smoke   # PowerShell
# GLASSHOUSE_BROWSER=firefox python -m pytest -q -m smoke             # bash

# 独立复算
python verifier/oracle.py --root . --out evidence/oracle.json --txt evidence/oracle.txt

# 10 个语义变异体（约 1–2 分钟）
python verifier/mutants/apply_mutants.py --out evidence/mutants.json --txt evidence/mutants.txt

# 只复制 reference 的清理环境三关复跑
python scripts/clean_run.py

# 参考图复现、题面/数据指纹、rubric 结构与哈希
python input/render_reference.py --check
python scripts/hash_inputs.py
python identify.py --json
python identify.py --text
python scripts/rubric_lint.py
python scripts/capture_environment.py
python scripts/hash_repo.py
```

与公开题包比对（需要本机可访问那些仓库；本包证据中使用的是 2026-12-29 的快照）：

```bash
git clone --depth 1 https://github.com/laisy25/clawhunt-9836-eaves-post /tmp/9836
git clone --depth 1 https://github.com/laisy25/clawhunt-10718-voice-dashboard /tmp/10718
python cross_check.py --root . --other 9836=/tmp/9836 --other 10718=/tmp/10718
```

测试使用本地静态服务器与 Playwright；`tests/test_pack.py` 会校验 evidence 存在，因此请先按上面命令生成/保留 evidence。测试运行中不访问外部网络（只有首次安装浏览器包时需要网络）。

## 难度与设计取舍

- **中等难度来自哪里**：不是地图大。三张图分别 19×13、21×13、23×15；核心是回合制状态、追迹闭环与相位、等待、单向入口、枯枝与有限剪藤、追迹末回合碰撞，以及按“位置 + 采集掩码 + 剪藤 + 开枝掩码 + 回合相位”求最短安全路线的引路。引路必须同时考虑这些变量；任何一条忽略都会改变最优值或给出危险路线。 
- **确定性**：规则状态只在输入时推进；渲染与环境动画不参与判定。`?still=1` 与 reduced-motion 只影响画面。巡逻位置按 `(phase + t) mod loop.length` 计算；没有随机数。 
- **参考成品实现**：零构建原生 Web（`reference/src/rules.js` 纯函数内核，`render.js` Canvas 场景，`main.js` 控制器与可访问性，`progress.js` 最佳存取）。数据副本与 `input/` 字节一致并用 manifest 校验。 
- **为什么 3 关**：配合“找齐三盆兰再回出口”的巡游目标，给出难度渐进（1 只追迹 → 2 只追迹 + 2 次引路/剪藤变化），同时让单关仍可在 1–3 分钟内完成。 
- **为什么做 30 条 rubric 和 8 个闸门**：把“能跑”与“看着像”与“数值对”分开；阻断闸门只保留会导致错误交付的核心项（数据、追迹/碰撞、采集/出口、剪藤、引路、评星/最佳、最优值、清理复跑）。

## 来源、制作方式与许可（请先读）

- **虚构委托**：青岚植物园、夜游温室展、三轮委托与故事均为本题包**原创虚构**；不是真实客户/真实机构/真实项目的委托，也不是真实材料脱敏。 
- **AI 制作**：题目、地图、视觉、参考成品、测试、文档与参考图由 **AI 代理团队编写与实现，AI 辅助制作**；**无真人客户、无真人设计师/前端工程师的署名、指导、审阅或验收**。本包不把未发生的事写成资历、案例或验收。 
- **来源条款**：客户模板句“真实委托脱敏，或由设计师、前端工程师等从业者按真实项目制作”在本包**不成立**；本包如实披露，不声称已满足或获豁免。是否接受该来源路径由买方/验收方判断，存在被拒收的风险。 
- **无第三方素材**：不使用第三方图片、照片、图标字体、Web 字体文件、音乐、音效、地图/关卡数据或 UI 框架；界面只用系统字体。参考图由本包代码渲染。 
- **许可**：代码 MIT（`LICENSE`）；文档、数据、参考图 CC BY 4.0（`LICENSE-DOCS.md`，含 Creative Commons 官方法律文本）；两者都明确允许用于 AI 模型训练、评测、微调、蒸馏与改写加工。署名建议与适用范围见 `SOURCES_AND_LICENSES.md`。 
- **数据边界**：无真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容。 
- **旧作引用**：同团队 `Eaves Post`（#9836，平台跳跃·中等）与 `Voice Dashboard`（#10718，舆情看板·专家）为**已提交、待验收、不是已验收**的公开题包；仅作为交付结构前例，不在本仓库中，也未复制其文件。 
- **不可确认项**：未公开的其他投稿/客户内部版本无法核对；没有真人专业审阅；参考图逐字节可复现性限定在同工具/浏览器环境（`evidence/environment.txt`），跨 GPU/字体环境需以 `--check` 容差说明为准；WebKit/Safari 与真机未做逐像素保证。

## 已知限制

- 参考成品是题目包内的紧凑参考实现，不是生产级展陈软件：无后端、无账号、无云存档、无音效、无社交/排行，无真实观众数据。 
- 不提供 WebKit/Safari 或真机的逐像素保证；自动化覆盖 Chromium 全流程与 Firefox 冒烟。 
- 3★ 由三关最优通关在浏览器中验证；2★/1★ 的胜利界面由 L1 的 89/91 回合浏览器用例验证。2★/1★ 没有另生成参考截图；参考图只覆盖三关最优的 3★ 胜利态，这一视觉项仍可按 rubric 人工核对。 
- `rubric.md` 的 V3/V4/V7 有一部分是人工二值判断（层次、形状/图例、对比度抽样），不能由测试数量代替。 
- D4 的“0 相同”只覆盖可公开取得的样本；语义/全平台去重仍需平台侧确认。

## 文件地图

```
brief.md                    最终需求（R1–R3 合并）
brief/                      R1 历史稿、两轮客户反馈与演进说明
input/                      数据、配置、令牌、视觉规范、4 张参考图、数据字典与哈希
reference/                  参考成品（零构建静态 Web）+ 自测与运行说明
tests/                      Chromium 验收、Firefox 冒烟、静态/数据/场景校验
verifier/oracle.py          独立 Python 状态图 BFS 验收器
verifier/mutants/           10 个语义变异体及运行器
scripts/                    clean_run、静态服务器、数据同步、rubric lint、哈希与顺手环境记录
rubric.md                   30 条是/否验收（8 条阻断闸门）
docs/TRACEABILITY.md        rubric → 检查 → 证据追溯
SOURCES_AND_LICENSES.md     来源、授权、AI 制作与来源条款披露
LICENSE / LICENSE-DOCS.md   MIT / CC BY 4.0（含官方 CC 法律文本）
identify.py / cross_check.py 题面/数据指纹与逐文件查重
evidence/                   原始输出、截图、哈希、环境、索引
```

---

*雨夜温室 · 提灯寻兰 · ClawHunt #10189 · 原创合成题包 · AI 辅助制作 · 无真人委托/署名*
