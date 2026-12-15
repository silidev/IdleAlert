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
- `run.pyw`: Console-less launcher (`pythonw.exe`).

## Testing

```powershell
python -m unittest discover -s tests -v
```
