"""Memory management - diary, reflection, drama scoring."""

from __future__ import annotations
import json
import os
import re
import urllib.request
from pathlib import Path
from ..schema import CharacterState


def _load_api_key() -> str:
    """Load MiniMax API key from ~/.hermes/auth.json."""
    auth_path = Path.home() / ".hermes" / "auth.json"
    try:
        with open(auth_path) as f:
            d = json.load(f)
        pool = d.get("credential_pool", {})
        for entry in pool.get("minimax-cn", []):
            if token := entry.get("access_token"):
                return token
    except Exception:
        pass
    # fallback to env
    if token := os.getenv("MINIMAX_CN_API_KEY"):
        return token
    raise RuntimeError("MINIMAX_CN_API_KEY not found in auth.json or environment")


def _call_minimax(prompt: str, timeout: int = 120) -> str:
    """Call MiniMax chat API for short reflection text (≤50 chars)."""
    api_key = _load_api_key()
    payload = {
        "model": "MiniMax-M2.7",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 128,
        "temperature": 0.3,
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        "https://api.minimaxi.com/v1/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    resp = urllib.request.urlopen(req, timeout=timeout)
    raw = resp.read().decode()
    # Strip thinking tags
    raw = raw.replace("<think>", "").replace("</think>", "")
    parsed = json.loads(raw)
    content = parsed["choices"][0]["message"]["content"]
    # Strip thinking tags - handle missing closing tag with heuristic
    while "<think>" in content:
        start = content.find("<think>")
        end = content.find("</think>", start)
        if end == -1:
            break
        content = content[:start] + content[end + len("</think>"):]
    content = content.lstrip()
    if content.startswith("k>"):
        content = content[2:]
    # If still has thinking/meta markers, extract a valid Chinese paragraph
    meta_markers = [
        "The user", "Let me", "I need", "我需要", "用户要求",
        "We need", "We should", "write a", "写一段",
        "角色：", "状态：", "内心：", "根据以下",
    ]
    if any(m in content for m in meta_markers):
        lines = content.split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Reject if line itself is a thinking/meta marker
            if any(line.startswith(m) for m in meta_markers):
                continue
            # Accept line with enough Chinese characters
            if len(re.findall(r"[\u4e00-\u9fff]", line)) >= 5:
                content = line
                break
        else:
            # All lines were thinking/meta — discard entirely
            return ""
    return content.strip()


def write_diary(state: CharacterState, tick: int, action: str, dialogue: str) -> str:
    """Write a diary entry for the current tick. Returns the diary text."""
    diary_text = f"[Tick {tick}] {action}"
    if dialogue:
        diary_text += f' | Said: "{dialogue}"'
    state.diary.append(type("DiaryEntry", (), {"tick": tick, "content": diary_text})())
    return diary_text


def score_drama(tick: int, action: str, dialogue: str, recent_reflections: list) -> float:
    """
    Score how dramatic this event is (0.0-1.0).
    Phase 1 uses a simple heuristic to avoid excessive LLM calls.
    """
    drama_keywords = [
        "冲突", "争吵", "秘密", "发现", "离开", "回来", "等待", "犹豫",
        "矛盾", "质问", "坦白", "隐瞒", "欺骗", "真相", "后悔", "决定",
        "问", "递", "端", "放", "坐", "站", "走", "看", "说", "答", "笑",
    ]
    score = 0.1  # baseline
    text = action + " " + dialogue
    for kw in drama_keywords:
        if kw in text:
            score += 0.15
    return min(score, 1.0)


def reflect(state: CharacterState, tick: int) -> str | None:
    """
    Conditionally write a reflection based on drama score.
    Returns the reflection text or None if not dramatic enough.
    """
    if not state.diary:
        return None

    # Only trigger every 2 ticks to avoid excessive API calls
    if tick % 2 != 0:
        return None

    recent = state.diary[-3:]
    recent_text = " ".join(e.content for e in recent)

    # Extract action and dialogue from the latest diary entry
    # Diary format: "[Tick N] action | Said: \"dialogue\""
    latest = recent[-1].content
    match = re.search(r"\] (.+?)(?: \| Said: (.+))?$", latest)
    if match:
        action_part = match.group(1).strip()
        dialogue_part = match.group(2).strip('"') if match.group(2) else ""
    else:
        action_part = latest
        dialogue_part = ""

    drama = score_drama(tick, action_part, dialogue_part, state.reflections)

    if drama < 0.2:
        return None

    prompt = f"""根据以下日记条目，写一段角色的内心反思（30字以内）：

角色：{state.name}（{state.personality}）
内在矛盾：{state.inner_conflict}
最近的经历：{recent_text}

要求：
- 30字以内
- 体现角色的内在矛盾
- 用第一人称
- 不要解释，直接写反思内容

只输出反思内容，不要其他内容。"""

    reflection_text = _call_minimax(prompt).strip()
    # Ensure it's not too long
    if len(reflection_text) > 50:
        reflection_text = reflection_text[:50]

    state.reflections.append(
        type("Reflection", (), {"tick": tick, "content": reflection_text, "drama_score": drama})()
    )
    return reflection_text
