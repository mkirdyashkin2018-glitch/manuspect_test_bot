# bot/app/llm/memory.py
from __future__ import annotations
import aiosqlite
import tiktoken
from pathlib import Path
from typing import Literal, List, Tuple, Optional

DB_PATH = Path(".data/memory.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

Role = Literal["user", "assistant", "system"]

async def init_memory() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            chat_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            ts    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_messages_chat_ts ON messages(chat_id, ts)")
        await db.commit()

async def save_message(chat_id: str, role: Role, content: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO messages(chat_id, role, content) VALUES (?, ?, ?)",
                         (chat_id, role, content))
        await db.commit()

async def load_messages(chat_id: str, limit: int = 100) -> List[Tuple[Role, str]]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT role, content FROM messages WHERE chat_id=? ORDER BY ts DESC LIMIT ?",
            (chat_id, limit),
        ) as cur:
            rows = await cur.fetchall()
    rows.reverse()
    return [(r[0], r[1]) for r in rows]

def _estimate_tokens(text: str) -> int:
    try:
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        # эвристика: +-4 символа на токен
        return max(1, len(text) // 4)

def trim_history_to_budget(
    system_prompt: str,
    history: List[Tuple[Role, str]],
    user_text: str,
    max_context_tokens: int,
    max_output_tokens: int,
) -> List[Tuple[Role, str]]:
    """
    Возвращает урезанную историю (без system и текущего user), чтобы
    system + trimmed_history + user_text уместились в (max_context_tokens - max_output_tokens).
    """
    budget = max_context_tokens - max_output_tokens
    # начинаем с конца и добавляем назад пока есть место
    acc: List[Tuple[Role, str]] = []
    # system + текущий вопрос
    base_tokens = _estimate_tokens(system_prompt) + _estimate_tokens(user_text)

    total = base_tokens
    for role, content in reversed(history):
        t = _estimate_tokens(content)
        if total + t > budget:
            break
        acc.append((role, content))
        total += t
    acc.reverse()
    return acc
