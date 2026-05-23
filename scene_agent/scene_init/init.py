"""Scene initialization - expand user prompt into full scene/character definition."""

from __future__ import annotations
import re
import json
import os
import urllib.request
from pathlib import Path

from ..schema import Scene, Character

_MINIMAX_BASE = "https://api.minimaxi.com/v1/chat/completions"


def _get_minimax_key() -> str:
    """Fetch MiniMax CN API key from hermes auth.json."""
    auth_path = Path.home() / ".hermes" / "auth.json"
    if auth_path.exists():
        with open(auth_path) as f:
            d = json.load(f)
        creds = d.get("credential_pool", {}).get("minimax-cn", [])
        if creds:
            return creds[0].get("access_token", "")
    key = os.getenv("MINIMAX_CN_API_KEY", "")
    if key and key != "***":
        return key
    raise RuntimeError("MINIMAX_CN_API_KEY not found in auth.json or environment")


def _strip_thinking_tags(text: str) -> str:
    """Remove <think>... blocks and content between them."""
    while "<think>" in text:
        start = text.find("<think>")
        end = text.find("</think>", start)
        if end == -1:
            break
        text = text[:start] + text[end + len("[/do_strip]"):]
    text = text.lstrip()
    if text.startswith('k>'):
        text = text[2:]
    return text.strip()


def _call_minimax(prompt: str, max_tokens: int = 8192, timeout: int = 120) -> str:
    """Call MiniMax chat API. Strips thinking tags. Includes 1 retry on empty result."""
    for attempt in range(2):
        try:
            payload = {
                "model": "MiniMax-M2.7",
                "max_tokens": max_tokens,
                "temperature": 0.7,
                "messages": [{"role": "user", "content": prompt}],
            }
            req = urllib.request.Request(
                _MINIMAX_BASE,
                data=json.dumps(payload).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {_get_minimax_key()}",
                },
            )
            resp = urllib.request.urlopen(req, timeout=timeout)
            raw = json.loads(resp.read())["choices"][0]["message"]["content"]
            result = _strip_thinking_tags(raw)
            if result:
                return result
        except Exception:
            pass
    return ""


def _extract_json_blocks(raw: str) -> tuple[dict, dict]:
    """Extract scene and characters JSON blocks from LLM response."""
    raw = raw.strip()

    # Find all JSON code blocks - handle both 2 and 3 backtick variants
    blocks = []
    # Match ``` or `` followed by optional 'json' and content in braces
    code_block_pattern = r"``(?:json)?\s*(\{[\s\S]*?\})\s*``"
    for match in re.finditer(code_block_pattern, raw):
        try:
            parsed = json.loads(match.group(1))
            if isinstance(parsed, dict):
                blocks.append(parsed)
        except json.JSONDecodeError:
            pass

    # If we got 2+ blocks, assume first is scene, second is characters
    if len(blocks) >= 2:
        return blocks[0], blocks[1]
    elif len(blocks) == 1:
        # Only one block - might be the scene, or combined
        if "characters" in blocks[0]:
            return {"name": "unknown", "description": "", "rules": [], "props": []}, blocks[0]
        elif "name" in blocks[0]:
            return blocks[0], {"characters": []}
        else:
            raise ValueError(f"Could not parse JSON blocks (first 500 chars):\n{raw[:500]}")
    else:
        raise ValueError(f"Could not parse JSON blocks (first 500 chars):\n{raw[:500]}")


def _parse_json_response(raw: str) -> dict:
    """Extract combined scene+characters dict from LLM response."""
    scene_data, chars_data = _extract_json_blocks(raw)
    return {
        "scene": scene_data,
        "characters": chars_data.get("characters", []),
    }


def expand_scene(user_input: str) -> tuple[Scene, list[Character]]:
    """Take a one-sentence scene seed and expand it into full scene + character definitions."""
    prompt_path = Path(__file__).parent.parent.parent / "scene_init" / "prompts" / "expand_scene.md"
    template = prompt_path.read_text()
    prompt = template.replace("{user_input}", user_input).replace("{{", "{").replace("}}", "}")

    raw = _call_minimax(prompt, max_tokens=8192, timeout=180)
    data = _parse_json_response(raw)

    scene_data = data["scene"]
    scene = Scene(
        name=scene_data["name"],
        description=scene_data["description"],
        rules=scene_data["rules"],
        props=scene_data["props"],
    )

    characters = []
    for c in data.get("characters", []):
        # Parse emotional_triggers (may be list or string)
        triggers = c.get("emotional_triggers", [])
        if isinstance(triggers, str):
            triggers = [t.strip() for t in triggers.split(",") if t.strip()]
        # Parse subconscious (may be list or string)
        subs = c.get("subconscious", [])
        if isinstance(subs, str):
            subs = [s.strip() for s in subs.split(",") if s.strip()]
        # Parse temperature
        temp = float(c.get("temperature", 0.8))
        if not (0.1 <= temp <= 2.0):
            temp = 0.8

        characters.append(Character(
            name=c["name"],
            personality=c.get("personality", "普通"),
            inner_conflict=c.get("inner_conflict", ""),
            current_state=c.get("current_state", c.get("state", "正常")),
            goal=c.get("goal", ""),
            secret=c.get("secret", ""),
            relationship=c.get("relationship", ""),
            # 新增字段
            age=int(c.get("age", 0) or 0),
            education=c.get("education", ""),
            gender=c.get("gender", ""),
            growth_environment=c.get("growth_environment", ""),
            speaking_style=c.get("speaking_style", ""),
            behavioral_signature=c.get("behavioral_signature", ""),
            emotional_triggers=triggers,
            decision_bias=c.get("decision_bias", ""),
            subconscious=subs,
            temperature=temp,
        ))

    return scene, characters


def expand_scene_simple(user_input: str) -> dict:
    """Convenience wrapper that returns raw dict."""
    scene, characters = expand_scene(user_input)
    return {
        "scene": {
            "name": scene.name,
            "description": scene.description,
            "rules": scene.rules,
            "props": scene.props,
        },
        "characters": [c.__dict__ for c in characters],
        "conflict_seed": "",
    }