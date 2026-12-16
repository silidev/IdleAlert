"""One-shot fullscreen idle alert runner and CLI argument parser."""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Sequence

from .config import AlertConfig, ensure_config_file, load_config
from .fullscreen_alert import (
    DEFAULT_ALERT_MESSAGE,
    DEFAULT_SOUND_ALIAS,
    show_fullscreen_alert,
)
from .metrics import SystemMetricsSampler
from .monitor import IdleMonitor
from .win32_api import get_user_idle_seconds


@dataclass(frozen=True)
class OneShotOptions:
    """CLI options for IdleAlert."""

    once_fullscreen: bool = False
    initial_delay_seconds: float = 0.0
    abort_if_path: str | None = None
    message: str = DEFAULT_ALERT_MESSAGE
    sound_alias: str = DEFAULT_SOUND_ALIAS
    user_idle_seconds: float = 30.0


def parse_cli_args(argv: Sequence[str] | None = None) -> OneShotOptions:
    """Parse command-line flags for IdleAlert."""
    parser = argparse.ArgumentParser(prog="idle_alert", add_help=True)
    parser.add_argument(
        "--once-fullscreen",
        action="store_true",
        help="Wait once for idle state, play sound, and show click-to-close red alert.",
    )
    parser.add_argument(
        "--initial-delay",
        type=float,
        default=0.0,
        help="Seconds to wait before starting idle measurement.",
    )
    parser.add_argument(
        "--abort-if-path",
        type=str,
        default=None,
        help="Exit silently without alerting if this path becomes available.",
    )
    parser.add_argument(
        "--message",
        type=str,
        default=DEFAULT_ALERT_MESSAGE,
        help="Message text displayed on the fullscreen alert.",
    )
    parser.add_argument(
        "--sound-alias",
        type=str,
        default=DEFAULT_SOUND_ALIAS,
        help="Windows sound alias to play when alerting.",
    )
    parser.add_argument(
        "--user-idle-seconds",
        type=float,
        default=30.0,
        help="Minimum seconds without mouse/keyboard input before alerting.",
    )
    ns = parser.parse_args(list(argv) if argv is not None else None)
    return OneShotOptions(
        once_fullscreen=bool(ns.once_fullscreen),
        initial_delay_seconds=max(0.0, float(ns.initial_delay)),
        abort_if_path=ns.abort_if_path,
        message=str(ns.message).replace("\\n", "\n"),
        sound_alias=str(ns.sound_alias),
        user_idle_seconds=max(0.0, float(ns.user_idle_seconds)),
    )


def should_abort_for_path(abort_if_path: str | None) -> bool:
    """Return True when the configured abort path exists."""
    if not abort_if_path:
        return False
    try:
        return os.path.exists(abort_if_path)
    except OSError:
        return False


def run_oneshot_fullscreen(
    options: OneShotOptions,
    *,
    sampler: SystemMetricsSampler | None = None,
    config_path: Path | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
    alert_fn: Callable[[str, str], None] = show_fullscreen_alert,
    abort_check_fn: Callable[[str | None], bool] = should_abort_for_path,
    user_idle_fn: Callable[[], float] = get_user_idle_seconds,
) -> int:
    """Wait until system is idle (or abort path appears), then show fullscreen alert."""
    if abort_check_fn(options.abort_if_path):
        return 0

    remaining_delay = options.initial_delay_seconds
    while remaining_delay > 0:
        step = min(1.0, remaining_delay)
        sleep_fn(step)
        remaining_delay -= step
        if abort_check_fn(options.abort_if_path):
            return 0

    cfg_path = ensure_config_file(config_path)
    cfg: AlertConfig = replace(load_config(cfg_path), enabled=True)
    poll_seconds = max(0.25, cfg.poll_interval_ms / 1000.0)
    monitor = IdleMonitor()
    own_sampler = sampler is None
    active_sampler = sampler or SystemMetricsSampler()

    try:
        while True:
            if abort_check_fn(options.abort_if_path):
                return 0
            cpu_pct, disk_pct = active_sampler.sample()
            status = monitor.update(cpu_pct, disk_pct, monotonic_fn(), cfg)
            if status.notified and user_idle_fn() >= options.user_idle_seconds:
                break
            sleep_fn(poll_seconds)
    finally:
        if own_sampler:
            active_sampler.close()

    alert_fn(options.message, options.sound_alias)
    return 0
