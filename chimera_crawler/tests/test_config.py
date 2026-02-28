import pytest
import json
import os
import tempfile
from app.config import Config


class TestConfigDefaults:
    """Test Config initialization with default values."""

    def test_config_defaults(self):
        """Config should initialize with default values when no config_path is provided."""
        config = Config()
        assert config.get("redis_host") == "localhost"
        assert config.get("redis_port") == 6379
        assert config.get("llm_api_url") == "https://api.example.com/v1/parse"
        assert config.get("llm_timeout") == 10
        assert config.get("download_retries") == 3
        assert config.get("download_timeout") == 5.0
        assert config.get("use_llm") is True
        assert config.get("xpath_rule") == "//span[@class='price']/text()"

    def test_config_get_nonexistent_key_with_default(self):
        """Config.get should return default for nonexistent keys."""
        config = Config()
        assert config.get("nonexistent", "default_value") == "default_value"
        assert config.get("nonexistent") is None


class TestConfigFileLoading:
    """Test Config file loading functionality."""

    def test_config_load_from_valid_file(self):
        """Config should load from valid JSON file and override defaults."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({
                "redis_host": "redis.example.com",
                "redis_port": 6380,
                "llm_timeout": 20,
            }, f)
            f.flush()
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            assert config.get("redis_host") == "redis.example.com"
            assert config.get("redis_port") == 6380
            assert config.get("llm_timeout") == 20
            # Defaults should still be present
            assert config.get("use_llm") is True
        finally:
            os.unlink(temp_path)

    def test_config_load_from_nonexistent_file(self):
        """Config should use defaults when config file doesn't exist."""
        config = Config(config_path="/nonexistent/path/config.json")
        assert config.get("redis_host") == "localhost"
        assert config.get("redis_port") == 6379

    def test_config_load_invalid_json(self):
        """Config should handle invalid JSON gracefully and use defaults."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{invalid json content}")
            f.flush()
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            # Should fall back to defaults
            assert config.get("redis_host") == "localhost"
        finally:
            os.unlink(temp_path)

    def test_config_partial_file_override(self):
        """Config should merge file config with defaults."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"redis_host": "custom.host"}, f)
            f.flush()
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            assert config.get("redis_host") == "custom.host"
            # Other defaults should remain
            assert config.get("redis_port") == 6379
            assert config.get("use_llm") is True
        finally:
            os.unlink(temp_path)


class TestConfigEnvironmentVariables:
    """Test Config environment variable overrides."""

    def test_config_env_override_string(self):
        """Config should override string values from environment variables."""
        os.environ["CHIMERA_REDIS_HOST"] = "env.redis.com"
        try:
            config = Config()
            assert config.get("redis_host") == "env.redis.com"
        finally:
            del os.environ["CHIMERA_REDIS_HOST"]

    def test_config_env_override_int(self):
        """Config should override int values from environment variables."""
        os.environ["CHIMERA_REDIS_PORT"] = "7000"
        try:
            config = Config()
            assert config.get("redis_port") == 7000
        finally:
            del os.environ["CHIMERA_REDIS_PORT"]

    def test_config_env_override_bool_true_variants(self):
        """Config should recognize various true values for boolean env vars."""
        for true_val in ["1", "true", "True", "yes", "YES"]:
            os.environ["CHIMERA_USE_LLM"] = true_val
            try:
                config = Config()
                assert config.get("use_llm") is True
            finally:
                del os.environ["CHIMERA_USE_LLM"]

    def test_config_env_override_bool_false_variants(self):
        """Config should recognize false values for boolean env vars."""
        for false_val in ["0", "false", "False", "no", "NO"]:
            os.environ["CHIMERA_USE_LLM"] = false_val
            try:
                config = Config()
                assert config.get("use_llm") is False
            finally:
                del os.environ["CHIMERA_USE_LLM"]

    def test_config_env_override_int_timeout(self):
        """Config should override int timeout from environment variables."""
        os.environ["CHIMERA_LLM_TIMEOUT"] = "30"
        try:
            config = Config()
            assert config.get("llm_timeout") == 30
        finally:
            del os.environ["CHIMERA_LLM_TIMEOUT"]

    def test_config_env_invalid_int(self):
        """Config should handle invalid int values gracefully."""
        os.environ["CHIMERA_REDIS_PORT"] = "not_a_number"
        try:
            config = Config()
            # Should use default since conversion failed
            assert config.get("redis_port") == 6379
        finally:
            del os.environ["CHIMERA_REDIS_PORT"]

    def test_config_env_multiple_overrides(self):
        """Config should handle multiple environment variable overrides."""
        os.environ["CHIMERA_REDIS_HOST"] = "env.host"
        os.environ["CHIMERA_REDIS_PORT"] = "8000"
        os.environ["CHIMERA_LLM_TIMEOUT"] = "15"
        try:
            config = Config()
            assert config.get("redis_host") == "env.host"
            assert config.get("redis_port") == 8000
            assert config.get("llm_timeout") == 15
        finally:
            del os.environ["CHIMERA_REDIS_HOST"]
            del os.environ["CHIMERA_REDIS_PORT"]
            del os.environ["CHIMERA_LLM_TIMEOUT"]

    def test_config_env_missing_vars_use_defaults(self):
        """Config should use defaults when env vars are not set."""
        # Ensure env vars don't exist
        for key in ["CHIMERA_REDIS_HOST", "CHIMERA_REDIS_PORT", "CHIMERA_LLM_TIMEOUT", "CHIMERA_USE_LLM"]:
            os.environ.pop(key, None)

        config = Config()
        assert config.get("redis_host") == "localhost"
        assert config.get("redis_port") == 6379
        assert config.get("llm_timeout") == 10


class TestConfigPriority:
    """Test Config priority: defaults < file < environment."""

    def test_config_priority_file_over_defaults(self):
        """File config should override defaults."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"redis_port": 9999}, f)
            f.flush()
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            assert config.get("redis_port") == 9999
        finally:
            os.unlink(temp_path)

    def test_config_priority_env_over_file(self):
        """Environment variables should override file config."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"redis_port": 9999}, f)
            f.flush()
            temp_path = f.name

        os.environ["CHIMERA_REDIS_PORT"] = "7777"
        try:
            config = Config(config_path=temp_path)
            assert config.get("redis_port") == 7777
        finally:
            del os.environ["CHIMERA_REDIS_PORT"]
            os.unlink(temp_path)

    def test_config_priority_env_over_defaults(self):
        """Environment variables should override defaults."""
        os.environ["CHIMERA_REDIS_HOST"] = "env.host"
        try:
            config = Config()
            assert config.get("redis_host") == "env.host"
        finally:
            del os.environ["CHIMERA_REDIS_HOST"]


class TestConfigAccessMethods:
    """Test different ways to access config values."""

    def test_config_getitem(self):
        """Config should support dict-like access via __getitem__."""
        config = Config()
        assert config["redis_host"] == "localhost"
        assert config["redis_port"] == 6379

    def test_config_getitem_nonexistent_raises(self):
        """Config.__getitem__ should raise KeyError for missing keys."""
        config = Config()
        with pytest.raises(KeyError):
            _ = config["nonexistent"]

    def test_config_repr(self):
        """Config should have a useful repr."""
        config = Config()
        repr_str = repr(config)
        assert "Config" in repr_str
        assert "localhost" in repr_str


class TestConfigIntegration:
    """Integration tests for Config."""

    def test_config_file_and_env_together(self):
        """Config should properly merge file and environment overrides."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({
                "redis_host": "file.host",
                "redis_port": 5555,
                "llm_timeout": 25,
            }, f)
            f.flush()
            temp_path = f.name

        os.environ["CHIMERA_REDIS_HOST"] = "env.host"
        try:
            config = Config(config_path=temp_path)
            # Env overrides file
            assert config.get("redis_host") == "env.host"
            # File overrides defaults
            assert config.get("redis_port") == 5555
            assert config.get("llm_timeout") == 25
            # Defaults for unspecified
            assert config.get("use_llm") is True
        finally:
            del os.environ["CHIMERA_REDIS_HOST"]
            os.unlink(temp_path)

    def test_config_empty_file(self):
        """Config should handle empty JSON files gracefully."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({}, f)
            f.flush()
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            # Should use all defaults
            assert config.get("redis_host") == "localhost"
            assert config.get("redis_port") == 6379
        finally:
            os.unlink(temp_path)
