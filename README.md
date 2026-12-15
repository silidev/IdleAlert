# IdleAlert

## Motivation

Wenn im Hintergrund ein langer Download, ein Backup oder ein Build läuft, möchte man benachrichtigt werden, sobald der Rechner wieder wirklich ruhig ist — ohne ständig auf den Task-Manager schauen zu müssen. IdleAlert sitzt unauffällig im Windows-System-Tray und sendet eine Windows-Benachrichtigung, sobald sowohl CPU- als auch Datenträger-Auslastung (alle physischen Laufwerke) ununterbrochen länger als eine konfigurierbare Zeitspanne unter dem Schwellwert liegen.

## In Testing

- **Starten (ohne Konsole):** `pythonw.exe run.pyw`
- **Tray-Steuerung:**
  - **Linksklick** auf das Tray-Icon aktiviert/deaktiviert die Überwachung.
  - **Rechtsklick** öffnet das Menü mit aktuellem Live-Status, Umschalter, dem Pfad zur `config.json`, Buttons zum Öffnen im Standard-Editor und zum sofortigen Neuladen sowie „Beenden“.
- **Konfiguration (`%LOCALAPPDATA%\IdleAlert\config.json`):** Wird beim ersten Start automatisch angelegt und bei Änderungen (oder über „Config neu laden“) eingelesen:
  - `enabled`: `true` / `false`
  - `cpuMinPercent`: Standard `30.0`
  - `diskMinPercent`: Standard `30.0`
  - `durationSeconds`: Standard `60`
  - `pollIntervalMs`: Standard `1000`
