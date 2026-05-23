# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the Project

```bash
python main.py "深夜拉面馆，一个疲惫的黑客在等一碗面"
python main.py --scene "深夜拉面馆" --ticks 20
python main.py --scene "场景" --ticks <N> --model <model-name>
```

## Architecture

Scene Agent is a tick-based character simulation engine that generates collaborative stories. The system has 4 phases:

1. **Scene Init** (`scene_agent/scene_init/init.py`) — Expands a user sentence into a full `Scene` + `Character[]` using the MiniMax API and a prompt template (`scene_init/prompts/expand_scene.md`)
2. **Character State** (`scene_agent/character/manager.py`) — Creates `CharacterState` from `Character` definitions; this is the runtime state that persists across ticks (diary, reflections)
3. **Simulation Loop** (`scene_agent/simulation/loop.py`) — The core engine: for each tick, each character decides an action via `decision_maker`, writes a diary entry, generates narrative prose, and optionally writes a reflection
4. **Output** — Saves JSON + Markdown to `~/.hermes/projects/scene-agent/output/`

### Key Data Flow per Tick

```
perceiver.build_perception()
  → builds what this character sees (others' current states + this-tick actions)

decision_maker.decide_action()
  → MiniMax API call → JSON {action, dialogue, new_state, new_goal}
  → Updates CharacterState.current_state and CharacterState.goal

memory.manager.write_diary()
  → Appends to CharacterState.diary

memory.manager.reflect()
  → Conditionally called (every 2 ticks, drama score ≥ 0.2)
  → MiniMax API call → short reflection text appended to CharacterState.reflections

narrative.generate_narrative()
  → MiniMax API call → third-person prose paragraph (150-200 chars)

end_judge.should_end_story()
  → Returns True when: max ticks reached, or a character uses a leaving keyword (in action) or farewell keyword (in dialogue + leaving action)

end_judge.detect_departure_intent()
  → Detects early departure-intent signals ("起身", "该走了") and triggers graceful ending before a full departure action
```

### Ending Logic (end_judge.py + loop.py)

Three ending paths:

1. **Natural departure** — a character's action contains a leaving keyword (`离开`, `走了`, `告别`, etc.)
   - Departing character's own event is already in the tick
   - `_add_departure_reactions()` adds a reaction event for all other characters at the same tick

2. **Proactive departure-intent** — `detect_departure_intent()` finds intent keywords (`起身`, `准备离开`, `该走了`, etc.) in a character who hasn't yet executed a full departure action
   - `_add_graceful_ending()` gives every character one closing event: the departing character gets an exit action, others get a witness/continue action

3. **Max ticks** — `should_end_story()` returns True for hard stop at `tick >= max_ticks`
   - `_add_graceful_ending(skip_acteds=True)` adds closing events only for characters who haven't already acted this tick

**Critical invariant**: Every character gets at most ONE event per tick. Closing events at max ticks skip characters who already have an event to avoid duplicates.

### API Key Management

All modules (`decision_maker`, `narrative`, `scene_init/init`, `memory/manager`) independently fetch the MiniMax API key from `~/.hermes/auth.json` under `credential_pool.minimax-cn[0].access_token`, falling back to the `MINIMAX_CN_API_KEY` environment variable. No module stores the key — it is fetched on every call.

### Schema (`scene_agent/schema.py`)

`Scene` / `Character` — immutable seed data created during init
`CharacterState` — runtime state (current_state, goal, diary entries, reflections, position, temperature)
`TickEvent` — one character's action in a tick {tick, character, action, dialogue, narrative, scene_update}
`StoryOutput` — final output container

### Simulation Order

Characters act sequentially within a tick (not simultaneously). Each character's perception includes other characters' already-decided-this-tick actions, so reactions can be chained within the same tick.
