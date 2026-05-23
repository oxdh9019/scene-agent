"""Simulation loop - the core tick-by-tick story engine."""

from __future__ import annotations
import json
from pathlib import Path

from ..schema import Scene, CharacterState, TickEvent
from ..memory.manager import write_diary, reflect
from .perceiver import build_perception
from .decision_maker import decide_action
from .narrative import generate_narrative
from .end_judge import should_end_story, detect_departure_intent, is_departure_action

OUTPUT_DIR = Path.home() / ".hermes" / "projects" / "scene-agent" / "output"


def run_simulation(
    scene: Scene,
    characters: list[CharacterState],
    max_ticks: int = 20,
) -> tuple[list[TickEvent], str]:
    """
    Run the simulation loop until natural ending or max_ticks.
    Returns (list of tick events, ending reason).
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tick_events: list[TickEvent] = []

    tick = 0
    ending_reason = "unknown"

    while tick < max_ticks:
        tick += 1
        # Per-tick events collected in order of character turn
        current_tick_events: list[TickEvent] = []

        for char in characters:
            # Build perception with OTHER characters' already-decided THIS-tick actions
            perception = build_perception(char, scene, characters, current_tick_events)

            # Decide action
            decision = decide_action(char, perception, tick)
            action = decision.get("action", "站着不动")
            dialogue = decision.get("dialogue", "")
            new_state = decision.get("new_state", char.current_state)
            new_goal = decision.get("new_goal", char.goal)

            # Update state
            char.current_state = new_state
            char.goal = new_goal

            # Write diary
            write_diary(char, tick, action, dialogue)

            # Generate narrative
            narrative = generate_narrative(char, scene, action, dialogue, tick)

            # Create tick event
            event = TickEvent(
                tick=tick,
                character=char.name,
                action=action,
                dialogue=dialogue,
                narrative=narrative,
            )
            tick_events.append(event)
            current_tick_events.append(event)

            # Try reflection (memory consolidation)
            maybe_reflection = reflect(char, tick)
            if maybe_reflection:
                event.scene_update = f"[{char.name}内心：{maybe_reflection}]"

        # Check if story should end — look at all characters' latest actions
        latest_events = {}
        for evt in reversed(tick_events):
            if evt.character not in latest_events:
                latest_events[evt.character] = evt

        # Check if story should end — look at all characters' latest actions
        latest_events = {}
        for evt in reversed(tick_events):
            if evt.character not in latest_events:
                latest_events[evt.character] = evt

        should_end, reason = should_end_story(tick, max_ticks, latest_events)

        if should_end:
            ending_reason = reason
            if "的动作触发结束" in reason or "的动作+对话触发结束" in reason:
                # Natural departure: departing char already acted this tick
                # → add reaction for the other characters only
                _add_departure_reactions(characters, latest_events, tick_events, scene, tick)
            else:
                # Max ticks: graceful closing for characters who haven't acted this tick
                _add_graceful_ending(characters, latest_events, tick_events, scene, tick,
                                     skip_acteds=True)
            break

        # Proactive departure intent: detect signals like "起身" (intent, not yet departure)
        # Only trigger if no character has yet executed a full departure action this tick
        intent_signals = detect_departure_intent(latest_events)
        if intent_signals:
            # Departing character already has their "intent" event in this tick —
            # we only add closing events for the *other* characters.
            _add_graceful_ending(characters, latest_events, tick_events, scene, tick,
                                 intent_signals=intent_signals, skip_acteds=True)
            ending_reason = f"{list(intent_signals.keys())[0]}准备离开，故事自然收尾"
            break

    return tick_events, ending_reason


def _add_departure_reactions(
    characters: list[CharacterState],
    latest_events: dict[str, TickEvent],
    tick_events: list[TickEvent],
    scene: Scene,
    tick: int,
) -> None:
    """
    Add reaction events for non-departing characters when a character
    has already executed a departure action this tick.
    The departing character already has their event — only add for others.
    """
    DEPARTURE_KEYWORDS = [
        "离开", "走了", "道别", "告别", "起身离开",
        "结账离开", "推开店门", "走出门", "付钱离开",
    ]
    leaving_chars = set()
    for char_name, evt in latest_events.items():
        action = evt.action or ""
        if any(kw in action for kw in DEPARTURE_KEYWORDS):
            leaving_chars.add(char_name)

    for char in characters:
        if char.name not in leaving_chars:
            leaver_name = list(leaving_chars)[0] if leaving_chars else "对方"
            reaction = f"目送{leaver_name}离开，{char.name}继续手头的事"
            reaction_narrative = generate_narrative(char, scene, reaction, "", tick)
            tick_events.append(TickEvent(
                tick=tick,
                character=char.name,
                action=reaction,
                dialogue="",
                narrative=reaction_narrative,
            ))


def _add_graceful_ending(
    characters: list[CharacterState],
    latest_events: dict[str, TickEvent],
    tick_events: list[TickEvent],
    scene: Scene,
    tick: int,
    intent_signals: dict[str, str] | None = None,
    skip_acteds: bool = False,
) -> None:
    """
    Graceful ending phase: every character gets exactly ONE final closing event.
    This is called when:
      (a) a departure-intent signal was detected — the intent-bearing char
          hasn't yet executed a departure, so we add it now for them; OR
      (b) max ticks reached — all chars who haven't acted this tick get a closing beat.

    Parameters
    ----------
    intent_signals : dict | None
        {char_name: keyword} for chars who signaled departure intent but haven't left.
    skip_acteds : bool
        If True, skip characters who already have a TickEvent this tick (avoids duplicates
        when max_ticks triggers mid-tick after all characters have already acted).
    """
    DEPARTURE_KEYWORDS = [
        "离开", "走了", "道别", "告别", "起身离开",
        "结账离开", "推开店门", "走出门", "付钱离开",
    ]
    intent_signals = intent_signals or {}
    departing_by_intent = set(intent_signals.keys())

    # If no intent signals, infer from latest events
    if not departing_by_intent:
        for char_name, evt in latest_events.items():
            action = evt.action or ""
            if any(kw in action for kw in DEPARTURE_KEYWORDS):
                departing_by_intent.add(char_name)

    # Characters who already have an event this tick (skip to avoid duplicates)
    already_acted = set()
    if skip_acteds:
        for evt in tick_events:
            if evt.tick == tick:
                already_acted.add(evt.character)

    tick_events_append = tick_events.append
    for char in characters:
        if char.name in already_acted:
            continue
        if char.name in departing_by_intent:
            if intent_signals:
                kw = intent_signals[char.name]
                action = f"起身{kw[2:]}，走向门口"
            else:
                action = f"{char.name}起身离开"
        else:
            if departing_by_intent:
                leaver = list(departing_by_intent)[0]
                action = f"目送{leaver}离开，{char.name}继续手头的事"
            else:
                action = f"{char.name}收拾东西，准备离开"

        narrative = generate_narrative(char, scene, action, "", tick)
        tick_events_append(TickEvent(
            tick=tick,
            character=char.name,
            action=action,
            dialogue="",
            narrative=narrative,
        ))


def save_output(
    scene: Scene,
    characters: list[CharacterState],
    tick_events: list[TickEvent],
    ending: str,
    total_ticks: int,
    output_path: Path | None = None,
) -> dict:
    """Save the story output to JSON and Markdown."""
    output = {
        "scene": {
            "name": scene.name,
            "description": scene.description,
            "rules": scene.rules,
            "props": scene.props,
        },
        "characters": [c.to_dict() for c in characters],
        "ticks": [e.to_dict() for e in tick_events],
        "ending": ending,
        "total_ticks": total_ticks,
    }

    # Save JSON
    if output_path is None:
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = OUTPUT_DIR / f"story_{ts}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2))

    # Also save readable Markdown
    md_path = output_path.with_suffix(".md")
    md_lines = [
        f"# {scene.name}\n\n",
        f"**场景**：{scene.description}\n\n",
        f"**规则**：{'，'.join(scene.rules)}\n\n",
        f"**道具**：{'，'.join(scene.props)}\n\n",
        "## 角色\n\n",
    ]
    for c in characters:
        md_lines.append(f"### {c.name}\n")
        md_lines.append(f"- 人格：{c.personality}\n")
        md_lines.append(f"- 内在矛盾：{c.inner_conflict}\n")
        if c.relationship:
            md_lines.append(f"- 关系：{c.relationship}\n")
        md_lines.append(f"- 当前状态：{c.current_state}\n\n")

    md_lines.append("## 故事\n\n")
    for e in tick_events:
        md_lines.append(f"**Tick {e.tick} · {e.character}**：{e.action}\n\n")
        if e.dialogue:
            md_lines.append(f'> "{e.dialogue}"\n\n')
        md_lines.append(f"{e.narrative}\n\n")
        if e.scene_update:
            md_lines.append(f"{e.scene_update}\n\n")

    md_lines.append(f"\n**结局**：{ending}\n")
    md_path.write_text("".join(md_lines))

    return {"json": str(output_path), "markdown": str(md_path)}
