from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Any

import yaml


def _project_root() -> Path:
    """Return the editable project root.

    Development:
        Use the repository/project directory.

    PyInstaller exe:
        Use the directory where the exe is located, so external folders like
        data/, reports/ and outputs/ stay editable and are not embedded.
    """
    env_root = os.environ.get("API_PROJECT_ROOT")
    if env_root:
        return Path(env_root).resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


ROOT_DIR = _project_root()


def project_path(path: str | Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else ROOT_DIR / path


def read_yaml(path: str | Path) -> Any:
    target = project_path(path)
    with target.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}
    if target.resolve() == project_path("data/config.yaml").resolve():
        normalized = normalize_config(data)
        return resolve_env_variables(normalized, normalized)
    config = _read_config_raw()
    return resolve_env_variables(data, config)


def _read_config_raw() -> dict[str, Any]:
    config_path = project_path("data/config.yaml")
    if not config_path.exists():
        return {}
    with config_path.open("r", encoding="utf-8") as file:
        return normalize_config(yaml.safe_load(file) or {})


def normalize_config(config: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(config)
    mqtt = dict(normalized.get("mqtt", {}) or {})
    environments = mqtt.get("environments") or {}
    active_env = mqtt.get("active_env")
    if active_env and isinstance(environments, dict):
        env_config = environments.get(active_env)
        if not isinstance(env_config, dict):
            raise ValueError(f"data/config.yaml mqtt.active_env={active_env!r} 未在 mqtt.environments 中配置")
        merged_mqtt = {key: value for key, value in mqtt.items() if key not in {"environments"}}
        merged_mqtt.update(env_config)
        merged_mqtt["environments"] = environments
        normalized["mqtt"] = merged_mqtt
    http = dict(normalized.get("http", {}) or {})
    base_urls = http.get("base_urls") or {}
    if active_env and isinstance(base_urls, dict):
        base_url = base_urls.get(active_env)
        if base_url:
            http["base_url"] = str(base_url)
    tenant_ids = http.get("tenant_ids") or {}
    if active_env and "tenant_id" not in http and isinstance(tenant_ids, dict):
        tenant_id = tenant_ids.get(active_env)
        if tenant_id is not None:
            http["tenant_id"] = str(tenant_id)
    normalized["http"] = http
    return normalized


def resolve_env_variables(data: Any, config: dict[str, Any] | None = None) -> Any:
    config = normalize_config(config or _read_config_raw())
    env = {
        "http": config.get("http", {}),
        "mqtt": config.get("mqtt", {}),
        "paths": config.get("paths", {}),
        "test_users": config.get("test_users", {}),
    }
    shortcuts = {
        "self_user_id": env["test_users"].get("self_user_id"),
        "friend_user_id": env["test_users"].get("friend_user_id"),
    }

    def get_env_value(path: str, default: Any) -> Any:
        current: Any = env
        for part in path.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default
        return current

    def resolve(value: Any) -> Any:
        if isinstance(value, str) and re.fullmatch(r"\$\{ENV\.[^{}]+\}", value):
            resolved = get_env_value(value[6:-1], value)
            return value if resolved == value else resolve(resolved)
        if isinstance(value, str) and "${ENV." in value:
            def replace(match: re.Match[str]) -> str:
                resolved = get_env_value(match.group(1), match.group(0))
                return str(resolved)

            return re.sub(r"\$\{ENV\.([^{}]+)\}", replace, value)
        if isinstance(value, str) and value in {f"${key}" for key in shortcuts}:
            key = value[1:]
            return shortcuts.get(key) or value
        if isinstance(value, str) and "$" in value:
            def replace_short(match: re.Match[str]) -> str:
                key = match.group(1)
                return str(shortcuts.get(key) or match.group(0))

            return re.sub(r"\$(self_user_id|friend_user_id)\b", replace_short, value)
        if isinstance(value, dict):
            return {key: resolve(child) for key, child in value.items()}
        if isinstance(value, list):
            return [resolve(child) for child in value]
        return value

    return resolve(data)


def write_yaml(path: str | Path, data: Any) -> Path:
    target = project_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as file:
        yaml.safe_dump(data, file, allow_unicode=True, sort_keys=False)
    return target
