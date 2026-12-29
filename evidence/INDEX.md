# evidence/ 索引

本目录是「雨夜温室 · 提灯寻兰」交付证据。所有文件由仓库中的命令生成；命令在根目录 README 的“验证命令”和 `tests/README.md` 中。**不含本机绝对路径、用户名或凭据**。

| 文件 | 内容 | 生成命令 / 来源 |
| --- | --- | --- |
| `tests.txt` | Chromium 全量验收（浏览器 + 静态/数据/场景）的原始 pytest 输出 | `python -m pytest -q`（可选 `-p no:asyncio`） |
| `firefox-smoke.txt` | Firefox 冒烟（4 条）原始 pytest 输出 | `GLASSHOUSE_BROWSER=firefox python -m pytest -q -m smoke` |
| `node-tests.txt` | Node 规则/进度自测原始输出（20 pass） | `node --test reference/tests/rules.test.mjs reference/tests/progress.test.mjs` |
| `oracle.txt` / `oracle.json` | 独立 Python oracle：三关校验、最优回合 **85 / 104 / 144**、最短路径 | `python verifier/oracle.py --root . --out evidence/oracle.json --txt evidence/oracle.txt` |
| `mutants.txt` / `mutants.json` | 10 个语义变异体、指定检查与捕获结果 **10 / 10** | `python verifier/mutants/apply_mutants.py --out evidence/mutants.json --txt evidence/mutants.txt` |
| `clean-run.txt` | 只复制 `reference/` 到临时目录、禁外链、Chromium 三关按最优通关；**CLEAN RUN PASS** | `python scripts/clean_run.py` |
| `reference-images.txt` | 4 张参考图 `--check` 逐字节复核；**4 / 4 byte-identical** | `python input/render_reference.py --check` |
| `identify.txt` / `identify.json` | 题面、数据、联合指纹与文件哈希 | `python identify.py --text --out evidence/identify.txt`；`python identify.py --out evidence/identify.json` |
| `cross-check.txt` | 对 #9836、#10718 公开题包的内容文件逐文件哈希比对；**0 identical** | `python cross_check.py --root . --other 9836=... --other 10718=... --out evidence/cross-check.txt` |
| `rubric-lint.txt` | 30 条 / 权重 100 / 8 闸门 / 追溯覆盖的 lint 输出 | `python scripts/rubric_lint.py` |
| `environment.txt` | 测试环境版本（OS、Python、Node、pytest、Playwright、Chromium、Firefox） | `python scripts/capture_environment.py` |
| `sha256sums.txt` | 非 evidence 内容文件的 SHA-256 清单 | `python scripts/hash_repo.py` |
| `screenshots/` | 4 张参考图的副本：桌面、手机、第 2 关引路、胜利态 | `input/reference/*.png` 的副本 |
| `INDEX.md` | 本索引 | 人工维护 |

## 实测摘要（2026-12-29）

- 独立 oracle：L1 85、L2 104、L3 144 回合，三关 `all_valid: true`。
- 参考成品：clean run 三关 3★、回合 85/104/144、无外网请求与无 page/console error；参考图 4/4 逐字节一致。
- Node 自测 20 / 20；Chromium 全套 **37 passed**（26 浏览器 + 11 静态/数据/场景/证据）；Firefox 冒烟 **4 passed**（具体输出看 `tests.txt` 与 `firefox-smoke.txt`）。
- 星级边界：三关最优通关均为 3★；浏览器另以 L1 的 89 回合断言 2★、91 回合断言 1★（摘要、星数、最佳一致）。
- 语义变异体 10 / 10 被指定检查捕获；每个变异只改一处规则/一份副本，且由 Node 或 Playwright 检查判否。
- 可公开取得样本的逐文件内容哈希比较：0 个相同；未公开样本不可核验（见 `cross-check.txt` 与 `rubric.md` D4）。

## 版本

证据对应工作区源码；最终提交号由 ClawHunt 交付说明中的 Git commit 给出，因为仓库无法自包含自己的 commit 哈希。`sha256sums.txt` 与 `identify.*` 的哈希用于复核内容是否发生了未被记录的变化。
