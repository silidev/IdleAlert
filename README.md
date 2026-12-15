# IdleAlert

## Motivation

Wenn im Hintergrund ein langer Download, ein Backup oder ein Build läuft, möchte man benachrichtigt werden, sobald der Rechner wieder wirklich ruhig ist — ohne ständig auf den Task-Manager schauen zu müssen. IdleAlert sitzt unauffällig im Windows-System-Tray und sendet eine Windows-Benachrichtigung, sobald sowohl CPU- als auch Datenträger-Auslastung (alle physischen Laufwerke) ununterbrochen länger als eine konfigurierbare Zeitspanne unter dem Schwellwert liegen.

## In Testing

- **Starten (ohne Konsole):** `pythonw.exe run.pyw`
- **Tray-Steuerung:**
  - **Linksklick** auf das Tray-Icon aktiviert/deaktiviert die Überwachung.
  - **Rechtsklick** öffnet das Menü mit aktuellem Live-Status, Umschalter, dem Pfad zur `config.json`, einem Button zum direkten Öffnen im Standard-Editor sowie „Beenden“.
- **Konfiguration (`%LOCALAPPDATA%\IdleAlert\config.json`):** Wird beim ersten Start automatisch angelegt und bei Änderungen automatisch neu geladen:
  - `enabled`: `true` / `false`
  - `cpuMaxPercent`: Standard `30.0`
  - `diskMaxPercent`: Standard `30.0`
  - `durationSeconds`: Standard `60`
  - `pollIntervalMs`: Standard `1000`
