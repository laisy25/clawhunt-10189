# tests/ —— 验收检查

这些测试是本题包对**参考成品**的验收检查，也是 `rubric.md` 中自动项的复现方式。对其它解题者的提交，验收方按 rubric 的可观察行为核对；不要求复用本包的 `data-testid` 或测试文件。

## 环境

- Python 3.10+（本项目实测 3.14.0）
- Node.js 20+（实测 v24.14.0；仅 Node 自测与 `test_pack.py` 的 Node 子进程需要）
- `python -m pip install -r requirements.txt`
- `python -m playwright install chromium firefox`（首次安装浏览器需要网络；测试运行本身不访问外网）

## 检查组成

| 文件 | 内容 | 数量（当前实测） |
| --- | --- | --- |
| `reference/tests/rules.test.mjs` | 规则内核：编译、最优、移动/等待、巡逻、碰撞、兰、出口、枯枝、单向、星级、求解安全 | 14 |
| `reference/tests/progress.test.mjs` | 最佳读写、脏数据、异常降级、更差成绩不覆盖 | 6 |
| `tests/test_browser.py` | Chromium 全流程：加载、布局、键盘/触屏、引路、无路、次数用尽、失败、三关最优通关、2★/1★ 胜利边界（L1 89/91 回合）、最佳/存储、切关/重开、焦点与可访问性 | 26 |
| `tests/test_pack.py` | 四部分、数据副本/manifest、参考图尺寸/哈希、无外链、来源许可、rubric 结构、oracle、场景复核、evidence 与 Node 子进程 | 11 |
| Firefox 冒烟（`-m smoke`） | 加载、基础键位、引路扣次、第 1 关最优通关 | 4 |

合计：Chromium 全套 **37 项**（26 + 11），Node **20 项**，Firefox 冒烟 **4 项**。数量以 `evidence/tests.txt`、`evidence/node-tests.txt`、`evidence/firefox-smoke.txt` 的原始输出为准。

## 运行

```bash
# 全部 Chromium 验收（从仓库根目录）
python -m pytest -q

# 只跑浏览器部分
python -m pytest -q tests/test_browser.py

# Firefox 冒烟
$env:GLASSHOUSE_BROWSER = "firefox"; python -m pytest -q -m smoke    # PowerShell
# GLASSHOUSE_BROWSER=firefox python -m pytest -q -m smoke              # bash

# Node 自测
node --test reference/tests/rules.test.mjs reference/tests/progress.test.mjs
```

`tests/test_pack.py` 会检查 `evidence/` 中的原始输出和哈希是否存在，所以在干净检出后跑全套前，请保留下仓库自带的 `evidence/`，或按根目录 README 的“验证命令”重新生成（尤其 `evidence/tests.txt`）。在已交付的仓库中该目录是完整的。

本机若有无关的 `pytest-asyncio` 插件并打印警告，可在命令末尾加 `-p no:asyncio`；它与本题无关。`pytest.ini` 已尝试屏蔽该插件警告。

## 帮助函数与场景

- `tests/helpers.py`：动作到键位的映射、HUD/引路读取、用独立 oracle 重放动作序列。
- `tests/scenarios.json`：`no_route`（L3 的 41 动作）与 `caught`（L1/L2/L3 的碰撞路径）。`test_pack.py::test_scenario_fixtures_match_current_rules` 会在当前输入上重新验证它们；若修改地图/规则需同步更新这个文件并在 evidence 记录新版本。
- 浏览器测试的 fixture 在本地起一个 `127.0.0.1` 静态服务器；默认用 `?still=1` 与 reduced-motion 让测试稳定。`make_page(storage_seed=...)` 在文档加载前写入最佳存储，`block_storage=True` 把 `Storage.prototype.getItem/setItem` 改为抛错以检查降级路径。
- 测试中的 `tests/test_pack.py::test_node_self_tests_pass` 通过子进程运行 Node 自测；本机没有 Node 时会 skip 并提示。

## 不覆盖的内容

- 视觉层次、形状/图例与对比度抽样中属于人工判断的部分（rubric V3/V4/V7 的一部分）。
- 3★ 由三关最优通关在浏览器中验证；2★/1★ 的胜利界面边界由 L1 的 89/91 回合浏览器用例断言。2★/1★ 没有另生成参考截图；这属于视觉素材覆盖范围，不是规则断言的缺口。
- WebKit/Safari、真机、音频、性能基准、跨操作系统逐像素一致。
- 未公开的其他投稿/客户版本的查重。

测试日志不包含本机绝对路径；`evidence/` 中的 evidence 文件以相对路径或标签记录。
