"""Browser acceptance checks for the Glasshouse reference implementation.

Run Chromium:  python -m pytest -q
Run Firefox smoke:  $env:GLASSHOUSE_BROWSER="firefox"; python -m pytest -q -m smoke
"""
from __future__ import annotations

import pytest

from verifier import oracle as oracle_rules
from tests.helpers import (
    action_preview,
    hud,
    phase,
    press_action,
    press_actions,
    read_hint,
    replay_until_terminal,
    state_after,
)


@pytest.mark.smoke
def test_page_loads_clean_without_external_requests(make_page, server, oracle_levels):
    page, logs = make_page()
    assert logs["errors"] == []
    assert [entry for entry in logs["console"] if entry["type"] == "error"] == []
    assert logs["failed"] == []
    for url in logs["requests"]:
        assert url.startswith(server) or url.startswith("data:"), url
    assert phase(page) == "playing"
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    assert page.get_by_test_id("level-title").inner_text() == "雨篱初径"
    h = hud(page)
    assert h == {
        "orchids": 0,
        "turns": 0,
        "best": None,
        "optimal": oracle_levels[0].optimal().turns,
        "hints": 2,
        "cuts": 2,
    }
    board = page.get_by_test_id("board")
    assert board.get_attribute("role") == "img"
    assert board.get_attribute("tabindex") == "0"
    assert "提灯人" in (board.get_attribute("aria-label") or "")


def test_desktop_layout_is_two_columns_with_visible_board(make_page):
    page, logs = make_page(viewport={"width": 1440, "height": 900})
    stage = page.locator(".stage-card").bounding_box()
    side = page.locator(".side").bounding_box()
    assert stage and side
    assert abs(stage["y"] - side["y"]) < 3
    assert stage["x"] + stage["width"] <= side["x"] + 1
    board = page.locator("#board").bounding_box()
    assert board and board["width"] > 600 and board["height"] > 300
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    assert page.locator(".colophon").is_visible()
    assert logs["errors"] == []


@pytest.mark.parametrize("width,height", [(390, 844), (768, 1024), (320, 568)])
def test_mobile_layout_has_no_horizontal_scroll_and_large_touch_targets(make_page, width, height):
    page, logs = make_page(viewport={"width": width, "height": height}, touch=True)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    assert page.locator(".dpad").is_visible()
    board = page.locator("#board").bounding_box()
    assert board and board["width"] > 200 and board["width"] <= width
    for test_id in ["hint-btn", "wait-btn", "restart-btn"]:
        box = page.get_by_test_id(test_id).bounding_box()
        assert box and box["height"] >= 44 and box["width"] >= 44
    for test_id in ["dpad-up", "dpad-left", "dpad-right", "dpad-down", "dpad-wait"]:
        box = page.get_by_test_id(test_id).bounding_box()
        assert box and box["height"] >= 44 and box["width"] >= 44
    if (width, height) == (390, 844):
        for test_id in ["dpad-up", "dpad-left", "dpad-right", "dpad-down", "dpad-wait", "hint-btn", "wait-btn", "restart-btn"]:
            box = page.get_by_test_id(test_id).bounding_box()
            assert box and box["y"] + box["height"] <= height + 1, f"{test_id} is below the first screen"
        board_box = page.locator("#board").bounding_box()
        assert board_box and board_box["y"] + board_box["height"] <= height
    assert logs["errors"] == []


@pytest.mark.smoke
def test_keyboard_move_and_blocked_direction(make_page, oracle_levels):
    page, logs = make_page()
    press_action(page, "U")
    assert hud(page)["turns"] == 0
    assert "绿篱" in page.get_by_test_id("toast").inner_text()
    press_action(page, "R")
    state = state_after(oracle_levels[0], "R")
    h = hud(page)
    assert h["turns"] == state.turns == 1
    assert h["cuts"] == state.cuts
    assert h["orchids"] == state.mask.bit_count()
    assert phase(page) == "playing"
    assert logs["errors"] == []


def test_wait_advances_turn_and_matches_oracle(make_page, oracle_levels):
    page, logs = make_page()
    press_actions(page, "WW")
    state = state_after(oracle_levels[0], "WW")
    h = hud(page)
    assert h["turns"] == state.turns == 2
    assert h["cuts"] == state.cuts
    assert h["orchids"] == state.mask.bit_count()
    assert phase(page) == "playing"
    assert "第 2 回合" in (page.get_by_test_id("board").get_attribute("aria-label") or "")


def test_one_way_blocks_wrong_direction_without_consuming_turn(make_page, oracle_levels):
    page, _logs = make_page()
    press_actions(page, "RR")
    assert hud(page)["turns"] == 2
    press_action(page, "L")
    assert hud(page)["turns"] == 2
    assert "藤帘" in page.get_by_test_id("toast").inner_text()
    assert phase(page) == "playing"
    state = state_after(oracle_levels[0], "RR")
    assert state.turns == 2


def test_caught_resets_run_and_preserves_best(make_page, scenarios):
    page, logs = make_page(storage_seed={"L1": 999})
    assert hud(page)["best"] == 999
    actions = scenarios["caught"]["L1"]
    press_actions(page, actions)
    page.wait_for_selector('html[data-phase="caught"]')
    assert page.get_by_test_id("caught-overlay").is_visible()
    assert page.evaluate("document.getElementById('app').inert") is True
    h = hud(page)
    assert h["turns"] == len(actions)
    assert h["best"] == 999
    page.get_by_test_id("caught-retry").click()
    page.wait_for_selector('html[data-phase="playing"]')
    h2 = hud(page)
    assert h2["turns"] == 0
    assert h2["cuts"] == 2
    assert h2["hints"] == 2
    assert h2["orchids"] == 0
    assert h2["best"] == 999
    assert page.get_by_test_id("caught-overlay").is_hidden()
    assert page.evaluate("document.getElementById('app').inert") is False
    assert logs["errors"] == []


@pytest.mark.smoke
def test_hint_matches_oracle_and_consumes_one_charge(make_page, oracle_levels):
    page, logs = make_page()
    level = oracle_levels[0]
    solution = level.solve()
    page.get_by_test_id("hint-btn").click()
    hint = read_hint(page)
    assert hint["hints"] == 1
    assert hint["actions"] == action_preview(solution)
    assert hint["remaining"] == solution.turns
    assert "安全最短路线" in hint["message"]
    assert hud(page)["turns"] == 0
    assert page.evaluate("document.activeElement.id") == "board"
    page.get_by_test_id("hint-btn").click()
    assert read_hint(page)["hints"] == 1
    press_action(page, solution.actions[0])
    assert hud(page)["turns"] == 1
    after = read_hint(page)
    assert after["hints"] == 1
    assert after["actions"] == ""
    assert after["remaining"] is None
    assert phase(page) == "playing"
    assert logs["errors"] == []


def test_hint_is_state_aware_after_moves(make_page, oracle_levels):
    page, _logs = make_page(query="?still=1&level=2")
    level = oracle_levels[1]
    prefix = "".join(level.solve().actions[:6])
    press_actions(page, prefix)
    state = state_after(level, prefix)
    solution = level.solve(state)
    assert solution is not None
    page.get_by_test_id("hint-btn").click()
    hint = read_hint(page)
    assert hint["hints"] == 1
    assert hint["actions"] == action_preview(solution)
    assert hint["remaining"] == solution.turns
    assert hud(page)["turns"] == state.turns == 6


def test_hint_no_route_does_not_consume_charge(make_page, oracle_levels, scenarios):
    page, _logs = make_page(query="?still=1&level=3")
    level = oracle_levels[2]
    actions = scenarios["no_route"]["actions"]
    press_actions(page, actions)
    state = state_after(level, actions)
    assert state.cuts == 0
    assert level.solve(state) is None
    page.get_by_test_id("hint-btn").click()
    hint = read_hint(page)
    assert hint["hints"] == 2
    assert hint["actions"] == ""
    assert hint["remaining"] is None
    assert "暂无安全路线" in hint["message"]
    assert hud(page)["hints"] == 2
    assert phase(page) == "playing"
    # A follow-up legal action refreshes the HUD and proves the internal charge
    # was not decremented (catches a hidden decrement even if the panel is stale).
    chosen = None
    for action in oracle_rules.ACTIONS:
        step = level.apply(state, action)
        if step.ok and not step.caught and not step.won:
            chosen = action
            press_action(page, action)
            break
    assert chosen is not None
    assert hud(page)["hints"] == 2


def test_hint_exhausted_message(make_page, oracle_levels):
    page, _logs = make_page()
    level = oracle_levels[0]
    state = level.initial_state()
    for expected_left in (1, 0):
        solution = level.solve(state)
        page.get_by_test_id("hint-btn").click()
        hint = read_hint(page)
        assert hint["hints"] == expected_left
        assert hint["actions"] == action_preview(solution)
        press_action(page, solution.actions[0])
        step = level.apply(state, solution.actions[0])
        assert step.ok and not step.caught and step.state is not None
        state = step.state
    page.get_by_test_id("hint-btn").click()
    hint = read_hint(page)
    assert hint["hints"] == 0
    assert hint["actions"] == ""
    assert "用完" in hint["message"]


@pytest.mark.smoke
def test_win_level_one_and_next_level(make_page, oracle_levels):
    page, logs = make_page()
    level = oracle_levels[0]
    optimal = level.optimal()
    assert optimal is not None
    press_actions(page, "".join(optimal.actions))
    page.wait_for_selector('html[data-phase="won"]')
    assert page.get_by_test_id("win-overlay").is_visible()
    assert page.get_by_test_id("win-stars").get_attribute("data-stars") == "3"
    assert page.get_by_test_id("win-stars").get_attribute("aria-label") == "3 星"
    summary = page.get_by_test_id("win-summary").inner_text()
    assert f"本关 {optimal.turns} 回合" in summary
    assert f"最优 {optimal.turns} 回合" in summary
    assert f"最佳 {optimal.turns} 回合" in summary
    assert page.get_by_test_id("win-record").is_visible()
    assert page.evaluate("document.getElementById('app').inert") is True
    assert page.evaluate("document.activeElement.dataset.testid") == "win-next"
    h = hud(page)
    assert h["turns"] == optimal.turns
    assert h["best"] == optimal.turns
    assert h["orchids"] == 3
    assert page.get_by_test_id("win-next").inner_text() == "下一关"
    page.get_by_test_id("win-next").click()
    page.wait_for_selector('html[data-level="L2"][data-phase="playing"]')
    assert page.get_by_test_id("level-title").inner_text() == "藤帘回廊"
    assert hud(page)["optimal"] == oracle_levels[1].optimal().turns
    assert hud(page)["best"] is None
    page.get_by_test_id("level-chip-0").click()
    page.wait_for_selector('html[data-level="L1"][data-phase="playing"]')
    assert hud(page)["best"] == optimal.turns
    assert logs["errors"] == []


def test_win_level_two(make_page, oracle_levels):
    page, logs = make_page(query="?still=1&level=2")
    level = oracle_levels[1]
    optimal = level.optimal()
    assert optimal is not None
    press_actions(page, "".join(optimal.actions))
    page.wait_for_selector('html[data-phase="won"]')
    assert page.get_by_test_id("win-stars").get_attribute("data-stars") == "3"
    assert hud(page)["turns"] == optimal.turns
    assert hud(page)["best"] == optimal.turns
    assert f"本关 {optimal.turns} 回合" in page.get_by_test_id("win-summary").inner_text()
    assert logs["errors"] == []


def test_win_level_three_and_wrap_to_first(make_page, oracle_levels):
    page, logs = make_page(query="?still=1&level=3")
    level = oracle_levels[2]
    optimal = level.optimal()
    assert optimal is not None
    press_actions(page, "".join(optimal.actions))
    page.wait_for_selector('html[data-phase="won"]')
    assert page.get_by_test_id("win-stars").get_attribute("data-stars") == "3"
    assert hud(page)["turns"] == optimal.turns
    assert hud(page)["best"] == optimal.turns
    assert page.get_by_test_id("win-title").inner_text() == "三夜已尽，兰已归位。"
    assert page.get_by_test_id("win-next").inner_text() == "回到第一夜"
    page.get_by_test_id("win-next").click()
    page.wait_for_selector('html[data-level="L1"][data-phase="playing"]')
    assert page.get_by_test_id("level-title").inner_text() == "雨篱初径"
    assert logs["errors"] == []


@pytest.mark.parametrize("extra_waits,stars,turns", [(4, 2, 89), (6, 1, 91)])
def test_win_overlay_star_boundaries_2_and_1(make_page, oracle_levels, extra_waits, stars, turns):
    page, logs = make_page()
    level = oracle_levels[0]
    optimal = level.optimal()
    assert optimal is not None
    prefix = "".join(optimal.actions[:-1])
    last = optimal.actions[-1]
    candidate = prefix + ("W" * extra_waits) + last
    state = level.initial_state()
    for action in candidate:
        step = level.apply(state, action)
        assert step.ok and not step.caught
        state = step.state
    assert state.pos == level.exit
    assert state.mask == level.all_mask
    assert state.turns == turns == len(candidate)
    expected_stars = 3 if turns == optimal.turns else 2 if turns <= optimal.turns + level.star2_extra else 1
    assert expected_stars == stars
    press_actions(page, candidate)
    page.wait_for_selector('html[data-phase="won"]')
    assert page.get_by_test_id("win-stars").get_attribute("data-stars") == str(stars)
    assert page.get_by_test_id("win-stars").inner_text() == ("★" * stars) + ("☆" * (3 - stars))
    summary = page.get_by_test_id("win-summary").inner_text()
    assert f"本关 {turns} 回合" in summary
    assert f"最优 {optimal.turns} 回合" in summary
    assert f"最佳 {turns} 回合" in summary
    h = hud(page)
    assert h["turns"] == turns
    assert h["best"] == turns
    assert page.get_by_test_id("win-record").is_visible()
    assert logs["errors"] == []


def test_best_is_not_overwritten_by_a_worse_result(make_page, oracle_levels):
    page, _logs = make_page(storage_seed={"L1": 1})
    assert hud(page)["best"] == 1
    optimal = oracle_levels[0].optimal()
    press_actions(page, "".join(optimal.actions))
    page.wait_for_selector('html[data-phase="won"]')
    assert hud(page)["best"] == 1
    assert "最佳 1 回合" in page.get_by_test_id("win-summary").inner_text()
    assert page.get_by_test_id("win-record").is_hidden()
    stored = page.evaluate("JSON.parse(localStorage.getItem('glasshouse-nightwatch.best.v1'))")
    assert stored["L1"] == 1
    page.get_by_test_id("win-replay").click()
    page.wait_for_selector('html[data-phase="playing"]')
    assert hud(page)["best"] == 1
    assert hud(page)["turns"] == 0


def test_best_improves_and_records_new_best(make_page, oracle_levels):
    page, _logs = make_page(storage_seed={"L1": 999})
    assert hud(page)["best"] == 999
    optimal = oracle_levels[0].optimal()
    press_actions(page, "".join(optimal.actions))
    page.wait_for_selector('html[data-phase="won"]')
    assert hud(page)["best"] == optimal.turns
    assert page.get_by_test_id("win-record").is_visible()
    assert "新纪录" in page.get_by_test_id("win-record").inner_text()
    stored = page.evaluate("JSON.parse(localStorage.getItem('glasshouse-nightwatch.best.v1'))")
    assert stored["L1"] == optimal.turns


def test_storage_unavailable_falls_back_to_memory(make_page, oracle_levels):
    page, logs = make_page(block_storage=True)
    assert page.get_by_test_id("storage-note").is_visible()
    assert hud(page)["best"] is None
    optimal = oracle_levels[0].optimal()
    press_actions(page, "".join(optimal.actions))
    page.wait_for_selector('html[data-phase="won"]')
    assert hud(page)["best"] == optimal.turns
    record = page.get_by_test_id("win-record")
    assert record.is_visible()
    assert "仅本次有效" in record.inner_text()
    assert logs["errors"] == []


def test_restart_resets_run_and_keeps_best(make_page, oracle_levels):
    page, _logs = make_page(storage_seed={"L1": 42})
    assert hud(page)["best"] == 42
    solution = oracle_levels[0].solve()
    page.get_by_test_id("hint-btn").click()
    assert read_hint(page)["hints"] == 1
    press_action(page, solution.actions[0])
    assert hud(page)["turns"] == 1
    page.get_by_test_id("restart-btn").click()
    h = hud(page)
    assert h["turns"] == 0
    assert h["orchids"] == 0
    assert h["cuts"] == 2
    assert h["hints"] == 2
    assert h["best"] == 42
    hint = read_hint(page)
    assert hint["actions"] == ""
    assert hint["remaining"] is None
    assert phase(page) == "playing"
    assert page.evaluate("document.getElementById('app').inert") is False


def test_level_switch_updates_title_optimal_and_ratio(make_page, oracle_levels):
    page, logs = make_page()
    expected = [("L2", "藤帘回廊", "第二夜", oracle_levels[1].optimal().turns, "21 / 13"),
                ("L3", "守夜深处", "第三夜", oracle_levels[2].optimal().turns, "23 / 15"),
                ("L1", "雨篱初径", "第一夜", oracle_levels[0].optimal().turns, "19 / 13")]
    for index, (level_id, title, kicker, optimal, ratio) in enumerate(expected, start=1):
        page.get_by_test_id(f"level-chip-{index % 3}").click()
        page.wait_for_selector(f'html[data-level="{level_id}"][data-phase="playing"]')
        assert page.get_by_test_id("level-title").inner_text() == title
        assert page.get_by_test_id("level-kicker").inner_text() == kicker
        assert hud(page)["optimal"] == optimal
        assert hud(page)["turns"] == 0
        active = page.locator(".level-chip.is-active").get_attribute("data-level-index")
        assert active == str(index % 3)
        ratio_value = page.evaluate(
            "getComputedStyle(document.querySelector('.board-wrap')).getPropertyValue('--board-ratio')"
        )
        assert ratio in ratio_value.replace("\n", " ")
    assert logs["errors"] == []


def test_touch_controls_on_mobile(make_page):
    page, logs = make_page(viewport={"width": 390, "height": 844}, touch=True)
    page.get_by_test_id("dpad-right").click()
    assert hud(page)["turns"] == 1
    page.get_by_test_id("dpad-wait").click()
    assert hud(page)["turns"] == 2
    page.get_by_test_id("hint-btn").click()
    assert read_hint(page)["hints"] == 1
    assert logs["errors"] == []


def test_reduced_motion_mode_is_reported(make_page):
    page_reduced, logs_a = make_page(reduced_motion="reduce", query="")
    assert page_reduced.locator("html").get_attribute("data-motion") == "reduced"
    page_full, logs_b = make_page(reduced_motion="no-preference", query="")
    assert page_full.locator("html").get_attribute("data-motion") == "full"
    assert logs_a["errors"] == [] and logs_b["errors"] == []


def test_focus_management_and_accessible_names(make_page):
    page, logs = make_page()
    buttons = page.locator("button")
    for index in range(buttons.count()):
        button = buttons.nth(index)
        name = button.get_attribute("aria-label") or button.inner_text().strip()
        assert name, f"button {index} has no accessible name"
    board = page.get_by_test_id("board")
    assert board.get_attribute("role") == "img"
    assert board.get_attribute("tabindex") == "0"
    assert page.locator("#board-live").get_attribute("aria-live") == "polite"
    page.get_by_test_id("hint-btn").click()
    page.wait_for_function("document.activeElement && document.activeElement.id === 'board'")
    assert read_hint(page)["actions"] != ""
    assert logs["errors"] == []
