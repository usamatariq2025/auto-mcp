"""Tests for the centralized configuration module."""
import os
import pytest
from shared.config import ServiceConfig


class TestDefaults:
    def test_default_ports(self):
        assert ServiceConfig.BACKEND_PORT == 8000
        assert ServiceConfig.VALIDATOR_PORT == 8002
        assert ServiceConfig.ORCHESTRATOR_PORT == 8100
        assert ServiceConfig.GENERATOR_PORT == 8101
        assert ServiceConfig.UI_CONTROLLER_PORT == 8102

    def test_default_model(self):
        assert ServiceConfig.OPENAI_MODEL == "gpt-4o"

    def test_default_timeouts(self):
        assert ServiceConfig.HTTP_TIMEOUT == 30.0
        assert ServiceConfig.LLM_TIMEOUT == 120.0
        assert ServiceConfig.VALIDATION_TIMEOUT == 120.0

    def test_default_limits(self):
        assert ServiceConfig.MAX_CODE_SIZE == 1_000_000
        assert ServiceConfig.MAX_LINES == 10_000
        assert ServiceConfig.MAX_ITERATIONS == 5

    def test_default_scoring(self):
        assert ServiceConfig.MIN_SCORE == 10
        assert ServiceConfig.APPROVAL_THRESHOLD == 80


class TestServiceUrls:
    def test_get_service_url(self):
        url = ServiceConfig.get_service_url("backend")
        assert url == f"http://127.0.0.1:{ServiceConfig.BACKEND_PORT}"

    def test_get_service_url_with_path(self):
        url = ServiceConfig.get_service_url("orchestrator", "/pipeline/start")
        assert url.endswith("/pipeline/start")

    def test_get_all_service_urls(self):
        urls = ServiceConfig.get_all_service_urls()
        assert "backend" in urls
        assert "validator" in urls
        assert "orchestrator" in urls
        assert "generator" in urls
        assert "ui_controller" in urls

    def test_unknown_service_raises(self):
        with pytest.raises(ValueError, match="Unknown service"):
            ServiceConfig.get_service_url("nonexistent")


class TestValidation:
    def test_validate_returns_bool(self):
        result = ServiceConfig.validate()
        assert isinstance(result, bool)

    def test_valid_with_defaults(self):
        # Default ports are valid
        result = ServiceConfig.validate()
        assert result is True


class TestConstants:
    def test_constants_match_config(self):
        from shared.constants import ScoreThresholds, DefaultPorts
        assert ScoreThresholds.MIN_SCORE == ServiceConfig.MIN_SCORE
        assert ScoreThresholds.APPROVAL_THRESHOLD == ServiceConfig.APPROVAL_THRESHOLD
        assert DefaultPorts.BACKEND == ServiceConfig.BACKEND_PORT
        assert DefaultPorts.VALIDATOR == ServiceConfig.VALIDATOR_PORT
