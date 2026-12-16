"""Unit tests for IdleAlert one-shot fullscreen mode and CLI parsing."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from idle_alert.oneshot import OneShotOptions, parse_cli_args, run_oneshot_fullscreen


class _FakeSampler:
    def __init__(self, samples: list[tuple[float, float]]) -> None:
        self._samples = list(samples)
        self.closed = False

    def sample(self) -> tuple[float, float]:
        if self._samples:
            return self._samples.pop(0)
        return (1.0, 1.0)

    def close(self) -> None:
        self.closed = True


class OneShotTests(unittest.TestCase):
    def test_parse_cli_args_defaults(self) -> None:
        opts = parse_cli_args([])
        self.assertFalse(opts.once_fullscreen)
        self.assertEqual(opts.initial_delay_seconds, 0.0)
        self.assertIsNone(opts.abort_if_path)
        self.assertEqual(opts.sound_alias, r"C:\Windows\Media\Alarm07.wav")
        self.assertEqual(opts.user_idle_seconds, 30.0)

    def test_parse_cli_args_flags(self) -> None:
        opts = parse_cli_args([
            "--once-fullscreen",
            "--initial-delay", "10",
            "--abort-if-path", "L:\\",
            "--message", "Line 1\\nLine 2",
            "--sound-alias", "SystemHand",
        ])
        self.assertTrue(opts.once_fullscreen)
        self.assertEqual(opts.initial_delay_seconds, 10.0)
        self.assertEqual(opts.abort_if_path, "L:\\")
        self.assertEqual(opts.message, "Line 1\nLine 2")
        self.assertEqual(opts.sound_alias, "SystemHand")

    def test_oneshot_triggers_alert_even_when_config_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text(
                json.dumps({
                    "enabled": False,
                    "cpuMinPercent": 30.0,
                    "diskMinPercent": 30.0,
                    "durationSeconds": 2,
                    "pollIntervalMs": 1000,
                }),
                encoding="utf-8",
            )
            now = [0.0]
            sleeps: list[float] = []
            alerts: list[tuple[str, str]] = []

            def fake_sleep(sec: float) -> None:
                sleeps.append(sec)
                now[0] += sec

            sampler = _FakeSampler([(5.0, 5.0), (5.0, 5.0), (5.0, 5.0)])
            opts = OneShotOptions(
                once_fullscreen=True,
                initial_delay_seconds=2.0,
                message="Test Alert",
                sound_alias="SystemExclamation",
            )
            rc = run_oneshot_fullscreen(
                opts,
                sampler=sampler,
                config_path=cfg_path,
                sleep_fn=fake_sleep,
                monotonic_fn=lambda: now[0],
                alert_fn=lambda msg, snd: alerts.append((msg, snd)),
                abort_check_fn=lambda _: False,
                user_idle_fn=lambda: 35.0,
            )
            self.assertEqual(rc, 0)
            self.assertEqual(alerts, [("Test Alert", "SystemExclamation")])
            self.assertGreaterEqual(sum(sleeps), 4.0)

    def test_oneshot_aborts_when_abort_path_appears(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text(
                json.dumps({"durationSeconds": 60, "pollIntervalMs": 1000}),
                encoding="utf-8",
            )
            now = [0.0]
            alerts: list[tuple[str, str]] = []
            checks = [0]

            def fake_abort(_: str | None) -> bool:
                checks[0] += 1
                return checks[0] >= 3

            sampler = _FakeSampler([(5.0, 5.0)] * 10)
            opts = OneShotOptions(once_fullscreen=True, abort_if_path="L:\\")
            rc = run_oneshot_fullscreen(
                opts,
                sampler=sampler,
                config_path=cfg_path,
                sleep_fn=lambda s: now.__setitem__(0, now[0] + s),
                monotonic_fn=lambda: now[0],
                alert_fn=lambda msg, snd: alerts.append((msg, snd)),
                abort_check_fn=fake_abort,
            )
            self.assertEqual(rc, 0)
            self.assertEqual(alerts, [])

    def test_oneshot_waits_for_user_inactivity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text(
                json.dumps({"durationSeconds": 1, "pollIntervalMs": 1000}),
                encoding="utf-8",
            )
            now = [0.0]
            user_idle_values = [5.0, 10.0, 29.0, 31.0]
            alerts: list[tuple[str, str]] = []

            def fake_user_idle() -> float:
                if user_idle_values:
                    return user_idle_values.pop(0)
                return 31.0

            sampler = _FakeSampler([(5.0, 5.0)] * 10)
            opts = OneShotOptions(
                once_fullscreen=True,
                user_idle_seconds=30.0,
                message="Idle!",
            )
            rc = run_oneshot_fullscreen(
                opts,
                sampler=sampler,
                config_path=cfg_path,
                sleep_fn=lambda s: now.__setitem__(0, now[0] + s),
                monotonic_fn=lambda: now[0],
                alert_fn=lambda msg, snd: alerts.append((msg, snd)),
                abort_check_fn=lambda _: False,
                user_idle_fn=fake_user_idle,
            )
            self.assertEqual(rc, 0)
            self.assertEqual(alerts, [("Idle!", r"C:\Windows\Media\Alarm07.wav")])
            self.assertEqual(user_idle_values, [])


if __name__ == "__main__":
    unittest.main()
