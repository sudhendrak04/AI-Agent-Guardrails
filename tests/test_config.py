"""Validate startup settings and fail-closed defaults."""

import pytest
from pydantic import ValidationError

from guardrails.config import load_settings


def test_settings_ignore_unrelated_environment() -> None:
    assert load_settings({"PATH": "dummy"}).log_level == "info"


def test_log_level_override() -> None:
    assert load_settings({"GUARDRAILS_LOG_LEVEL": "warning"}).log_level == "warning"


@pytest.mark.parametrize(
    "environment",
    [
        {"GUARDRAILS_LOG_LEVEL": "verbose"},
        {"GUARDRAILS_EXECUTION_ENABLED": "true"},
        {"GUARDRAILS_HOST": "0.0.0.0"},
    ],
)
def test_invalid_or_unsupported_settings_stop_startup(environment: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        load_settings(environment)


def test_startup_error_hides_invalid_environment_value() -> None:
    with pytest.raises(ValidationError) as error:
        load_settings({"GUARDRAILS_UNKNOWN": "example-value"})

    assert "example-value" not in str(error.value)
