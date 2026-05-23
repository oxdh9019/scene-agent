"""Generate narrative text from a tick event."""

from __future__ import annotations
import json
import os
import re
import urllib.request
from pathlib import Path
from ..schema import CharacterState, Scene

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
    """
    Extract narrative from LLM response by removing thinking blocks.
    Uses two strategies:
    1. Remove properly closed <think>...[/do_strip] blocks
    2. Extract the last valid Chinese narrative paragraph (most reliable)
    """
    # Strategy 1: Remove properly closed thinking blocks
    while "<think>" in text:
        start = text.find("<think>")
        end = text.find("</think>", start)
        if end == -1:
            break
        # Remove everything from start to end of closing tag + trailing newlines
        before = text[:start]
        after_close = end + len("</think>")
        # Skip trailing newlines after closing tag
        if text[after_close:after_close+2] == "\n\n":
            after_close += 2
        elif text[after_close] == "\n":
            after_close += 1
        after = text[after_close:]
        text = (before + " " + after).strip()

    # Strategy 2: Find valid narrative paragraphs
    # Scene description patterns:
    scene_starts = [
        "凌晨", "深夜", "半夜", "黄昏", "昏黄灯光",
        "拉面馆", "拉面馆里", "拉面馆内", "热气", "蒸汽",
        "灯光下", "灯光映", "灯光把"
    ]

    # Lines that indicate thinking content (should skip entire line)
    thinking_line_markers = [
        "用户要求", "我需要", "Let me", "I need to",
        "角色：", "状态：", "动作：", "对话：", "场景：",
        "character:", "state:", "action:", "dialogue:",
        "The user wants", "I need to write",
        "Let me write", "Let me count", "数一下字符数",
        "大约", "字符，符合", "个字符",
        "我需要写", "第三人称叙事",
        "Count each", "Let's craft", "We have to output",
        " chinese narrative", "character Chinese",
        "约180字", "约200字", "符合要求",
        "Key details:", "Setting:", "Current state:",
        "I need a", "Must have", "integrate scene",
        "The paragraph", "We have to output",
        "让我写", "让我分析", "让我构思",
        "内心：", "The user is asking",
    ]

    # Split into lines for more granular processing
    lines = text.split("\n")

    valid_lines = []
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue

        # Skip lines that contain thinking markers
        if any(m in line for m in thinking_line_markers):
            continue

        # Skip lines that look like character counting (e.g., "1 深")
        if re.match(r"^\d+\s+[\u4e00-\u9fff]$", line):
            continue

        # Check if line starts with scene description
        is_scene_start = any(line.startswith(pat) for pat in scene_starts)

        # Check if line is substantial (50+ Chinese chars)
        chinese_chars = re.findall(r"[\u4e00-\u9fff]", line)
        is_substantial = len(chinese_chars) >= 50

        # Check for unbalanced brackets (thinking artifacts)
        has_brackets = "[" in line or "{" in line or "]" in line

        if is_scene_start and is_substantial and not has_brackets:
            valid_lines.append(line)

    # Return the first valid line (most likely the actual narrative)
    if valid_lines:
        return valid_lines[0]

    # Fallback: return cleaned text
    text = text.lstrip()
    if text.startswith("k>"):
        text = text[2:]
    return text.strip()


def _call_minimax(prompt: str, max_tokens: int = 512, timeout: int = 120) -> str:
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


def generate_narrative(
    character: CharacterState,
    scene: Scene,
    action: str,
    dialogue: str,
    tick: int,
) -> str:
    """Turn a character's action and dialogue into flowing narrative prose."""
    return generate_narrative_llm(character, scene, action, dialogue, tick)


def generate_narrative_llm(
    character: CharacterState,
    scene: Scene,
    action: str,
    dialogue: str,
    tick: int,
) -> str:
    """Use LLM to generate narrative prose."""
    # Build a condensed rules string for context
    rules_str = "；".join(scene.rules) if scene.rules else "无特殊规则"
    props_str = "；".join(scene.props) if scene.props else "无特殊道具"
    system_instruction = (
        "Output only the narrative text. No analysis, no commentary, no counting, no bracketed inner thoughts. "
        "Start directly with scene description."
    )
    user_prompt = (
        f"场景：{scene.name}，{scene.description[:60]}\n"
        f"场景规则：{rules_str}\n"
        f"可用道具：{props_str}\n"
        f"角色：{character.name}（{character.personality}）\n"
        f"当前状态：{character.current_state}\n"
        f"动作：{action}\n"
        f"对话：{dialogue if dialogue else '（无）'}\n\n"
        "写作要求：\n"
        "- 150-200字，第三人称叙事\n"
        "- 将动作自然融入场景，通过动作和神态暗示内心，而非直接陈述\n"
        "- 对话直接嵌入叙事\n"
        "- 感官细节只选1-2个，不要每个段落都重复灯光/蒸汽/声音\n"
        "- 叙事从场景描写或动作开始，不要从时间标注开始（如\"凌晨三点\"）\n"
        "- 只输出叙事正文，不要输出其他内容\n"
    )
    return _call_minimax_with_system(system_instruction, user_prompt, max_tokens=512)


def _call_minimax_with_system(system: str, user: str, max_tokens: int = 512, timeout: int = 120) -> str:
    """Call MiniMax with system + user messages. Strips thinking tags. 1 retry."""
    for attempt in range(2):
        try:
            payload = {
                "model": "MiniMax-M2.7",
                "max_tokens": max_tokens,
                "temperature": 0.7,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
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
