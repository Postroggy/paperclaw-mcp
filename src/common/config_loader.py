"""公共配置加载模块 - 环境变量解析和加载"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final

_LOADED_ENV_FILES: set[Path] = set()


def _strip_quotes(value: str) -> str:
    """移除字符串两端的引号"""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def load_env_file(
    env_path: str | os.PathLike[str] = ".env", *, override: bool = False
) -> None:
    """
    Minimal .env loader (dotenv-compatible enough for this project).
    - Supports KEY=VALUE and KEY = "VALUE" (spaces around '=').
    - Ignores blank lines and comments starting with '#'.
    """
    path = Path(env_path)
    if not path.exists():
        return
    if not override and path in _LOADED_ENV_FILES:
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = _strip_quotes(value.strip())
        if not key:
            continue
        if not override and key in os.environ:
            continue
        os.environ[key] = value
    _LOADED_ENV_FILES.add(path)


def env_bool(key: str, default: bool) -> bool:
    """从环境变量读取布尔值"""
    raw = os.getenv(key)
    if raw is None:
        return default
    val = raw.strip().lower()
    if val in {"1", "true", "yes", "y", "on"}:
        return True
    if val in {"0", "false", "no", "n", "off"}:
        return False
    return default


def env_int(key: str, default: int) -> int:
    """从环境变量读取整数值"""
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def env_float(key: str, default: float) -> float:
    """从环境变量读取浮点数值"""
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return float(str(raw).strip())
    except ValueError:
        return default


def maybe_env_int(key: str) -> int | None:
    """从环境变量读取可选整数值"""
    raw = os.getenv(key)
    if raw is None:
        return None
    try:
        return int(str(raw).strip())
    except ValueError:
        return None


__all__ = [
    "load_env_file",
    "env_bool",
    "env_int",
    "env_float",
    "maybe_env_int",
]
