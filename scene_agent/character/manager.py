"""Character state management."""

from __future__ import annotations
from ..schema import CharacterState, DiaryEntry, Reflection


def create_character_state(
    name: str,
    personality: str,
    inner_conflict: str,
    current_state: str,
    goal: str,
    secret: str = "",
    relationship: str = "",
    age: int = 0,
    education: str = "",
    gender: str = "",
    growth_environment: str = "",
    speaking_style: str = "",
    behavioral_signature: str = "",
    emotional_triggers: list[str] | None = None,
    decision_bias: str = "",
    subconscious: list[str] | None = None,
    temperature: float = 0.8,
) -> CharacterState:
    return CharacterState(
        name=name,
        personality=personality,
        inner_conflict=inner_conflict,
        current_state=current_state,
        goal=goal,
        secret=secret,
        relationship=relationship,
        age=age,
        education=education,
        gender=gender,
        growth_environment=growth_environment,
        speaking_style=speaking_style,
        behavioral_signature=behavioral_signature,
        emotional_triggers=emotional_triggers or [],
        decision_bias=decision_bias,
        subconscious=subconscious or [],
        temperature=temperature,
    )


def update_character_state(state: CharacterState, **kwargs) -> None:
    """Update mutable fields on a character state in place."""
    for key, value in kwargs.items():
        if hasattr(state, key):
            setattr(state, key, value)


def add_diary_entry(state: CharacterState, tick: int, content: str) -> None:
    state.diary.append(DiaryEntry(tick=tick, content=content))


def add_reflection(state: CharacterState, tick: int, content: str, drama_score: float) -> None:
    state.reflections.append(Reflection(tick=tick, content=content, drama_score=drama_score))
