import json
import logging
import os

import pytest

from app.config import Config


def test_default_values_are_set():
    cfg = Config()
    assert cfg.get("redis_host") == "localhost"
    assert cfg["redis_port"] == 6379
    assert cfg.get("use_llm") is True


def test_load_from_file(tmp_path, caplog):
    caplog.set_level(logging.INFO)

    cfg_path = tmp_path / "test_config.json"
    cfg_data = {"redis_host": "127.0.0.1", "download_retries": 5}
    cfg_path.write_text(json.dumps(cfg_data), encoding="utf-8")

    cfg = Config(str(cfg_path))
    assert cfg.get("redis_host") == "127.0.0.1"
    assert cfg.get("download_retries") == 5
    assert "Loaded config" in caplog.text


def test_missing_config_file_uses_defaults(caplog):
    cfg = Config("does_not_exist.json")
    assert cfg.get("redis_host") == "localhost"
    assert "not found" in caplog.text.lower()


def test_invalid_json_is_handled(caplog, tmp_path):
    cfg_path = tmp_path / "bad.json"
    cfg_path.write_text("{not: valid", encoding="utf-8")

    cfg = Config(str(cfg_path))
    assert cfg.get("redis_host") == "localhost"
    assert "invalid json" in caplog.text.lower()


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("CHIMERA_REDIS_HOST", "redis.local")
    monkeypatch.setenv("CHIMERA_REDIS_PORT", "7777")
    monkeypatch.setenv("CHIMERA_USE_LLM", "false")

    cfg = Config()
    assert cfg.get("redis_host") == "redis.local"
    assert cfg.get("redis_port") == 7777
    assert cfg.get("use_llm") is False


def test_env_override_bad_value_logs_warning(monkeypatch, caplog):
    monkeypatch.setenv("CHIMERA_REDIS_PORT", "not-a-number")

    cfg = Config()
    assert cfg.get("redis_port") == 6379
    assert "bad env value" in caplog.text.lower()
