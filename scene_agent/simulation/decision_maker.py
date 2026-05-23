"""Decision maker - character decides what to do next."""

from __future__ import annotations
import json
import os
import urllib.request
from pathlib import Path
from ..schema import CharacterState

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


def _call_minimax(prompt: str, max_tokens: int = 2048, timeout: int = 300,
                  temperature: float = 0.8) -> str:
    """Call MiniMax chat API. Uses per-character temperature."""
    for attempt in range(2):
        try:
            payload = {
                "model": "MiniMax-M2.7",
                "max_tokens": max_tokens,
                "temperature": temperature,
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


def decide_action(
    character: CharacterState,
    perception: str,
    tick: int,
) -> dict:
    """
    Have the character decide what to do this tick.
    Returns dict with: action, dialogue, new_state, new_goal
    """
    # Build emotional triggers string
    triggers_str = ", ".join(character.emotional_triggers) if character.emotional_triggers else "无"
    # Build subconscious string
    sub_str = "\n".join(f"- {r}" for r in character.subconscious) if character.subconscious else "无"

    prompt = f"""你是一个角色，在场景中生活。你不是旁白，你的每一个行动都真实发生过。

【角色档案】
姓名：{character.name}
人格：{character.personality}
背景：{character.age}岁，{character.education}，{character.gender}，{character.growth_environment}
语言风格：{character.speaking_style}
行为签名：{character.behavioral_signature}
情绪触发器：{triggers_str}
决策倾向：{character.decision_bias}
潜意识（自动触发）：{sub_str}
内在矛盾：{character.inner_conflict}

{perception}

Tick {tick}

你接下来要做什么？请用以下JSON格式输出：

```json
{{"action": "具体的动作描写，20字以内",
  "dialogue": "说出的具体话语，50字以内。如果不说话才写空字符串''",
  "new_state": "动作后的新状态，30字以内",
  "new_goal": "动作后的新目标，如果目标没变就写原目标"}}
```

决策规则：
- 如果感知里提到了其他人，他们刚才可能已经做了动作或说了话
- 你必须对其他人的行为/话语做出反应，不能无视他们
- 对话要自然，符合角色的语言风格
- 动作和对话要形成因果关系：先有动作/事件，再有对话
- 注意情绪触发器：如果当前情况触发了你的情绪词，action/dialogue 要体现情绪波动
- 潜意识规则可能在无意识状态下触发，这种情况下 action 可能先于对话
- 只输出JSON，不要其他内容"""

    raw = _call_minimax(prompt, temperature=character.temperature)

    # Extract JSON
    import re
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            result = json.loads(match.group())
        except json.JSONDecodeError:
            result = _fallback(character)
    else:
        result = _fallback(character)

    # Ensure all required keys exist
    result.setdefault("action", "站着不动")
    result.setdefault("dialogue", "")
    result.setdefault("new_state", character.current_state)
    result.setdefault("new_goal", character.goal)

    return result


def _fallback(character: CharacterState) -> dict:
    return {
        "action": "环顾四周",
        "dialogue": "",
        "new_state": "观察中",
        "new_goal": character.goal,
    }