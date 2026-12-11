from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.utils.yaml_io import project_path, write_yaml


def timestamp_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S_%f")


def save_case_output(case_name: str, payload: dict[str, Any]) -> Path:
    safe_name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in case_name)
    path = Path("outputs") / f"{timestamp_id()}_{safe_name}.yaml"
    return write_yaml(path, payload)


def save_case_outputs(case_name: str, payloads: dict[str, Any]) -> Path:
    case_dir = create_case_output_dir(case_name)
    for name, payload in payloads.items():
        write_yaml(case_dir / f"{_safe_name(name)}.yaml", payload)
    return case_dir


def create_case_output_dir(case_name: str) -> Path:
    case_dir = project_path("outputs") / f"{timestamp_id()}_{_safe_name(case_name)}"
    case_dir.mkdir(parents=True, exist_ok=True)
    return case_dir


def _safe_name(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in value)


def clear_runtime_dirs() -> None:
    for folder in (project_path("outputs"), project_path("reports/allure-results")):
        if not folder.exists():
            continue
        for item in folder.rglob("*"):
            if item.is_file():
                item.unlink()
        for item in sorted(folder.rglob("*"), reverse=True):
            if item.is_dir():
                item.rmdir()
