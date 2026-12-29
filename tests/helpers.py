"""Shared helpers for browser acceptance tests."""
from __future__ import annotations

KEY = {"U": "ArrowUp", "R": "ArrowRight", "D": "ArrowDown", "L": "ArrowLeft", "W": "Space"}


def press_action(page, action: str) -> None:
    page.keyboard.press(KEY[action])


def press_actions(page, actions: str) -> None:
    for action in actions:
        press_action(page, action)


def phase(page) -> str:
    return page.locator("html").get_attribute("data-phase") or ""


def hud(page) -> dict:
    def value(test_id):
        raw = page.get_by_test_id(test_id).get_attribute("data-value")
        return int(raw) if raw not in (None, "") else None

    return {
        "orchids": value("hud-orchids"),
        "turns": value("hud-turns"),
        "best": value("hud-best"),
        "optimal": value("hud-optimal"),
        "hints": value("hud-hints"),
        "cuts": value("hud-cuts"),
    }


def read_hint(page) -> dict:
    actions = page.get_by_test_id("hint-actions").get_attribute("data-actions") or ""
    remaining = page.get_by_test_id("hint-remaining").get_attribute("data-remaining") or ""
    return {
        "actions": actions,
        "remaining": int(remaining) if remaining else None,
        "message": page.get_by_test_id("hint-message").inner_text(),
        "hints": int(page.get_by_test_id("hud-hints").get_attribute("data-value") or "0"),
    }


def state_after(level, actions: str):
    state = level.initial_state()
    for action in actions:
        step = level.apply(state, action)
        assert step.ok, f"oracle rejected action {action} in {level.id}"
        assert not step.caught, f"oracle path is caught at {action} in {level.id}"
        state = step.state
    return state


def replay_until_terminal(level, actions: str):
    state = level.initial_state()
    steps = []
    for action in actions:
        step = level.apply(state, action)
        assert step.ok, f"oracle rejected action {action} in {level.id}"
        state = step.state
        steps.append(step)
        if step.caught or step.won:
            break
    return state, steps


def action_preview(solution, count: int = 3) -> str:
    return " ".join(solution.actions[:count])


def state_summary(state) -> dict:
    return {
        "mask": state.mask,
        "cuts": state.cuts,
        "turns": state.turns,
        "position": state.pos,
    }
