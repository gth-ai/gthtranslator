# app/detect.py
"""Heuristic FR/EN language detection (no external deps)."""

_FR_STOPWORDS = {
    "je", "tu", "il", "elle", "nous", "vous", "ils", "le", "la", "les",
    "un", "une", "des", "et", "est", "suis", "très", "vous", "de", "du",
    "que", "qui", "pas", "plus", "avec", "pour", "dans", "sur", "bonjour",
}
_EN_STOPWORDS = {
    "i", "you", "he", "she", "we", "they", "the", "a", "an", "and", "is",
    "am", "are", "very", "of", "to", "that", "which", "not", "with", "for",
    "in", "on", "hello", "happy", "see", "today",
}
_FR_ACCENTS = set("àâäçéèêëîïôöùûüœ")


def detect_lang(text: str) -> str:
    """Return 'fr' or 'en'. Defaults to 'en' when no signal."""
    lowered = text.lower()
    words = [w.strip(".,!?;:\"'()") for w in lowered.split()]
    fr_hits = sum(1 for w in words if w in _FR_STOPWORDS)
    en_hits = sum(1 for w in words if w in _EN_STOPWORDS)
    # Accents are one weighted signal for French, not an absolute override:
    # English text with loanwords/names (résumé, café, naïve) must still be
    # classified by stopword evidence when that evidence points to English.
    accent_count = sum(1 for ch in lowered if ch in _FR_ACCENTS)
    if accent_count and en_hits == 0:
        fr_hits += accent_count
    if fr_hits > en_hits:
        return "fr"
    return "en"


def target_of(src: str) -> str:
    """Return the opposite language code."""
    return "en" if src == "fr" else "fr"
