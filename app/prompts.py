# app/prompts.py
"""Build OpenAI chat messages for a translation request."""

LANG_NAMES = {"fr": "French", "en": "English"}


def build_messages(text: str, src: str, tgt: str) -> list[dict]:
    src_name = LANG_NAMES[src]
    tgt_name = LANG_NAMES[tgt]
    system = (
        f"You are a professional translator. Translate the user's message "
        f"from {src_name} to {tgt_name}. Output ONLY the translation — no "
        f"notes, no explanations, no quotes, no preamble."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": text},
    ]
