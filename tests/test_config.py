"""Tests for idle_alert.config."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from idle_alert.config import (
    AlertConfig,
    ensure_config_file,
    get_config_path,
    load_config,
    parse_config,
    save_config,
)


class ConfigTests(unittest.TestCase):
    def test_defaults_when_file_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(Path(tmp) / "missing.json")
            self.assertEqual(cfg, AlertConfig())

    def test_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "IdleAlert" / "config.json"
            original = AlertConfig(
                enabled=False,
                cpu_min_percent=25.0,
                disk_min_percent=15.0,
                duration_seconds=90,
                poll_interval_ms=2000,
            )
            save_config(original, path)
            loaded = load_config(path)
            self.assertEqual(loaded, original)

    def test_ensure_config_file_creates_defaults_only_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            created = ensure_config_file(path)
            self.assertEqual(created, path)
            self.assertTrue(path.exists())
            custom = AlertConfig(cpu_min_percent=40.0)
            save_config(custom, path)
            ensure_config_file(path)
            self.assertEqual(load_config(path).cpu_min_percent, 40.0)

    def test_parse_clamps_invalid_values(self) -> None:
        cfg = parse_config({
            "enabled": "yes",
            "cpuMinPercent": 250,
            "diskMinPercent": -5,
            "durationSeconds": 0,
            "pollIntervalMs": 10,
        })
        self.assertEqual(cfg.enabled, True)
        self.assertEqual(cfg.cpu_min_percent, 100.0)
        self.assertEqual(cfg.disk_min_percent, 1.0)
        self.assertEqual(cfg.duration_seconds, 1)
        self.assertEqual(cfg.poll_interval_ms, 250)

    def test_parse_supports_legacy_max_keys(self) -> None:
        cfg = parse_config({"cpuMaxPercent": 22, "diskMaxPercent": 18})
        self.assertEqual(cfg.cpu_min_percent, 22.0)
        self.assertEqual(cfg.disk_min_percent, 18.0)

    def test_get_config_path_uses_local_app_data(self) -> None:
        path = get_config_path(r"C:\Temp\LocalApp")
        self.assertEqual(path, Path(r"C:\Temp\LocalApp\IdleAlert\config.json"))

    def test_invalid_json_returns_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{broken json", encoding="utf-8")
            self.assertEqual(load_config(path), AlertConfig())
            data = json.loads(json.dumps(AlertConfig().to_dict()))
            self.assertEqual(data["durationSeconds"], 60)


if __name__ == "__main__":
    unittest.main()
