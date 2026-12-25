from typing import List, Optional

from app.core.config import get_settings

FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]


def _get_genai_model(model_name: str, system_instruction: Optional[str] = None):
    settings = get_settings()
    if not settings.gemini_api_key:
        raise RuntimeError("Missing GEMINI_API_KEY in environment/.env")

    try:
        import google.generativeai as genai
    except ModuleNotFoundError as e:
        raise RuntimeError(
            "Missing dependency google-generativeai. Run: pip install google-generativeai"
        ) from e

    genai.configure(api_key=settings.gemini_api_key)
    kwargs = {}
    if system_instruction:
        kwargs["system_instruction"] = system_instruction
    return genai.GenerativeModel(model_name, **kwargs)


def _format_history(history: List[dict]) -> List[dict]:
    formatted = []
    for msg in history:
        role = "user" if msg.get("role") == "user" else "model"
        content = msg.get("content", "").strip()
        if content:
            formatted.append({"role": role, "parts": [content]})
    return formatted


def generate_answer(prompt: str, system_instruction: Optional[str] = None) -> str:
    """Generate a single-turn completion with automatic model fallback."""
    settings = get_settings()
    models_to_try = [settings.gemini_model] + [m for m in FALLBACK_MODELS if m != settings.gemini_model]

    last_error = None
    for model_name in models_to_try:
        try:
            model = _get_genai_model(model_name, system_instruction=system_instruction)
            resp = model.generate_content(prompt, request_options={"timeout": 30})
            return getattr(resp, "text", "").strip()
        except Exception as exc:
            last_error = exc
            err_str = str(exc).lower()
            if "quota" in err_str or "429" in err_str or "resourceexhausted" in err_str or "404" in err_str:
                continue
            raise exc

    if last_error:
        err_msg = str(last_error)
        if "quota" in err_msg.lower() or "429" in err_msg or "resourceexhausted" in err_msg.lower():
            return (
                "Gemini API Quota Exceeded (429): The free tier daily request limit for this API key "
                "has been reached on Google AI Studio. Please retry later or provide a new API key in `.env`."
            )
        raise last_error
    return ""


def generate_chat_answer(
    history: List[dict],
    current_message: str,
    system_instruction: Optional[str] = None,
    max_history_turns: int = 10,
) -> str:
    """Generate a multi-turn conversational response preserving prior chat context with model fallback."""
    settings = get_settings()
    models_to_try = [settings.gemini_model] + [m for m in FALLBACK_MODELS if m != settings.gemini_model]

    recent_history = history[-max_history_turns:] if history else []
    formatted_history = _format_history(recent_history)

    last_error = None
    for model_name in models_to_try:
        try:
            model = _get_genai_model(model_name, system_instruction=system_instruction)
            chat = model.start_chat(history=formatted_history)
            resp = chat.send_message(current_message, request_options={"timeout": 30})
            return getattr(resp, "text", "").strip()
        except Exception as exc:
            last_error = exc
            err_str = str(exc).lower()
            if "quota" in err_str or "429" in err_str or "resourceexhausted" in err_str or "404" in err_str:
                continue
            raise exc

    if last_error:
        err_msg = str(last_error)
        if "quota" in err_msg.lower() or "429" in err_msg or "resourceexhausted" in err_msg.lower():
            return (
                "Gemini API Quota Exceeded (429): The free tier daily request limit has been reached "
                "for this API key on Google AI Studio. Please retry later or provide a new API key in `.env`."
            )
        raise last_error
    return ""

