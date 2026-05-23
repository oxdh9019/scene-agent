"""Perceiver - build character's perception of the current world state."""

from __future__ import annotations
from ..schema import CharacterState, Scene, TickEvent


def build_perception(
    character: CharacterState,
    scene: Scene,
    other_characters: list[CharacterState],
    current_tick_events: list[TickEvent],
) -> str:
    """
    Build a textual description of what this character perceives right now.
    Used as context for the decision maker.

    current_tick_events: other characters' actions already decided THIS tick
    """
    # Other characters' current states and this-tick actions
    others_info = []
    for other in other_characters:
        if other.name == character.name:
            continue

        # Find this tick's action for the other character
        this_tick_action = ""
        this_tick_dialogue = ""
        for evt in reversed(current_tick_events):
            if evt.character == other.name:
                this_tick_action = evt.action
                this_tick_dialogue = evt.dialogue
                break

        parts = [f"{other.name}（{other.personality}）"]
        if other.relationship:
            parts.append(f"关系：{other.relationship}")
        parts.append(f"当前状态：{other.current_state}")
        if this_tick_action:
            parts.append(f"刚才的动作：{this_tick_action}")
        if this_tick_dialogue:
            parts.append(f"刚才说的话：「{this_tick_dialogue}」")

        others_info.append(" | ".join(parts))

    others_str = "\n".join(others_info) if others_info else "没有其他人"

    # Self memory
    recent_memory = ""
    if character.reflections:
        recent = character.reflections[-1]
        recent_memory = f"你最近在想：{recent.content}\n"

    perception = f"""场景：{scene.name}
位置：{scene.description[:80]}
其他人：
{others_str}
你的当前状态：{character.current_state}
你的目标：{character.goal}
你的人格：{character.personality}
你的内在矛盾：{character.inner_conflict}
{recent_memory}你接下来要做什么？"""

    return perception
