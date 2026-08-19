"""Field validation tests for the stable screening fields."""

from backend.agent import parse_llm_response
from backend.config import ConversationStage
from backend.validator import (
    validate_city, validate_experience_platforms, validate_experience_years,
    validate_license, validate_name, validate_start_date,
)


def test_name_and_license_validation():
    assert validate_name("Elliot Morgan") == (True, "Elliot Morgan", False)
    assert validate_name("x") == (False, None, False)
    assert validate_license(True) == (True, True, False)
    assert validate_license(False) == (True, False, True)


def test_supported_city_aliases_normalize():
    assert validate_city("Brum") == (True, "Birmingham", False)
    assert validate_city("Newcastle") == (True, "Newcastle upon Tyne", False)
    assert validate_city("Dublin City") == (True, "Dublin", False)
    assert validate_city("Cork City") == (True, "Cork", False)
    assert validate_city("Galway City") == (True, "Galway", False)
    assert validate_city("Limerick City") == (True, "Limerick", False)


def test_unsupported_and_ambiguous_cities():
    assert validate_city("Belfast")[2] is True
    assert validate_city("somewhere") == (False, None, False)
    assert validate_city("wherever you need") == (False, None, False)


def test_experience_years_and_systems():
    assert validate_experience_years(0) == (True, 0.0, False)
    assert validate_experience_years(2.345) == (True, 2.35, False)
    assert validate_experience_years(-1)[0] is False
    assert validate_experience_platforms(["FieldNest", "CrewOrbit"]) == (True, ["FieldNest", "CrewOrbit"], False)
    assert validate_experience_platforms("none") == (True, [], False)
    assert validate_experience_platforms("many") == (False, None, False)


def test_start_dates_and_legacy_field_parser():
    assert validate_start_date("ASAP") == (True, "ASAP", False)
    assert validate_start_date("2026-09-01")[0] is True
    result = parse_llm_response({"field_value":"Dublin","response":"Thanks."}, stage=ConversationStage.CITY.value)
    assert result.extracted_fields == {"city_zone":"Dublin"}
