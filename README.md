# IdleAlert

## Motivation

Wenn im Hintergrund ein langer Download, ein Backup oder ein Build läuft, möchte man benachrichtigt werden, sobald der Rechner wieder wirklich ruhig ist — ohne ständig auf den Task-Manager schauen zu müssen. IdleAlert sitzt unauffällig im Windows-System-Tray und sendet eine Windows-Benachrichtigung, sobald sowohl CPU- als auch Datenträger-Auslastung (alle physischen Laufwerke) ununterbrochen länger als eine konfigurierbare Zeitspanne unter dem Schwellwert liegen.

## In Testing

- **Warnroter Vollbild-One-Shot-Alert (Boot vor VeraCrypt & nach `afterDecryption.ps1`):**
  - Läuft `L:`-unabhängig aus `C:\progs\IdleAlert` (`scripts/deploy-to-c.ps1` nach Code-Änderungen ausführen).
  - Spielt beim Erreichen des Idle-Zustands (erst nach mind. 30 s ohne Maus-/Tastatureingabe) `Alarm07.wav` und öffnet ein warnrotes Vollbild-Fenster (schließt per Mausklick oder `Esc`/`Enter`/`Space`).
  - Phase 1 (`Startup\IdleAlert-PreVeraCrypt.lnk`) bricht automatisch ab, falls `L:\` vorher entschlüsselt wird.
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
