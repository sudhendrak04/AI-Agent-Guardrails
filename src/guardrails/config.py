"""Strict settings for the local health server."""

from collections.abc import Mapping
from os import environ
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, hide_input_in_errors=True)

    log_level: Literal["info", "warning", "error", "critical"] = Field(
        default="info", validation_alias="GUARDRAILS_LOG_LEVEL"
    )


def load_settings(environment: Mapping[str, str] = environ) -> Settings:
    """Read namespaced settings and reject unknown or invalid values."""
    values = {name: value for name, value in environment.items() if name.startswith("GUARDRAILS_")}
    return Settings.model_validate(values)
