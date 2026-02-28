import os
import json
import tempfile
import pytest
from app.config import Config


def write_file(content: str):
    f = tempfile.NamedTemporaryFile("w", delete=False, suffix=".json")
    f.write(content)
    f.close()
    return f.name


def test_defaults_only(monkeypatch):
    cfg = Config()
    # should have default keys
    assert cfg.get("redis_host") == "localhost"
    assert cfg["redis_port"] == 6379
    # __getitem__ should raise if key missing
    with pytest.raises(KeyError):
        _ = cfg["nonexistent"]


def test_load_from_file(monkeypatch):
    path = write_file(json.dumps({"redis_host": "foo", "llm_timeout": 20}))
    cfg = Config(config_path=path)
    assert cfg.get("redis_host") == "foo"
    assert cfg.get("llm_timeout") == 20
    # missing key still defaults
    assert cfg.get("download_timeout") == 5.0


def test_load_from_file_not_found(caplog):
    cfg = Config(config_path="/nonexistent/path.json")
    assert cfg.get("redis_host") == "localhost"
    assert "not found" in caplog.text


def test_load_from_file_invalid_json(caplog):
    path = write_file("{ not valid json }")
    cfg = Config(config_path=path)
    assert cfg.get("redis_host") == "localhost"
    assert "Invalid JSON" in caplog.text


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("CHIMERA_REDIS_HOST", "envhost")
    monkeypatch.setenv("CHIMERA_REDIS_PORT", "1234")
    monkeypatch.setenv("CHIMERA_LLM_TIMEOUT", "50")
    monkeypatch.setenv("CHIMERA_USE_LLM", "false")

    cfg = Config()
    assert cfg.get("redis_host") == "envhost"
    assert cfg.get("redis_port") == 1234
    assert cfg.get("llm_timeout") == 50
    assert cfg.get("use_llm") is False


def test_bad_env_value(monkeypatch, caplog):
    monkeypatch.setenv("CHIMERA_REDIS_PORT", "notanint")
    cfg = Config()
    assert cfg.get("redis_port") == 6379  # unchanged
    assert "Bad env value" in caplog.text


def test_repr_includes_data():
    cfg = Config()
    text = repr(cfg)
    assert text.startswith("Config(")
    assert "redis_host" in text
