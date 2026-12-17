# Changelog

## 3.0.7

- Protokolle: mehrere Empfänger in „An“ mit `,` oder `;` (inkl. Prüfung ungültiger Adressen)

## 3.0.6

- Protokolle: Dropdown zur Protokoll-Auswahl beim Mail-Versand, klare Meldung wenn Versand nicht möglich ist
- Protokoll-Liste: Doppelklick öffnet das PDF
- SMTP: Port 465 mit STARTTLS wird automatisch als SSL behandelt; Absender muss eine E-Mail-Adresse sein
- Mail-Header Date/Message-ID für bessere Zustellbarkeit

## 3.0.5

- Protokolle: eingebauter SMTP-Versand der PDF-Protokolle (StartTLS/SSL), Auslöser bei Erfolg/Warnung/Fehler, Betreff-Platzhalter
- Testmail und manueller Versand für ausgewählte Protokolle aus dem Protokolle-Tab

## 3.0.4

- Übersicht: überflüssiger Untertitel entfernt
- Sicherung: Exclude-Liste im gleichen Treeview-Stil wie Quellen und Ziele

## 3.0.3

- Sicherung: Ziel-Buttons liegen über der Liste und werden nicht mehr vom Live-Log überdeckt (PanedWindow)

## 3.0.2

- Lokal: Repo-Ordner und Backup-Ziel werden automatisch synchron gehalten (kein manueller Pfad-Mismatch mehr)
- Init auf belegtem Mount-Root weicht automatisch auf einen Unterordner aus
- Profil umbenennen aktualisiert jetzt auch Account- und Ziel-Namen („Bearbeiten“)

## 3.0.1

- Packaging-Release: gleiche stabile 3.0-Funktionalität als GitHub-`.deb`, damit lokale 3.0.0-Installationen das Update sehen
- CI: `polkitd`/`pkexec` statt entferntem `policykit-1` auf Ubuntu-26.04-Runnern

## 3.0.0

- Stabiler Release der 3.0-Linie (Root-Dienst, polkit, Mehrziel-Backups)
- Helles UI mit klarer Status-Ampel: laufend blau, Warnung gelb, Fehler rot
- Warnungen mit Dateipfaden: auf die Exclude-Liste setzen oder akzeptieren (Ampel dann grün)
- Tray bleibt sichtbar beim Stilwechsel und wird blau, solange ein Backup läuft
- Canary-Prüfung bei Pfaden unter `/` (keine doppelte Archivierung)
- Wartung (Prune/Check/Compact) wird übersprungen, wenn kein Create erfolgreich war

## 3.0.0-rc5

- Fix: falsche Tray-Meldung „bitte installieren“ (Gtk.main_level-Check im falschen Thread)

## 3.0.0-rc4

- Backup-Ziele: USB (UUID), SMB/CIFS und NFS mit Auto-Mount durch den Systemdienst
- Konten-Dialog mit Datenträger-Auswahl; Credentials root-only unter `/etc/borg-backup-gui`

## 3.0.0-rc3

- Fix: GUI startete nicht (fehlende Methode „Repository initialisieren“)

## 3.0.0-rc2

- Update-Check: Ergebnis 6 h cachen, Auto-Check erst nach 2 min; bei HTTP 403 Rate-Limit-Backoff

## 3.0.0-rc1

- Root-Systemdienst `borg-backup-guid` (systemd) führt Backups und Zeitpläne aus
- GUI steuert den Dienst über Unix-Socket + polkit (kein NOPASSWD-sudo mehr)
- Systemconfig unter `/etc/borg-backup-gui` (Secrets root-only), Migration aus 2.x
- Wiederherstellung über den Dienst (Archivliste, Pfadfilter, Fortschritt)
- Deb ohne Runtime-pip; Tray via AppIndicator; Autostart im Tray-Modus
- Update prüft `SHA256SUMS` wenn im Release vorhanden

## 2.0.4

- Zeitplan pro Backup-Volumen (Profil/Job) mit Übersicht
- Warnung bei überschneidenden Zeitplänen (Performance)
- Scheduler startet das nächste fällige Volumen; Konflikte werden verschoben
- „Vorta-Feature“-Hinweis entfernt

## 2.0.3

- Release zum Testen des GitHub-Auto-Updates (inkl. Neustart-UX und Versions-Footer)

## 2.0.2

- Update: warte auf Installationsende, dann Neustart-Dialog
- Footer mit aktueller Versionsnummer auf dem Hauptfenster

## 2.0.1

- Clearer auto-update status when GitHub latest has no `.deb` asset
- Deb packaging: system autostart (`/etc/xdg/autostart`) + `migrate-to-deb.sh`
- Release pipeline test: GitHub Release with `.deb` for updater verification
- Repo cleanup: remove legacy archive, old plans, unused assets

## 2.0.0

### Product
- Auto-update via GitHub Releases (`.deb` + `pkexec apply-update.sh`, Inbox-style)
- Positioned as full-system Borg GUI (Canary, multi-destination, PDF protocols)
- GPL-3.0 LICENSE, SECURITY.md, CONTRIBUTING.md, GitHub issue templates
- First-run setup wizard (destination, passphrase, sources, privilege hint)
- Debian package via `packaging/build_deb.sh` and GitHub Actions release workflow
### Reliability & security
- Multi-destination create results aggregated (partial failures reported honestly)
- Optional maintenance (prune/check/compact) on all destinations
- `config.json` / `status.json` saved with mode `0600`
- Single-instance file lock (`fcntl`) in addition to Unix socket
- Repo trust flags only after user confirmation
- Protocol PDFs under `~/.config/borg-backup-gui/protokolle/`

### Quality
- Pytest suite for `borg_model` helpers
- QA.sh score gate includes pytest (threshold ≥ 95)

## 1.3.0

- Accounts / destinations / jobs model
- Multi-source disk picker and per-drive excludes
- PDF list + age-based retention
- RAM fix (no `borg create --list`, log cap)
