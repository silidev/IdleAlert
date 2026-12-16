"""Console-less launcher for IdleAlert (run with pythonw.exe)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from idle_alert.oneshot import parse_cli_args, run_oneshot_fullscreen
from idle_alert.tray import IdleAlertTrayApp

if __name__ == "__main__":
    options = parse_cli_args(sys.argv[1:])
    if options.once_fullscreen:
        raise SystemExit(run_oneshot_fullscreen(options))
    raise SystemExit(IdleAlertTrayApp().run())
