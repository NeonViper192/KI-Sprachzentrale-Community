# Bedienung der KI-Sprachzentrale

Die nummerierten Bilder zeigen die Oberfläche mit Beispieldaten. Die
vollständige Bildanleitung liegt auch nach der Installation als
`Startanleitung.html` im Programmordner und im Startmenü.

## Sprache und Aufnahme

![Nummerierte Sprachansicht](../packaging/windows/Hilfe-Bilder/01-sprache.png)

1. **LIVE-OVERLAY** öffnet die kompakte Ansicht. Zurück geht es über
   **Vollständiges Bedienfeld**.
2. Die Reiter **Sprache**, **Prompts**, **Werkzeuge** und **Vorlesen**
   wechseln den Bereich. Darüber öffnen **Sprachbefehle** und **Einstellungen**
   eigene Dialoge.
3. **Gaming-Modus** pausiert Aufnahme und F8 und fordert das Entladen des
   lokalen Ollama-Modells an. Zum Diktieren wieder ausschalten.
4. **REC · STARTEN** anklicken, sprechen und mit **REC · STOPPEN** beenden.
   Die Anzeige zeigt den Mikrofonstatus. Whisper verarbeitet die Abschnitte.
5. **Musik während REC absenken** aktiviert die Lautstärkeabsenkung für
   die eingetragenen Windows-Prozesse. EXE-Namen mit Kommas trennen.
   Bei Browsern betrifft das alle Tabs desselben Prozesses.
6. Im **Transkript** kannst du den Text bearbeiten. **Neue Diktatsitzung**
   beginnt nach Rückfrage einen leeren Entwurf. Unter **Verlauf & Archiv**
   findest du Wiederherstellung, Sitzungsarchiv, Text-Export und ZIP-Sicherung.

## Live-Overlay

![Nummerierte Kompaktansicht](../packaging/windows/Hilfe-Bilder/02-overlay.png)

1. **Vollständiges Bedienfeld** kehrt zur großen Ansicht zurück.
2. **MIC AN** startet das Diktat. **MIC AUS** beendet es.
3. **MIKROFON AUS** und **ON AIR · AUFNAHME** zeigen den Zustand.
4. Die Vorschau zeigt die letzten bis zu 240 Zeichen des Transkripts.
5. **Vollständigen Text öffnen** zeigt den Editor. Die Taste erscheint bei
   vorhandenem Text.

## Sprachbefehle

![Dialog für Sprachbefehle](../packaging/windows/Hilfe-Bilder/07-sprachbefehle.png)

1. Die Tabelle verbindet gesprochene Namen mit Webadressen, Ordnern oder Apps.
2. **Zeile hinzufügen** legt einen Eintrag an. Mehrere Namen durch Kommas trennen.
3. **Windows-App auswählen** übernimmt eine App aus dem Startmenü.
4. **Ziel testen** fragt vor dem Öffnen nach. **Zeile entfernen** entfernt den
   ausgewählten Eintrag.
5. **Speichern** übernimmt die geprüften Einträge.

`F8` gedrückt halten, „Öffne Dokumentation“ sprechen und loslassen.
Der Name muss vorher eingetragen sein. Beim gespeicherten Ziel fragt die App
vor dem Öffnen nach. Unbekannte Befehle erscheinen als Vorschau. Im
Gaming-Modus ist F8 frei.

## Prompts

![Prompt-Werkstatt](../packaging/windows/Hilfe-Bilder/03-prompts.png)

1. **Prompts** öffnet den Bereich. **Letzte 10 Sprachabschnitte** zeigt
   Audio und Text der letzten Abschnitte.
2. **Prompt-Werkstatt** blendet die Werkstatt ein oder aus.
3. **Prompt verbessern (nur lokal)** nutzt das eingestellte lokale Ollama.
   Bei einem Fehler bietet die App eine einfache Textbereinigung an.
4. Ergebnis prüfen und bearbeiten. **Verbesserten Prompt groß bearbeiten**
   öffnet einen größeren Editor.
5. Unter den Feldern stehen die lokale Ollama-Adresse und der Modellname.
   Dienst und Modell müssen bereits eingerichtet sein.

**Verbesserten Prompt übernehmen (nicht senden)** kopiert das Ergebnis in
den Entwurf und die Zwischenablage. Eine Übermittlung erfolgt durch deine
eigene Aktion.

## Werkzeuge

![Erweiterte Werkzeuge](../packaging/windows/Hilfe-Bilder/04-werkzeuge.png)

1. **Werkzeuge** öffnet den Bereich.
2. **Erweiterte Einstellungen anzeigen** zeigt die Audiooptionen.
3. **Design und weitere Optionen** öffnet den Einstellungsdialog.
4. **Sprachempfindlichkeit** bei leiser Sprache erhöhen, bei Störgeräuschen
   einen niedrigeren Wert testen. **Sprechpause → Whisper** bestimmt die
   Pause bis zur Verarbeitung eines Abschnitts.
5. Das gewünschte Mikrofon auswählen. **Audiogeräte aktualisieren** liest
   die Geräte erneut ein.
6. Lautsprecher auswählen. **Immer im Vordergrund** steuert die Fensterposition.

**Text manuell in ChatGPT einfügen** versucht, den Entwurf in ein erkanntes
ChatGPT-Fenster einzufügen. Sonst bleibt er in der Zwischenablage. Es wird
keine Nachricht automatisch gesendet.

## Vorlesen

![Vorlesen](../packaging/windows/Hilfe-Bilder/05-vorlesen.png)

1. **Vorlesen** öffnet den Bereich. **Text vorlesen** blendet das Feld ein.
2. Text eingeben oder einfügen.
3. Eine verfügbare Stimme auswählen. Piper-Stimmen erscheinen bei passenden
   lokal vorhandenen Dateien.
4. **Vorlesen** startet die Wiedergabe.
5. **Stoppen** beendet sie.

## Design und Einstellungen

![Einstellungsdialog](../packaging/windows/Hilfe-Bilder/06-einstellungen.png)

1. **Standard-Theme** wählt eine Farbvorlage.
2. **Auto-Langdiktat nach** legt die Zeitgrenze in Sekunden fest.
3. **Oder ab Wortzahl** legt die alternative Wortgrenze fest.
4. Die Farbfelder ändern Hintergrund, Panel, Akzent und F8-Farbe.
5. **Dashboard-URL** und **Stash-URL** nehmen HTTP- oder HTTPS-Adressen auf.
6. Unter **F8-Favoriten** lassen sich die vorgesehenen Ziele belegen.
   Für Programme den vollständigen Pfad zur vorhandenen EXE verwenden.
   Keine Passwörter in URLs eintragen.

**Speichern** übernimmt die Änderungen. **Abbrechen** verwirft sie.

## Erster Start und Hilfe

Das Pilot-ZIP entpacken und das Setup ausführen. Beim ersten Start im Dialog
**Lokales Whisper einrichten** ein CPU-Modell wählen und den Download
bestätigen. Für den Download ist Internet nötig. Die lokale Erkennung
benötigt keinen API-Schlüssel. Das Setup ist unsigniert. Bei einer
Unternehmenssperre die IT fragen.

Bei fehlendem Mikrofonpegel die Windows-Mikrofonberechtigung und das Gerät
unter Werkzeuge prüfen. Bei RDP die Aufnahmeumleitung kontrollieren. Bei
fehlendem Ton die Windows-Ausgabe und die ausgewählte Stimme prüfen.
Fehler mit Version, Windows-Version und Schritten über
[GitHub Issues](https://github.com/NeonViper192/KI-Sprachzentrale-Community/issues)
melden. Keine privaten Diktate, Aufnahmen oder Zugangsdaten veröffentlichen.

Das lokale Datenprofil bleibt bei der Deinstallation erhalten. Sichere
benötigte Diktate vor einer manuellen Bereinigung. Optionale Dienste und
konfigurierte Ziele können Netzwerkzugriffe auslösen.
