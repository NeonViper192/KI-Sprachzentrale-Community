# KI-Sprachzentrale

Lokale Windows-Anwendung für Diktat, Spracherkennung und Vorlesen.
Whisper und das gewählte Modell werden beim Einrichten nach Bestätigung
separat heruntergeladen. Die Anleitung liegt in
`packaging/windows/Startanleitung.html`.

![Aufnahmeansicht der KI-Sprachzentrale](docs/media/aufnahme.png)

## Windows installieren

Den [Windows-Pilot 0.1.18](https://github.com/NeonViper192/KI-Sprachzentrale-Community/releases/tag/v0.1.18) herunterladen und entpacken.
Die Startanleitung erklärt Installation, Mikrofonwahl und Modell-Download.
Das Setup ist derzeit unsigniert. Prüfe die Herkunft und die SHA-256-Prüfsumme.
Windows x64 und für den ersten Modell-Download eine Internetverbindung sind nötig.

Die [bebilderte Bedienungsanleitung](docs/BEDIENUNG.md) erklärt Overlay, Tasten,
Sprachbefehle und Einstellungen. Sie liegt auch offline im Installer bei.

## Lizenz

Für projektspezifische Bestandteile gilt, soweit die nötigen Rechte bestehen,
die [PolyForm Strict License 1.0.0](LICENSE). Sie erlaubt Nutzung für
nichtkommerzielle Zwecke nach ihren Bedingungen. Weitergabe und abgeleitete
Werke sind nicht allgemein gestattet. Für kommerzielle Nutzung oder weitere
Rechte kann über ein GitHub-Issue eine gesonderte Vereinbarung angefragt werden. Die Lizenz ist
keine Open-Source-Lizenz im Sinne der OSI.

Fremdsoftware und Modelle behalten ihre eigenen Lizenzen. Siehe
[Urheberhinweise](NOTICE.txt) und `packaging/licenses/`.

## Windows-Entwicklung

Mit Python 3.13 x64 eine virtuelle Umgebung einrichten und aktivieren.
Anschließend im Projektordner ausführen.

```powershell
python -m pip install -r requirements-release.txt
python -m pip install --no-deps --no-build-isolation -e .
python scripts/check_local.py
python -m ki_sprachzentrale
```

Für einen Installer zusätzlich Inno Setup 6 bereitstellen und
`Qt-Quellen-6.12.1.zip` aus dem Release nach
`.tools/qt-source-6.12.1/` entpacken. Danach
`python scripts/build_release.py` ausführen. Die Hinweise zur
Paketerstellung stehen in `docs/KOLLEGENPILOT.md`.

## Rückmeldungen

Fehlerberichte sind willkommen. Hinweise für Codebeiträge stehen in
[CONTRIBUTING.md](CONTRIBUTING.md). Bitte keine privaten Diktate oder
Zugangsdaten veröffentlichen.
