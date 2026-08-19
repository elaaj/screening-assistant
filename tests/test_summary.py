"""Recruiter summary and transcript tests for field-service content."""

import pytest

from backend.summary import _build_fallback_summary, format_transcript, validate_extraction_schema


def test_transcript_and_extraction_schema():
    transcript = format_transcript([{"role":"assistant","content":"Welcome"},{"role":"user","content":"I am Elliot Morgan"}])
    assert transcript == "Assistant: Welcome\nCandidate: I am Elliot Morgan"
    validate_extraction_schema({"driver_license": True, "experience_platforms": ["FieldNest"]})
    with pytest.raises(ValueError):
        validate_extraction_schema({"driver_license": "yes"})


def test_qualified_summary_uses_field_service_terms():
    summary = _build_fallback_summary({"full_name":"Elliot Morgan","driver_license":True,"city_zone":"Manchester","availability":"full-time","preferred_schedule":"morning","experience_years":4,"experience_platforms":["FieldNest"],"start_date":"ASAP"}, "qualified")
    assert "Elliot Morgan" in summary
    assert "field-service" in summary


def test_disqualification_and_review_summaries():
    no_license = _build_fallback_summary({"full_name":"Priya Nair","driver_license":False,"disqualification_reason":"no_license"}, "disqualified")
    outside = _build_fallback_summary({"full_name":"Marcus Reed","city_zone":"Belfast","disqualification_reason":"outside_area"}, "disqualified")
    review = _build_fallback_summary({"full_name":"Chloe Bennett"}, "needs_review")
    assert "license" in no_license.lower()
    assert "outside" in outside.lower()
    assert "review" in review.lower()
