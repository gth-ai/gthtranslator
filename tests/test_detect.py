# tests/test_detect.py
from app.detect import detect_lang, target_of


def test_detect_french_by_stopwords():
    assert detect_lang("Bonjour, je suis très content de vous voir") == "fr"


def test_detect_english_by_stopwords():
    assert detect_lang("Hello, I am very happy to see you today") == "en"


def test_detect_french_by_accents():
    assert detect_lang("Ça déçà résumé") == "fr"


def test_detect_english_with_accented_loanword():
    # Accents are a weighted signal, not an absolute override: an English
    # sentence with an accented loanword must still detect as 'en'.
    assert detect_lang("I sent my résumé to the office today") == "en"


def test_detect_defaults_to_english_when_ambiguous():
    assert detect_lang("OK 123") == "en"


def test_target_of_flips_language():
    assert target_of("fr") == "en"
    assert target_of("en") == "fr"
