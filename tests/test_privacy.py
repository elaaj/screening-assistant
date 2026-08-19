"""Input-safety and privacy utility tests."""

from backend.privacy import log_event, sanitize_input


def test_sanitize_input_removes_control_characters():
    assert sanitize_input("Hello\x00\x07 technician") == "Hello technician"
    assert len(sanitize_input("x" * 1000)) <= 450


def test_event_logging_is_non_raising():
    log_event("conversation-id", "name", "field_collected")
