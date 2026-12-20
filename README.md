# IdleAlert

## Motivation
When a long download, backup, or build is running in the background, you want to know as soon as the machine is genuinely idle again—without constantly watching Task Manager. **IdleAlert** sits quietly in the Windows system tray and notifies you once both CPU and disk utilization (across all physical drives) stay continuously below configurable thresholds for a set duration.

## Usage
- **Start (no console):**
  ```powershell
  pythonw.exe run.pyw
  ```
- **System Tray:**
  - **Left-click:** Toggles monitoring on or off.
  - **Right-click:** Opens the menu with live status, pause/resume toggle, path to `config.json`, buttons to open or reload the config, and Exit.
- **Configuration (`%LOCALAPPDATA%\IdleAlert\config.json`):** Created automatically on first run:
  - `enabled`: `true` / `false`
  - `cpuMinPercent`: default `30.0`
  - `diskMinPercent`: default `30.0`
  - `durationSeconds`: default `60`
  - `pollIntervalMs`: default `1000`
- **Optional One-Shot Fullscreen Alert:**
  - Plays `Alarm07.wav` and opens a red fullscreen alert once the system stays idle (after at least 30 seconds without mouse/keyboard input). Close with a mouse click, `Esc`, `Enter`, or `Space`.
  - Supports `--abort-if-path <path>` to cancel automatically if a path (e.g., an encrypted drive) becomes available first.
  - Use `scripts/deploy-to-c.ps1` to mirror the runtime files into `C:\progs\IdleAlert` for standalone boot use.

## Tested On
- Windows 10 Pro (64-bit)
- Python 3.11

## More Tools
- Web catalog: [silidev.github.io](https://silidev.github.io/)
