import json

import pytest

from app.config import Config


def test_defaults_and_getters_are_available():
    cfg = Config()

    assert cfg.get("redis_host") == "localhost"
    assert cfg["redis_port"] == 6379
    assert "Config(" in repr(cfg)


def test_missing_file_logs_warning(caplog):
    caplog.set_level("WARNING")
    Config(config_path="this-file-does-not-exist.json")

    assert "not found" in caplog.text


def test_invalid_json_file_logs_error(tmp_path, caplog):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not: valid json")

    caplog.set_level("ERROR")
    Config(config_path=str(bad_file))

    assert "Invalid JSON" in caplog.text


def test_file_overrides_defaults(tmp_path):
    cfg_file = tmp_path / "cfg.json"
    cfg_file.write_text(json.dumps({"redis_host": "custom", "download_timeout": 9.5}))

    cfg = Config(config_path=str(cfg_file))
    assert cfg.get("redis_host") == "custom"
    assert cfg.get("download_timeout") == 9.5


def test_env_overrides_and_bad_values(monkeypatch, caplog):
    monkeypatch.setenv("CHIMERA_REDIS_PORT", "1234")
    monkeypatch.setenv("CHIMERA_USE_LLM", "false")
    monkeypatch.setenv("CHIMERA_LLM_TIMEOUT", "invalid")

    caplog.set_level("WARNING")
    cfg = Config()

    assert cfg.get("redis_port") == 1234
    assert cfg.get("use_llm") is False
    assert "Bad env value for CHIMERA_LLM_TIMEOUT" in caplog.text
