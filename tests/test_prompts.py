# tests/test_prompts.py
from app.prompts import build_messages, LANG_NAMES


def test_build_messages_structure():
    msgs = build_messages("Bonjour", "fr", "en")
    assert len(msgs) == 2
    assert msgs[0]["role"] == "system"
    assert msgs[1]["role"] == "user"
    assert msgs[1]["content"] == "Bonjour"


def test_build_messages_uses_full_language_names():
    msgs = build_messages("Bonjour", "fr", "en")
    assert "French" in msgs[0]["content"]
    assert "English" in msgs[0]["content"]


def test_build_messages_direction_fr_to_en():
    msgs = build_messages("Bonjour", "fr", "en")
    assert "from French to English" in msgs[0]["content"]


def test_build_messages_direction_en_to_fr():
    msgs = build_messages("Hello", "en", "fr")
    assert "from English to French" in msgs[0]["content"]


def test_build_messages_instructs_translation_only():
    msgs = build_messages("Hello", "en", "fr")
    assert "only" in msgs[0]["content"].lower()


def test_lang_names_cover_both():
    assert LANG_NAMES["fr"] == "French"
    assert LANG_NAMES["en"] == "English"
