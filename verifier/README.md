# verifier/ —— 独立验收器

`verifier/oracle.py` 是**独立于参考成品**的规则复算器：只用 Python 标准库，只读 `input/levels.json`、`input/config.json`；不 import、不读取 `reference/` 的实现。它和参考成品各自实现同一份题面规则，用来交叉核对最优回合、引路长度、追迹相位、碰撞和场景合法性。

## 用法

```bash
# 人类可读摘要 + JSON/TXT 证据
python verifier/oracle.py --root . --out evidence/oracle.json --txt evidence/oracle.txt
```

输出包含每关：

- 地图尺寸、追迹闭环长度与相位、追迹周期；
- 兰/枯枝/单向数量；
- 独立 BFS 得到的 `optimal_turns`（当前为 L1 85、L2 104、L3 144）与一条最短安全路径；
- 静态/可解性校验结果（`all_valid`）。

退出码：所有关都有效且可解为 0，否则为 1。`--root` 默认当前目录；数据缺失或关卡不可解会报错而不是静默通过。

## 规则模型

- 状态：位置、兰花位掩码、剩余剪藤、已打开枯枝位掩码、`turns % cycle`；`cycle` 是各追迹闭环长度的最小公倍数。
- 动作：`W`（等待）、`U`、`R`、`D`、`L`；每个合法且不导致回合末碰撞的动作代价为 1。
- 追迹在已过去 `t` 回合时位于 `loop[(phase + t) mod loop.length]`；本回合末玩家与追迹同格即 caught。
- 移动规则与题面一致：越界/墙、未集齐兰花时的出口、错误方向的藤帘、无剪藤的未开枯枝均为无效动作；首次进入枯枝消耗 1 次剪藤；离开单向格不受限。
- 广度优先搜索按 `W, U, R, D, L` 顺序扩展；并列最短时取该顺序下最早发现的路径。参考成品采用同一顺序；其它实现并列时用任一条最短安全路线都可以，rubric 以“合法且最短”判定。
- 输入校验包括：地图行宽、S/E 唯一、兰数量与编号、枯枝/单向字符、追迹闭环相邻且只走 `.`、相位合法、周期上限、无解检测等。

## 与参考成品的关系

- `tests/test_browser.py` 用 oracle 重放浏览器动作，比较 HUD、通关回合、引路动作与剩余回合；构建后的浏览器状态不由 oracle 的 `reference` 数据驱使。
- `scripts/clean_run.py` 用 oracle 的最短路径在“只复制 reference/”的临时目录里走完三关。
- `input/render_reference.py` 用 oracle 的最短路径到达胜利态，渲染参考图。
- `tests/test_pack.py` 验证 oracle 的三关最优值与场景文件；不把 oracle 当成参考实现。

## 独立复算的边界

- oracle 只验证规则/数值/关卡有效性与路径，不渲染 Canvas、不检查视觉层级、不验证 ARIA/焦点/触控布局；这些由浏览器测试与 rubric 人工项覆盖。
- oracle 不检查“未公开的其他投稿/客户内部版本”；查重由 `identify.py` + `cross_check.py` 与平台侧完成。
- oracle 是本题包自行实现的验收工具，不宣称经过第三方认证；但它的规则与参考成品、独立 Node 规则测试三方对照。

## 语义变异体

`verifier/mutants/` 有 10 个针对单条规则的语义变异体；每个变异体只在临时副本中修改一处，并要求指定检查失败。见 `verifier/mutants/README.md` 与 `evidence/mutants.json`。
