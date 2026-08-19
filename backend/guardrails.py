"""Deterministic English guardrails for withdrawal and respectful screening."""

import re


_EXIT_PHRASES = {
    "i want to stop", "i don't want to continue", "i dont want to continue",
    "i do not want to continue", "i want to leave", "i'm done", "im done",
    "no thanks", "no thank you", "cancel", "quit", "stop", "bye", "goodbye",
    "good bye", "end", "leave", "exit", "i give up", "forget it", "never mind",
    "nevermind",
}

FRONTEND_STOP_SIGNAL = "[STOP]"

_CONFIRMATION_PHRASES = {
    "yes", "yeah", "yep", "yup", "sure", "ok", "okay", "of course",
    "absolutely", "correct", "right", "affirmative", "definitely",
}
_DENIAL_PHRASES = {
    "no", "nope", "nah", "not really", "no way", "never",
    "i changed my mind", "actually no",
}

# Conservative English-only patterns for unambiguous abuse or profanity.
_OFFENSIVE_WORDS = [
    "fuck", "fucking", "fucker", "fucked", "fck", "shit", "shitty", "bullshit",
    "asshole", "arsehole", "bitch", "bitches", "damn", "damned", "bastard",
    "bastards", "dick", "dickhead", "cunt", "motherfucker", "mf", "stfu", "gtfo",
    "idiot", "moron", "retard", "retarded", "stupid bot", "dumb bot", "useless bot",
    "piece of shit", "pos", "go to hell", "screw you", "f you", "f off", "kys",
]
_OFFENSIVE_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(word) for word in sorted(_OFFENSIVE_WORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_EXIT_CONFIRMATION = (
    "It looks like you'd like to end the conversation. "
    "Are you sure you want to stop the AsterVale screening?"
)
_WITHDRAWAL_MESSAGE = (
    "Understood{name_part}. We've ended the screening. "
    "If you change your mind, you are welcome to apply again."
)
_OFFENSIVE_WARNING = (
    "I understand you may be frustrated, but please keep the conversation respectful "
    "so we can continue the screening. Shall we return to the previous question?"
)
_OFFENSIVE_TERMINATION = (
    "Unfortunately, we cannot continue the screening because of the tone of the conversation. "
    "You are welcome to apply again in the future."
)


def _normalize(text: str) -> str:
    """Normalize punctuation and whitespace for short phrase matching."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\s']", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def detect_exit_intent(text: str) -> bool:
    """Return whether a short message clearly asks to stop the screening."""
    if text.strip() == FRONTEND_STOP_SIGNAL:
        return True
    normalized = _normalize(text)
    if len(normalized.split()) > 6:
        return False
    if normalized in _EXIT_PHRASES:
        return True
    trailing_filler = {"please", "now", "bye", "thanks"}
    for phrase in _EXIT_PHRASES:
        if normalized.startswith(phrase):
            remainder = normalized[len(phrase):].strip()
            if not remainder or all(word in trailing_filler for word in remainder.split()):
                return True
    return False


def detect_offensive_content(text: str) -> bool:
    """Return whether an English abusive/profane expression is present."""
    return bool(_OFFENSIVE_PATTERN.search(text))


def detect_confirmation(text: str) -> bool:
    """Return whether the normalized message is an affirmative confirmation."""
    return _normalize(text) in _CONFIRMATION_PHRASES


def detect_denial(text: str) -> bool:
    """Return whether the normalized message is a negative denial."""
    return _normalize(text) in _DENIAL_PHRASES


def get_exit_confirmation_message(language: str = "en") -> str:
    """Return the English withdrawal confirmation prompt."""
    return _EXIT_CONFIRMATION


def get_withdrawal_message(language: str = "en", name: str | None = None) -> str:
    """Return the English voluntary-withdrawal message."""
    name_part = f", {name}" if name else ""
    return _WITHDRAWAL_MESSAGE.format(name_part=name_part)


def get_offensive_warning_message(language: str = "en") -> str:
    """Return the first-strike respectful-conduct warning."""
    return _OFFENSIVE_WARNING


def get_offensive_termination_message(language: str = "en") -> str:
    """Return the terminal message for repeated offensive input."""
    return _OFFENSIVE_TERMINATION
