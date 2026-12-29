# 语义变异体（10 个）

`apply_mutants.py` 每次把整个工作区复制到临时目录，只改**一处**语义，然后运行一个指定检查，要求该检查**失败**。它不改工作区，不依赖 `evidence/`（变异运行器复制时会跳过 evidence）。这是检查“测试是否能抓住有意义的规则错误”的敏感度测试，不是对全量正确性的证明。

```bash
python verifier/mutants/apply_mutants.py --out evidence/mutants.json --txt evidence/mutants.txt
```

当前结果：**10 / 10 被指定检查捕获**（`evidence/mutants.json`、`evidence/mutants.txt`）。

| ID | 文件 | 变异（只改一处） | 指定检查 |
| --- | --- | --- | --- |
| M01 | `reference/src/rules.js` | 删除出口的兰花数量校验 | Node：出口通关前锁住 |
| M02 | `reference/src/rules.js` | 删除“剪藤为 0 不可进枯枝”校验 | Node：枯枝首次进入 |
| M03 | `reference/src/rules.js` | 删除单向藤帘方向校验 | Node：单向藤帘 |
| M04 | `reference/src/rules.js` | 等待时 `tmod` 不前进（相位不动） | Node：等候消耗一回合并让巡逻前进 |
| M05 | `reference/src/main.js` | 引路成功时不扣 `hintCharges` | Playwright：引路扣次用例 |
| M06 | `reference/src/progress.js` | 最佳记录无条件写入（更差也覆盖） | Node：更好成绩更新 |
| M07 | `reference/src/rules.js` | 2 星阈值从 `+star2Extra` 改为 `-1` | Node：评星阈值 |
| M08 | `reference/src/rules.js` | 引路 BFS 不跳过 `caught` 转移 | Node：hint 求解不给出被巡逻抓住的路径 |
| M09 | `reference/src/main.js` | 无安全路线分支也扣引路次数 | Playwright：无路不扣次数用例（并在后续合法动作刷新 HUD 后复核） |
| M10 | `reference/data/levels.json` | 参考数据副本改一个关卡名 | pytest：数据副本与 input 字节一致 + manifest |

M09 的测试特意在无路提示后再做一个合法动作并重新读 HUD，防止“内部扣了但面板没刷新”把变异隐藏过去。M05/M09 是浏览器用例，其余是 Node 用例或静态数据用例。

运行器的保护：

- 补丁前确认目标字符串在文件中恰好出现一次；否则记录 ERROR 而不是假装捕获。
- 捕获到非零退出码时检查是否存在 `SyntaxError`、`IndentationError`、`ModuleNotFoundError`、`ImportError`、`ERR_MODULE_NOT_FOUND`；若是基础设施/语法错误，不算成功捕获。
- 输出中的临时绝对路径被替换为 `<tmp>`，Windows 用户目录被脱敏为 `<user>`。
- 复制的临时工作区不包含 `evidence/`；M10 指定的静态测试不依赖 evidence。

新增/修改变异体时，同时更新 `evidence/mutants.*` 与本节；不要为了让测试通过而把变异改成语法错误或无意义改动。
