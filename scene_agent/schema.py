"""Data schemas for Scene Agent."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal


@dataclass
class Scene:
    name: str
    description: str
    rules: list[str]
    props: list[str]


@dataclass
class Character:
    name: str
    personality: str
    inner_conflict: str
    current_state: str
    goal: str
    secret: str = ""
    relationship: str = ""
    # 新增：背景与成长
    age: int = 0                    # 年龄（0=未知）
    education: str = ""             # 学历背景
    gender: str = ""                # 性别
    growth_environment: str = ""    # 家庭成长环境
    # 新增：行为与语言
    speaking_style: str = ""        # 语言风格
    behavioral_signature: str = "" # 典型行为模式
    # 新增：情绪与决策
    emotional_triggers: list[str] = field(default_factory=list)  # 情绪触发词
    decision_bias: str = ""        # 决策倾向
    # 新增：潜意识
    subconscious: list[str] = field(default_factory=list)  # 潜意识自动触发规则
    # 新增：随机性
    temperature: float = 0.8       # LLM temperature（影响决策随机性）


@dataclass
class DiaryEntry:
    tick: int
    content: str


@dataclass
class Reflection:
    tick: int
    content: str
    drama_score: float


@dataclass
class CharacterState:
    name: str
    personality: str
    inner_conflict: str
    current_state: str
    goal: str
    secret: str
    relationship: str = ""
    position: str = "unknown"
    # 新增：背景与成长
    age: int = 0
    education: str = ""
    gender: str = ""
    growth_environment: str = ""
    # 新增：行为与语言
    speaking_style: str = ""
    behavioral_signature: str = ""
    # 新增：情绪与决策
    emotional_triggers: list[str] = field(default_factory=list)
    decision_bias: str = ""
    # 新增：潜意识
    subconscious: list[str] = field(default_factory=list)
    # 新增：随机性
    temperature: float = 0.8
    # 记忆
    diary: list[DiaryEntry] = field(default_factory=list)
    reflections: list[Reflection] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "personality": self.personality,
            "inner_conflict": self.inner_conflict,
            "current_state": self.current_state,
            "goal": self.goal,
            "secret": self.secret,
            "relationship": self.relationship,
            "position": self.position,
            # 背景
            "age": self.age,
            "education": self.education,
            "gender": self.gender,
            "growth_environment": self.growth_environment,
            # 行为语言
            "speaking_style": self.speaking_style,
            "behavioral_signature": self.behavioral_signature,
            # 情绪决策
            "emotional_triggers": self.emotional_triggers,
            "decision_bias": self.decision_bias,
            # 潜意识
            "subconscious": self.subconscious,
            # 随机性
            "temperature": self.temperature,
            # 记忆
            "diary": [{"tick": e.tick, "content": e.content} for e in self.diary],
            "reflections": [
                {"tick": e.tick, "content": e.content, "drama_score": e.drama_score}
                for e in self.reflections
            ],
        }


@dataclass
class TickEvent:
    tick: int
    character: str
    action: str
    dialogue: str
    narrative: str
    scene_update: str = ""

    def to_dict(self) -> dict:
        return {
            "tick": self.tick,
            "character": self.character,
            "action": self.action,
            "dialogue": self.dialogue,
            "narrative": self.narrative,
            "scene_update": self.scene_update,
        }


@dataclass
class StoryOutput:
    scene: Scene
    characters: list[CharacterState]
    ticks: list[TickEvent]
    ending: str
    total_ticks: int