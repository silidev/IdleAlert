"""Configuration persistence for IdleAlert."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "IdleAlert"
DEFAULT_CPU_MIN_PERCENT = 30.0
DEFAULT_DISK_MIN_PERCENT = 30.0
DEFAULT_DURATION_SECONDS = 60
DEFAULT_POLL_INTERVAL_MS = 1000


@dataclass(frozen=True)
class AlertConfig:
    """User-configurable thresholds and state for IdleAlert."""

    enabled: bool = True
    cpu_min_percent: float = DEFAULT_CPU_MIN_PERCENT
    disk_min_percent: float = DEFAULT_DISK_MIN_PERCENT
    duration_seconds: int = DEFAULT_DURATION_SECONDS
    poll_interval_ms: int = DEFAULT_POLL_INTERVAL_MS

    def to_dict(self) -> dict[str, object]:
        """Serialize configuration to JSON-compatible dictionary."""
        return {
            "enabled": self.enabled,
            "cpuMinPercent": self.cpu_min_percent,
            "diskMinPercent": self.disk_min_percent,
            "durationSeconds": self.duration_seconds,
            "pollIntervalMs": self.poll_interval_ms,
        }


def get_config_path(local_app_data: str | None = None) -> Path:
    """Return the path to config.json in %LOCALAPPDATA%\\IdleAlert."""
    base = local_app_data or os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME / "config.json"
    return Path.home() / "AppData" / "Local" / APP_NAME / "config.json"


def _clamp_percent(value: object, default: float) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return max(1.0, min(100.0, float(value)))
    return default


def _clamp_int(value: object, default: int, minimum: int, maximum: int) -> int:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return max(minimum, min(maximum, int(value)))
    return default


def parse_config(raw: object) -> AlertConfig:
    """Parse and validate raw JSON data into AlertConfig."""
    if not isinstance(raw, dict):
        return AlertConfig()
    enabled = raw.get("enabled")
    cpu_raw = raw.get("cpuMinPercent", raw.get("cpuMaxPercent"))
    disk_raw = raw.get("diskMinPercent", raw.get("diskMaxPercent"))
    return AlertConfig(
        enabled=enabled if isinstance(enabled, bool) else True,
        cpu_min_percent=_clamp_percent(cpu_raw, DEFAULT_CPU_MIN_PERCENT),
        disk_min_percent=_clamp_percent(disk_raw, DEFAULT_DISK_MIN_PERCENT),
        duration_seconds=_clamp_int(
            raw.get("durationSeconds"), DEFAULT_DURATION_SECONDS, 1, 86400
        ),
        poll_interval_ms=_clamp_int(
            raw.get("pollIntervalMs"), DEFAULT_POLL_INTERVAL_MS, 250, 60000
        ),
    )


def load_config(path: Path | None = None) -> AlertConfig:
    """Load configuration from disk, returning defaults if missing or invalid."""
    target = path or get_config_path()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AlertConfig()
    return parse_config(raw)


def save_config(config: AlertConfig, path: Path | None = None) -> Path:
    """Persist configuration atomically to disk and return the path."""
    target = path or get_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(config.to_dict(), indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(target)
    return target


def ensure_config_file(path: Path | None = None) -> Path:
    """Create config.json with default values if it does not yet exist."""
    target = path or get_config_path()
    if not target.exists():
        save_config(AlertConfig(), target)
    return target
