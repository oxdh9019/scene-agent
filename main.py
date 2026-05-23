#!/usr/bin/env python3
"""
Scene Agent CLI - Phase 1

Usage:
    python main.py "深夜拉面馆，一个疲惫的黑客在等一碗面"
    python main.py --scene "深夜拉面馆" --ticks 15
"""

import sys
import argparse
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from scene_agent.scene_init import expand_scene
from scene_agent.character.manager import create_character_state
from scene_agent.simulation.loop import run_simulation, save_output


def main():
    parser = argparse.ArgumentParser(description="Scene Agent - 自发创造故事的角色模拟")
    parser.add_argument("scene", nargs="?", default=None, help="场景描述（一句话）")
    parser.add_argument("--scene", "-s", dest="scene_alt", help="场景描述（另一种写法）")
    parser.add_argument("--ticks", "-t", type=int, default=20, help="最大tick数（默认20，建议15-20）")
    parser.add_argument("--model", "-m", default="MiniMax-M2.7", help="模型（默认MiniMax-M2.7）")

    args = parser.parse_args()
    scene_input = args.scene or args.scene_alt

    if not scene_input:
        print("用法: python main.py \"你的场景描述\"")
        print("示例: python main.py \"深夜拉面馆，一个疲惫的黑客在等一碗面\"")
        sys.exit(1)

    print(f"\n{'='*50}")
    print(f"Scene Agent - Phase 1")
    print(f"{'='*50}")
    print(f"场景: {scene_input}")
    print(f"模型: {args.model}")
    print(f"最大Tick: {args.ticks}")
    print()

    # Phase 1: Expand scene
    print("━━━ 初始化场景 ━━━")
    try:
        scene, characters = expand_scene(scene_input)
        print(f"✓ 场景: {scene.name}")
        for c in characters:
            print(f"✓ 角色: {c.name}（{c.personality}）")
    except Exception as e:
        print(f"✗ 场景初始化失败: {e}")
        sys.exit(1)

    # Phase 2: Create character states
    character_states = [
        create_character_state(
            name=c.name,
            personality=c.personality,
            inner_conflict=c.inner_conflict,
            current_state=c.current_state,
            goal=c.goal,
            secret=c.secret,
            relationship=c.relationship,
            age=c.age,
            education=c.education,
            gender=c.gender,
            growth_environment=c.growth_environment,
            speaking_style=c.speaking_style,
            behavioral_signature=c.behavioral_signature,
            emotional_triggers=c.emotional_triggers,
            decision_bias=c.decision_bias,
            subconscious=c.subconscious,
            temperature=c.temperature,
        )
        for c in characters
    ]

    # Phase 3: Run simulation
    print(f"\n━━━ 运行模拟（{args.ticks} ticks）━━━━")
    try:
        tick_events, ending = run_simulation(scene, character_states, max_ticks=args.ticks)
        print(f"✓ 模拟完成 ({len(tick_events)} ticks) - {ending}")
    except Exception as e:
        print(f"✗ 模拟失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Phase 4: Save output
    print("\n━━━ 保存输出 ━━━")
    try:
        paths = save_output(scene, character_states, tick_events, ending, len(tick_events))
        print(f"✓ JSON: {paths['json']}")
        print(f"✓ Markdown: {paths['markdown']}")
    except Exception as e:
        print(f"✗ 保存失败: {e}")

    # Print story summary
    print(f"\n{'='*50}")
    print("故事概要")
    print(f"{'='*50}")
    for e in tick_events[:5]:
        print(f"[Tick {e.tick}] {e.character}: {e.action}")
        if e.dialogue:
            print(f'  → "{e.dialogue}"')
    if len(tick_events) > 5:
        print(f"\n... ({len(tick_events) - 5} more ticks)")
        print(f"\n结局: {ending}")


if __name__ == "__main__":
    main()
