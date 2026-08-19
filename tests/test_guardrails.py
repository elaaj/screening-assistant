"""English withdrawal and safety guardrail tests."""

from backend.guardrails import (
    FRONTEND_STOP_SIGNAL, detect_confirmation, detect_denial, detect_exit_intent,
    detect_offensive_content, get_exit_confirmation_message, get_offensive_warning_message,
    get_withdrawal_message,
)


def test_exit_phrases_and_stop_signal():
    for phrase in ("stop", "I want to leave", "never mind", FRONTEND_STOP_SIGNAL):
        assert detect_exit_intent(phrase)
    assert not detect_exit_intent("I quit my previous job and now work in London")


def test_confirmation_and_denial():
    assert detect_confirmation("yes")
    assert detect_confirmation("absolutely")
    assert detect_denial("nope")
    assert not detect_confirmation("London")


def test_english_offensive_detection_and_messages():
    assert detect_offensive_content("This is bullshit")
    assert detect_offensive_content("You are a useless bot")
    assert not detect_offensive_content("My name is Chloe Bennett")
    assert "screening" in get_exit_confirmation_message("unsupported").lower()
    assert "respectful" in get_offensive_warning_message().lower()
    assert "Chloe" in get_withdrawal_message(name="Chloe")
