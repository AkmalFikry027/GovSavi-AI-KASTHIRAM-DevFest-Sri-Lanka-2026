"""Shared, fail-closed configuration checks for cloud SDK providers."""

import os
from collections.abc import Mapping

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError

_EMULATOR_ENVIRONMENTS = frozenset({"development", "testing"})


def validate_emulator_endpoint(
    settings: Settings,
    *,
    variable: str,
    configured_host: str | None,
    environ: Mapping[str, str] | None = None,
) -> str | None:
    """Require the SDK process environment to match the validated setting."""
    process_environment = os.environ if environ is None else environ
    current_host = process_environment.get(variable)

    if settings.app_env == "testing" and configured_host is None:
        raise ServiceUnavailableError()
    if settings.app_env not in _EMULATOR_ENVIRONMENTS:
        if configured_host is not None or current_host is not None:
            raise ServiceUnavailableError()
        return None
    if configured_host is None:
        if current_host is not None:
            raise ServiceUnavailableError()
        return None
    if current_host != configured_host:
        raise ServiceUnavailableError()
    return configured_host


def validate_process_setting(
    *,
    variable: str,
    configured_value: str | None,
    environ: Mapping[str, str] | None = None,
) -> None:
    """Reject SDK process settings that differ from validated configuration."""
    process_environment = os.environ if environ is None else environ
    if process_environment.get(variable) != configured_value:
        raise ServiceUnavailableError()
