# Windows-Kollegenpilot

## Paket verwenden

Das Paket entsteht unter `dist/Weitergabe/KI-Sprachzentrale-Pilot-0.1.17.zip`.
Es enthält das Setup, die Startanleitung, Versionshinweise, Prüfsummen und
Komponentenhinweise. Die Installation benötigt Windows x64. Whisper und das
gewählte Modell werden beim ersten Start nach Bestätigung heruntergeladen.
Die Anleitung ist nach der Installation auch im Startmenü erreichbar.

Für die Weitergabe gelten die Projekt- und Fremdlizenzen. Rechte an übernommenen Bestandteilen müssen geklärt sein. Das Setup ist unsigniert. Bei einer Unternehmenssperre die IT einbeziehen.
Das Paket enthält keine persönlichen Diktate, Konfigurationen oder Modelle.

## Lokal erstellen

Mit Python 3.13.17 x64 eine neue virtuelle Umgebung anlegen und aktivieren.
Für die Lizenzhinweise des Installers die vier unveränderten Qt-Quellarchive
aus `Qt-Quellen-6.12.1.zip` nach `.tools/qt-source-6.12.1/` entpacken.
Die Prüfsummen werden beim Build geprüft.
Anschließend im Projektordner ausführen

```powershell
python -m pip install -r requirements-release.txt
python -m pip install --no-deps --no-build-isolation -e .
python scripts/build_release.py
```

Inno Setup 6 installieren. Danach den isolierten Installationscheck und die
Paketerstellung ausführen. Die Paketerstellung prüft das Bundle und kompiliert
das Setup erneut aus genau diesem Stand.

```powershell
python scripts/check_desktop_installer.py --iscc "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
python scripts/package_pilot.py --iscc "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

Der Installercheck verwendet eine eigene Windows-Deinstallationskennung und
einen temporären Programmordner. Die Prüfung umfasst Installation,
Hashvergleich, Oberfläche ohne globale Hotkeys, Audio-WAV-Smoke und
Deinstallation mit synthetischem Datenprofil. Der Download und die tatsächliche
CPU-Transkription werden getrennt mit synthetischer Sprache geprüft.
GitHub-Actions sind dafür nicht erforderlich.

## Abnahme auf einem zweiten PC

Für den Pilot bitte Installation, ersten Download, Mikrofonwahl, eine kurze
Aufnahme, Vorlesen, Neustart und Deinstallation prüfen. Rückmeldungen mit
Windows-Version, Modell und Fehlermeldung reichen zunächst aus. Keine privaten
Diktate oder Zugangsdaten beilegen. Der Nutzer meldete den Test von 0.1.15
auf einem zweiten PC als erfolgreich. Siehe das Abnahmeprotokoll im Entwicklungsrepository.

## Lizenzhinweise

Der Installer zeigt die deutschen Lizenzhinweise vor der Installation. Der vollständige Text liegt unter Lizenzen/Projektlizenz.md. Fremdlizenzen bleiben unberührt.
