"""Story end judge - determine when the story should conclude."""

from __future__ import annotations

import re

# Keywords that indicate a definitive departure (already-executed leave)
_DEPARTURE_KEYWORDS = [
    "离开", "走了", "道别", "告别", "起身离开",
    "结账离开", "推开店门", "走出门", "付钱离开",
    "回到", "进了", "躺下", "睡着了",
]

# Keywords in dialogue that indicate farewell / conclusion intent
_FAREWELL_DIALOGUE_KEYWORDS = [
    "再见", "走了", "告辞", "后会有期",
    "我先走了", "不送了", "改天再聊", "回见",
    "就此别过", "保重", "改日", "改天见",
]

# Actions that are departure *intent* but not yet the departure itself.
# These trigger a graceful ending phase rather than an immediate end.
_INTENT_KEYWORDS = [
    "起身", "准备离开", "打算走", "想要离开",
    "该走了", "差不多该走了", "该回去了",
]


def _kw_match(action: str, keywords: list[str]) -> list[tuple[str, str]]:
    """
    Match departure/intent keywords with Chinese-compound false-positive suppression.

    Rejection rules for DEPARTURE keywords:
    - 离开: preceded by look-behind verbs (目送/看她/瞧他/看他/望他)
    - 离开: preceded by 指尖/手指 AND followed by 杯/壁/沿/板/台/面/桌

    Rejection rules for INTENT keywords:
    - 走了: preceded by look-behind verbs

    Accept rules (all keywords):
    - Keyword at string start/end, or bounded by punctuation/whitespace
    """
    results = []
    for kw in keywords:
        if len(kw) == 2:
            for m in re.finditer(re.escape(kw), action):
                pos = m.start()
                end_pos = m.end()

                # Reject look-behind constructions (watching someone else)
                if pos >= 2:
                    before_kw = action[:pos]
                    if re.search(r"(?:目送|看她|瞧他|看他|望他)", before_kw):
                        continue

                # Reject finger/hand compound for 离开
                if kw == "离开" and pos >= 2:
                    prev2 = action[pos - 2 : pos]
                    next_c = action[end_pos] if end_pos < len(action) else ""
                    if prev2 in ("指尖", "手指") and next_c in (
                        "杯", "壁", "沿", "板", "台", "面", "桌"
                    ):
                        continue

                # Accept at string start/end
                if pos == 0 or end_pos == len(action):
                    results.append((kw, kw))
                    continue

                # Accept if followed by punctuation/whitespace
                if re.match(
                    r"[\s\u3001-\u3003\uFF08\uFF09\uFF0C\uFF1A\uFF1B\u201C\u201D]",
                    action[end_pos],
                ):
                    results.append((kw, kw))
                    continue

                # Accept if preceded by punctuation/whitespace
                if re.match(
                    r"[\s\u3001-\u3003\uFF08\uFF09\uFF0C\uFF1A\uFF1B\u201C\u201D]",
                    action[pos - 1],
                ):
                    results.append((kw, kw))
                    continue

                results.append((kw, kw))
        else:
            for m in re.finditer(re.escape(kw), action):
                results.append((kw, m.group()))
    return results


def _is_definitive_departure(action: str) -> bool:
    """
    Return True only for actions containing a standalone departure keyword.
    If the action contains an INTENT keyword, it is NOT a departure
    (even if it also contains a DEPARTURE keyword like 离开).
    """
    # If the action contains any INTENT keyword as a substring, it's intent, not departure
    for ik in _INTENT_KEYWORDS:
        if ik in action:
            return False

    dep_matches = _kw_match(action, _DEPARTURE_KEYWORDS)
    return bool(dep_matches)


def should_end_story(
    tick: int,
    max_ticks: int,
    latest_events: dict[str, "TickEvent"],
) -> tuple[bool, str]:
    """Determine if the story should end naturally."""
    if tick >= max_ticks:
        return True, f"已达最大tick数（{tick}）"

    leaving_actions = {}

    for char_name, evt in latest_events.items():
        action = evt.action or ""
        dialogue = evt.dialogue or ""

        for kw, _ in _kw_match(action, _DEPARTURE_KEYWORDS):
            # Skip if the DEPARTURE keyword is actually part of an intent phrase
            if kw in _INTENT_KEYWORDS:
                continue
            # Also skip if the action contains any INTENT keyword substring
            if any(ik in action for ik in _INTENT_KEYWORDS):
                continue
            leaving_actions[char_name] = kw
            break

        for kw in _FAREWELL_DIALOGUE_KEYWORDS:
            if kw in dialogue:
                if char_name in leaving_actions:
                    return True, f"{char_name}的动作+对话触发结束（{kw}）"
                for other_char, other_kw in leaving_actions.items():
                    if other_char != char_name:
                        return True, f"{other_char}的动作 + {char_name}的对话触发结束"
                break

    if leaving_actions:
        for char, kw in leaving_actions.items():
            return True, f"{char}的动作触发结束：{kw}"

    return False, ""


def is_departure_action(action: str) -> bool:
    """Return True if action is a definitive departure."""
    return _is_definitive_departure(action)


def detect_departure_intent(
    latest_events: dict[str, "TickEvent"],
) -> dict[str, str]:
    """Detect departure-intent signals not yet at departure action stage."""
    departing = {}
    for char_name, evt in latest_events.items():
        action = evt.action or ""
        if _is_definitive_departure(action):
            continue
        for kw, _ in _kw_match(action, _INTENT_KEYWORDS):
            departing[char_name] = kw
            break
    return departing
