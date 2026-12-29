# 追溯表（rubric → 检查 → 证据）

测试名对应本包 `reference/` 的自动检查（Chromium 全流程见 `evidence/tests.txt`；Node 规则/进度单测见 `evidence/node-tests.txt`；Firefox 冒烟见 `evidence/firefox-smoke.txt`；独立复算见 `evidence/oracle.txt`；变异体见 `evidence/mutants.txt`；干净复跑见 `evidence/clean-run.txt`）。对其它提交按 `rubric.md` 的可观察行为核对，不要求复用这些测试名或 `data-testid`。

| 条目 | 主要核对物 | 自动 / 人工 | 结果出处 |
| --- | --- | --- | --- |
| V1 | 1440×900 两栏、无重叠、无横向滚动 | 自动 | `tests/test_browser.py::test_desktop_layout_is_two_columns_with_visible_board`；`input/reference/level-1-desktop.png` |
| V2 | 390×844 单栏首屏可玩、D-pad 与三按钮在首屏、无横向滚动 | 自动 | `test_mobile_layout_has_no_horizontal_scroll_and_large_touch_targets`；`input/reference/level-1-mobile.png` |
| V3 | 夜温室色彩层次、墙路可读、暖灯冷兰 | 人工 | `input/reference/*.png`；`input/VISUAL_SPEC.md` 第 2 节 |
| V4 | 六类物件形状/纹理可辨、图例对照、色彩不是唯一编码 | 人工 | `input/reference/*.png`；`input/VISUAL_SPEC.md` 第 6 节 |
| V5 | 采集/剪藤/引路/无效/失败/通关的可见文字与 live region | 自动为主，人工补充 | `test_keyboard_move_and_blocked_direction`、`test_hint_matches_oracle_and_consumes_one_charge`、`test_caught_resets_run_and_preserves_best`、`test_win_level_one_and_next_level`；`evidence/screenshots/*.png` |
| V6 | tokens 驱动、无外链、无外部请求 | 自动 | `test_reference_runtime_has_no_external_asset_references`、`test_page_loads_clean_without_external_requests`；`reference/data/tokens.json` |
| V7 | 320/390/768/1440 视口、44px 触控、焦点、对比度 | 自动 + 人工 | `test_mobile_layout_has_no_horizontal_scroll_and_large_touch_targets`、`test_focus_management_and_accessible_names`；对比度按 tokens 色值人工抽样 |
| V8 | 4 张参考图尺寸与可复现 | 自动 | `test_reference_images_have_expected_dimensions`；`python input/render_reference.py --check` → `evidence/reference-images.txt` |
| F1 | 数据副本、manifest、初始 HUD | 自动（闸门） | `test_reference_data_is_byte_identical_to_input_and_manifest_matches`、`test_page_loads_clean_without_external_requests`；`evidence/oracle.json` |
| F2 | 移动精度、无效动作不耗回合不推进 | 自动 | `test_keyboard_move_and_blocked_direction`、`test_one_way_blocks_wrong_direction_without_consuming_turn`；Node“无效方向不消耗回合，也不改变状态” |
| F3 | 等待消耗回合、推进追迹、回合末碰撞 | 自动 | `test_wait_advances_turn_and_matches_oracle`；Node“等候消耗一回合并让巡逻前进” |
| F4 | 追迹逐回合前进、相位、碰撞、失败不写最佳 | 自动（闸门） | `test_caught_resets_run_and_preserves_best`；Node“巡逻按相位沿闭环逐回合前进”“回合末与巡逻同格会被发现” |
| F5 | 兰花采集、重复不计数、出口锁、胜利 | 自动（闸门） | Node“兰花进入即采集，重复进入不会重复计数”“出口通关前锁住，集齐三盆兰后可进入并获胜”；`test_win_level_one_and_next_level` |
| F6 | 枯枝首入扣剪藤、永久打开、0 次不可入、重开恢复 | 自动（闸门） | Node“枯枝首次进入消耗剪藤，再次进入不再消耗；次数为 0 时不可进入”；`test_win_level_one_and_next_level`、`test_restart_resets_run_and_keeps_best` |
| F7 | 单向藤帘方向、离开不限、错误方向不耗回合 | 自动 | `test_one_way_blocks_wrong_direction_without_consuming_turn`；Node“单向藤帘只接受箭头方向进入，离开不受限制” |
| F8 | 引路状态、预览 3 步、剩余最短、扣次/不扣次、用完、重复点击 | 自动（闸门） | `test_hint_matches_oracle_and_consumes_one_charge`、`test_hint_is_state_aware_after_moves`、`test_hint_no_route_does_not_consume_charge`、`test_hint_exhausted_message`；Node“hint 求解不会给出被巡逻抓住的路径” |
| F9 | 评星阈值、最佳只降不升、存储失败降级、提示 | 自动（闸门） | Node“评星阈值”“更好成绩更新，更差成绩不覆盖，返回新对象”；`test_best_is_not_overwritten_by_a_worse_result`、`test_best_improves_and_records_new_best`、`test_storage_unavailable_falls_back_to_memory` |
| F10 | 三关切换、重开清本局保留最佳、标题/HUD/比例更新 | 自动 | `test_level_switch_updates_title_optimal_and_ratio`、`test_restart_resets_run_and_keeps_best` |
| F11 | 键盘、WASD、触屏、焦点管理、可访问名称 | 自动 + 人工 | `test_keyboard_move_and_blocked_direction`、`test_touch_controls_on_mobile`、`test_focus_management_and_accessible_names`；`test_win_level_one_and_next_level` 的对话框焦点 |
| F12 | 零构建、零外网、零运行时依赖、双浏览器 | 自动 | `scripts/clean_run.py` → `evidence/clean-run.txt`；`test_page_loads_clean_without_external_requests`；`evidence/firefox-smoke.txt` |
| Q1 | 三关最优回合 85/104/144、HUD/引路/通关一致 | 自动（闸门） | `verifier/oracle.py` → `evidence/oracle.json`；`test_oracle_validates_all_levels_and_optima`；Node“最优回合、解路径与参考值一致”；三关胜利用例 |
| Q2 | 干净环境只复制 reference 跑完三关、无外网/报错 | 自动（闸门） | `scripts/clean_run.py` → `evidence/clean-run.txt` |
| Q3 | opt→3★、opt+4→2★、opt+5→1★ | 自动 | Node“评星阈值”；三关胜利用例的 3★ 与 win-stars；`test_win_overlay_star_boundaries_2_and_1`（L1 89→2★、91→1★） |
| Q4 | 每关 3 兰、2 引路、2 剪藤、预览 3、哈希 | 自动 | Node“三关可编译，初始状态合法，规则次数一致”；`test_page_loads_clean_without_external_requests`；`test_reference_data_is_byte_identical_to_input_and_manifest_matches` |
| Q5 | 引路合法性/最短性/无路不扣与 oracle 一致 | 自动 | `test_hint_matches_oracle_and_consumes_one_charge`、`test_hint_is_state_aware_after_moves`、`test_hint_no_route_does_not_consume_charge`；`evidence/oracle.txt` |
| Q6 | 最佳：更差/失败/重开不破坏、存储异常不崩溃 | 自动 | Node“更好成绩更新，更差成绩不覆盖，返回新对象”；`test_best_is_not_overwritten_by_a_worse_result`、`test_caught_resets_run_and_preserves_best`、`test_restart_resets_run_and_keeps_best`、`test_storage_unavailable_falls_back_to_memory` |
| D1 | 四部分同仓、README 映射、4 张参考图 | 自动 | `test_required_files_exist_and_are_non_empty`；`README.md` 的“四部分” |
| D2 | 原创/授权/来源披露/双许可/无敏感数据/工具许可 | 自动 + 人工 | `test_sources_disclose_origin_license_and_ai_role`；`SOURCES_AND_LICENSES.md`、`LICENSE`、`LICENSE-DOCS.md` |
| D3 | 测试/复算/变异/清理/截图/指纹/哈希证据与版本 | 自动 + 人工 | `evidence/INDEX.md`、`evidence/tests.txt`、`evidence/mutants.json`（10/10）、`evidence/clean-run.txt`、`evidence/identify.txt`、`evidence/sha256sums.txt`；交付说明中的 commit 与版本 |
| D4 | 题面/数据/联合指纹与可公开题包逐文件查重 | 自动 + 人工 | `python identify.py --json` → `evidence/identify.json`；`python cross_check.py --other 9836=... --other 10718=...` → `evidence/cross-check.txt`（未公开稿由平台侧核对） |

## 复核记录

- 自动检查的原始输出不在此重复，按上面路径打开对应 evidence 文件。
- V3、V4、V7 的部分判断（层次、形状/图例、对比度抽样）属于人工二值检查，不由测试数量替代。
- 参考成品的自动测试判否时，应先确认是不是测试本身过期；本包测试与 `reference/data` 的版本以 `evidence/sha256sums.txt` 和最终交付 commit 为准。
