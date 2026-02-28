import os
import json
import logging

logger = logging.getLogger(__name__)


class Config:
    """Configuration loader supporting JSON config files and environment variable overrides."""

    DEFAULTS = {
        "redis_host": "localhost",
        "redis_port": 6379,
        "llm_api_url": "https://api.example.com/v1/parse",
        "llm_timeout": 10,
        "download_retries": 3,
        "download_timeout": 5.0,
        "use_llm": True,
        "xpath_rule": "//span[@class='price']/text()",
    }

    def __init__(self, config_path: str | None = None):
        self._data: dict = dict(self.DEFAULTS)
        if config_path:
            self._load_from_file(config_path)
        self._load_from_env()

    # ---- loading helpers -------------------------------------------------- #

    def _load_from_file(self, path: str):
        try:
            with open(path, "r", encoding="utf-8") as f:
                file_cfg = json.load(f)
            self._data.update(file_cfg)
            logger.info("Loaded config from %s", path)
        except FileNotFoundError:
            logger.warning("Config file %s not found, using defaults.", path)
        except json.JSONDecodeError as exc:
            logger.error("Invalid JSON in config file %s: %s", path, exc)

    def _load_from_env(self):
        """Override defaults with environment variables prefixed with CHIMERA_."""
        mapping = {
            "CHIMERA_REDIS_HOST": "redis_host",
            "CHIMERA_REDIS_PORT": ("redis_port", int),
            "CHIMERA_LLM_TIMEOUT": ("llm_timeout", int),
            "CHIMERA_USE_LLM": ("use_llm", lambda v: v.lower() in ("1", "true", "yes")),
        }
        for env_key, target in mapping.items():
            value = os.environ.get(env_key)
            if value is None:
                continue
            if isinstance(target, tuple):
                key, converter = target
                try:
                    self._data[key] = converter(value)
                except (ValueError, TypeError):
                    logger.warning("Bad env value for %s: %s", env_key, value)
            else:
                self._data[target] = value

    # ---- public API ------------------------------------------------------- #

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def __getitem__(self, key: str):
        return self._data[key]

    def __repr__(self):
        return f"Config({self._data!r})"
