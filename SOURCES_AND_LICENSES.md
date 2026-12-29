# 来源与许可（SOURCES_AND_LICENSES）

本题包：**雨夜温室 · 提灯寻兰**（Visual Coding 网页游戏·迷宫寻路·中等，ClawHunt #10189）。本文件说明每一类内容的来源、制作方式、许可和对客户的边界；它是仓库与交付说明的一部分。

## 1. 来源与制作方式（必读）

- **委托来源**：`brief.md`、`brief/round-1.md`、`brief/feedback-1.md`、`brief/feedback-2.md` 中的“青岚植物园 · 夜游温室展”及三轮往来均为**原创虚构**，由本题包制作方为 Visual Coding 评测数据制作而撰写。它不是任何真实机构、真实客户或真实项目的委托，也不是从任何客户材料脱敏得到。
- **制作方式**：题目、规则、地图、视觉规范、参考成品、验收器、测试、文档与参考图由 **AI 代理团队编写与实现，AI 辅助制作**；制作过程中使用程序、浏览器与自动测试检查一致性。**无真人客户、无真人设计师/前端工程师的署名、指导、审阅或验收**。
- **来源条款适用性（客户模板句）**：客户模板句为“【来源】真实委托脱敏，或由设计师、前端工程师等从业者按真实项目制作。”本包**不满足**该句描述的任一情形：它既不是真实委托脱敏，也不是由真人从业者按真实项目制作；没有真人署名。我们如实披露，**不声称满足、已获豁免或已获买方确认**；“来源路径”是否被接受属于买方/验收方的判断，存在被拒收的风险。本包没有用任何方式把原创虚构说成真实项目，也没有拿面试/资历/验收经历作证。
- **第三方素材**：任务内容（题目、地图、视觉、代码、测试、参考图、图标与界面图形）均为原创合成；不使用第三方图片、照片、图标字体、Web 字体文件、音乐、音效、地图数据、关卡数据或 UI 框架。界面只使用操作系统/浏览器已有的系统字体栈；不随包分发字体文件。`LICENSE-DOCS.md` 中 Creative Commons 的官方法律文本是许可文本本身，不是任务素材，来源见第 5 节。
- **真实数据与隐私**：不含真实生产数据、真实用户/访客记录、有效凭证、API 密钥、个人隐私、聊天记录或未获授权的第三方内容。三张地图、追迹、关卡名和“青岚植物园”均为合成。
- **参考图**：`input/reference/*.png` 是用本仓库的参考成品经 `input/render_reference.py` 在自己的 Chromium/Playwright 环境中渲染的截图；不是拍摄、图库或第三方设计稿。截图中的文字、图形与界面由本包代码生成。
- **团队旧作（仅引用，不复制）**：同团队另有公开题包 `Eaves Post`（ClawHunt #9836，平台跳跃·中等）与 `Voice Dashboard`（ClawHunt #10718，舆情看板·专家），状态为**已提交、待验收、不是已验收案例**。它们仅作为交付结构的前例被引用，未参与本包的代码、地图、数据、图片或文本；它们的内容不在本仓库中，也不作为本包的验收证据。链接：<https://github.com/laisy25/clawhunt-9836-eaves-post>、<https://github.com/laisy25/clawhunt-10718-voice-dashboard>。
- **验证工具**：见第 4 节。它们只用于验证，不是题目素材，也不随运行时分发。

## 2. 许可与授权范围

本包在正式交付后按下列许可发布。该许可**明确覆盖 AI 模型的训练、评测、微调、蒸馏与改写加工**；可复制、分发、公开传播、修改、改编与再创作，包括商业用途。权利人/出让人为本题包作者（AI 辅助原创；见 `LICENSE` 的版权行）。

| 内容 | 文件/目录（示例） | 许可 |
| --- | --- | --- |
| 代码：参考成品、验收器、脚本、测试 | `reference/index.html`、`reference/styles.css`、`reference/src/**`、`reference/tests/**`、`verifier/**`、`scripts/**`、`tests/**`、`identify.py`、`cross_check.py` | **MIT**（见 `LICENSE`） |
| 文档、题目、数据、参考图、证据 | `brief.md`、`brief/**`、`input/levels.json`、`input/config.json`、`input/tokens.json`、`input/VISUAL_SPEC.md`、`input/README.md`、`input/reference/*.png`、`rubric.md`、`README.md`、`docs/**`、`evidence/**` | **CC BY 4.0**（见 `LICENSE-DOCS.md`，含官方 CC BY 4.0 法律文本） |

- 署名建议：`雨夜温室 · 提灯寻兰 task pack (ClawHunt #10189) — CC BY 4.0`；可附本仓库链接。
- 没有附加“仅非商业”“不得训练”“不得再发布”等限制；上述许可中的权利是额外的，不替代法律允许的使用。
- 若买方需要的是不允许再分发的排他交付，请注意本包按上述公开许可发布；请在授标前提出，另行协商。当前仓库按公开交付准备。
- 代码、数据与参考图均为本次原创且有权许可；没有第三方素材需要再授权。

## 3. 素材清单与可追溯性

- `input/SHA256SUMS`：`input/` 中 10 个素材文件的 SHA-256；`scripts/hash_inputs.py` 可重建。
- `reference/data/manifest.json`：`input/levels.json`、`config.json`、`tokens.json` 的副本哈希与字节数；`scripts/sync_data.py` 可重建。副本与输入一致性由 `tests/test_pack.py` 检查。
- `identify.py`：题面（`brief.md`）、数据（三份 JSON）与联合键的 SHA-256；用于同结构查重。
- `cross_check.py`：对可公开取得的同批题包做内容文件逐文件 SHA-256 比对；本次对 #9836、#10718 的结果见 `evidence/cross-check.txt`。
- `evidence/sha256sums.txt`：非 evidence 文件的哈希清单；`scripts/hash_repo.py` 可重建。
- 参考图可复现性：`python input/render_reference.py --check`，记录见 `evidence/reference-images.txt`（同工具/同浏览器版本下逐字节一致；不同 GPU/字体环境可能需要按 `--check` 的容差/环境说明复核）。

## 4. 验证工具与第三方软件

以下工具仅用于验证或生成参考图，**不随运行时成品分发**；运行时只需要现代浏览器和一个本地静态 HTTP 服务器，零构建、零外网、零运行时依赖。

| 工具 | 用途 | 许可证（以其官方仓库为准） |
| --- | --- | --- |
| Python | 运行 oracle、测试脚本、清理环境复跑 | PSF License 2.0 — <https://docs.python.org/3/license.html> |
| Node.js | 运行 `reference/tests/*.test.mjs` 规则/进度自测 | MIT — <https://github.com/nodejs/node/blob/main/LICENSE> |
| pytest | Python 测试运行器 | MIT — <https://docs.pytest.org/en/stable/license.html> |
| Playwright | 浏览器驱动（Chromium、Firefox） | Apache-2.0 — <https://github.com/microsoft/playwright/blob/main/LICENSE> |
| Chromium | 参考图、全流程与清理环境复跑 | BSD-style — <https://chromium.googlesource.com/chromium/src/+/main/LICENSE> |
| Firefox | 冒烟 | MPL-2.0 — <https://www.mozilla.org/MPL/2.0/> |

- 未在上述列表中的系统字体由操作系统/浏览器提供，未随包分发。
- 测试依赖的版本记录见 `evidence/environment.txt`；参考运行时无依赖。

## 5. 法律文本

- `LICENSE`：MIT 全文（代码）。
- `LICENSE-DOCS.md`：CC BY 4.0 的适用范围、授权说明与 **Creative Commons 官方法律文本**（2026-12-29 取自 <https://creativecommons.org/licenses/by/4.0/legalcode.txt>）；法律文本为 CC 官方文本，是许可文件而非题目素材。

## 6. 使用与披露边界

- 本包面向做题者时只提供 `brief.md` 与 `input/`；`reference/` 与 `rubric.md` 由验收方使用。若将 `reference/` 交给解题者，会削弱题目作为评测题的作用。
- 公开仓库包含题目包、参考实现、测试与证据；不包含客户私有数据、真实个人信息、凭据、平台内部定价或内部流程。
- 本次没有对未公开的其他投稿、客户内部版本或平台未公开数据做比对；`D4` 的 0 相同结论只覆盖可公开取得的样本，不能证明全平台/语义层面不重复。平台侧可另行比对。

---

版本：1（2026-12-29）。如需补充素材或许可变更，将在本文件与仓库提交历史中留痕。
