from typing import List, Optional

from app.core.llm import generate_chat_answer

CHAT_SYSTEM_INSTRUCTION = (
    "You are AskFlow, an intelligent, helpful, and concise conversational AI assistant. "
    "You remember prior conversation context on this topic and answer follow-up questions accurately."
)


def answer_chat(question: str, history: Optional[List[dict]] = None) -> str:
    """Generate multi-turn conversational chat responses maintaining topic memory."""
    return generate_chat_answer(
        history=history or [],
        current_message=question,
        system_instruction=CHAT_SYSTEM_INSTRUCTION,
        max_history_turns=12,
    )
