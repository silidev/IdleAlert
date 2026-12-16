# AGENTS.md — IdleAlert (`IDA`)

- **Project code:** `IDA`
- **Git layout:** Split repo (`D:/helge/git-repos/IdleAlert.git` via `.git` pointer on `L:`).

## Architecture

Dependency-free Python 3.11+ Windows system tray application (`ctypes` + `pdh.dll`):

- `idle_alert/config.py`: Persists `AlertConfig` (`enabled`, `cpuMinPercent`, `diskMinPercent`, `durationSeconds`, `pollIntervalMs`; legacy `cpuMaxPercent`/`diskMaxPercent` accepted as fallback) in `%LOCALAPPDATA%\IdleAlert\config.json` (auto-created on first run, hot-reloaded on mtime change or via menu).
- `idle_alert/metrics.py`: Locale-independent CPU (`GetSystemTimes`) and PhysicalDisk `_Total` active % (`PdhAddEnglishCounterW` on `\PhysicalDisk(_Total)\% Idle Time`) samplers.
- `idle_alert/monitor.py`: Pure `IdleMonitor` edge-triggered state machine (notifies once after continuous below-threshold duration; resets when CPU or Disk IO exceeds threshold or when disabled).
- `idle_alert/icons.py`: In-memory 16x16 ARGB `HICON` generator (`active`, `idle_notified`, `disabled`).
- `idle_alert/win32_api.py` & `idle_alert/tray.py`: Hidden Win32 message window (`Shell_NotifyIconW` with `NIF_GUID` and `NIF_INFO` toast notifications, `TaskbarCreated` recovery, `Local\IdleAlert_TrayMutex` single-instance lock, `NotifyIconSettings\IsPromoted`).
- `idle_alert/fullscreen_alert.py` & `idle_alert/oneshot.py`: One-shot CLI mode (`--once-fullscreen`, `--initial-delay`, `--abort-if-path`, `--message`, `--sound-alias`, `--user-idle-seconds` default `30.0` via `GetLastInputInfo`) playing `C:\Windows\Media\Alarm07.wav` and showing a click-to-close warning-red fullscreen Win32 window across the virtual screen.
- `scripts/deploy-to-c.ps1`: Mirrors runtime (`idle_alert/`, `run.pyw`) to `C:\progs\IdleAlert` so pre-VeraCrypt boot alerts (`Startup\IdleAlert-PreVeraCrypt.lnk` with `--abort-if-path L:\`) and `afterDecryption.ps1` work without `L:\` dependencies; both `C:\progs\IdleAlert` and `%LOCALAPPDATA%\IdleAlert` are backed up by `pc2dbxBak1`.
- `run.pyw`: Console-less launcher (`pythonw.exe`).

## Restarting the Tray Process

After any code changes, always stop the running `IdleAlert` `pythonw.exe` instance and relaunch it visibly on `WinSta0\Default` (so the user can test immediately without manual restart):

1. Stop existing instance:
   `Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like '*IdleAlert*run.pyw*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }`
2. Relaunch visibly via `start-visible.ps1 -NoConsole -Wait` with `IsDaemon: true`:
   `pwsh -NoProfile -File "L:\Dropbox\Prog\antigravity\antigravity-GUI-viewer\scripts\start-visible.ps1" -NoConsole -Wait pythonw.exe "L:\Dropbox\Prog\antigravity\IdleAlert\run.pyw"`

## Testing

```powershell
python -m unittest discover -s tests -v
```
