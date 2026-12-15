"""Console-less launcher for IdleAlert (run with pythonw.exe)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from idle_alert.tray import IdleAlertTrayApp

if __name__ == "__main__":
    raise SystemExit(IdleAlertTrayApp().run())
