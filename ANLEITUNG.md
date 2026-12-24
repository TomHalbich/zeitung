# Deine Kindle-Zeitung einrichten

Du brauchst einen Computer, etwa 45 Minuten und dein Handy. Programmieren musst du nicht.

Am Ende bekommst du jeden Morgen zwei E-Books: deine Zeitung (freie Quellen und Wikipedia) und das Handelsblatt.

## 1. Zweites Gmail-Konto anlegen
Lege auf gmail.com ein neues Konto an, nur für die Zeitung. Es verschickt die E-Books. Dein Handelsblatt-Abo bleibt auf deinem privaten Konto.

## 2. App-Passwort erzeugen (im neuen Konto)
1. myaccount.google.com → „Sicherheit“ → „Bestätigung in zwei Schritten“ einschalten.
2. myaccount.google.com/apppasswords öffnen, Name „Zeitung“, „Erstellen“.
3. Die 16 Buchstaben ohne Leerzeichen sofort sichern. Sie werden nur einmal angezeigt.

## 3. Amazon
1. amazon.de → „Meine Inhalte und Geräte“ → Reiter „Einstellungen“.
2. Unten „Persönliche Dokumente-Einstellungen“ aufklappen.
3. Deine Kindle-Adresse (@kindle.com) notieren.
4. Unter der Liste der genehmigten E-Mail-Adressen die neue Gmail-Adresse hinzufügen.

## 4. GitHub
GitHub führt das Programm jeden Morgen für dich aus.
1. Auf github.com ein kostenloses Konto anlegen.
2. Oben rechts „+“ → „New repository“. Name `zeitung`, **Private** auswählen, „Create repository“.
3. ZIP auf dem Computer entpacken.
4. Auf der neuen Seite „uploading an existing file“ anklicken. Diese vier Dateien hineinziehen: `zeitung.py`, `config.yaml`, `requirements.txt`, `ANLEITUNG.md`. Dann „Commit changes“.
5. „Add file“ → „Create new file“. Als Namen exakt `.github/workflows/zeitung.yml` eintippen. Öffne die Datei `zeitung.yml` aus der ZIP mit einem Texteditor, kopiere alles hinein, „Commit changes“.
6. Dasselbe noch einmal mit `.github/workflows/handelsblatt.yml`.

Der Ordner `.github` ist auf Mac und Linux unsichtbar. Am Mac zeigt ihn Cmd + Shift + Punkt.

## 5. Zugangsdaten hinterlegen
Im Repository: „Settings“ → „Secrets and variables“ → „Actions“ → „New repository secret“. Lege diese fünf an, Namen genau so:

| Name | Inhalt |
|---|---|
| `GMAIL_USER` | die neue Gmail-Adresse |
| `GMAIL_APP_PASSWORD` | die 16 Buchstaben |
| `KINDLE_EMAIL` | deine @kindle.com-Adresse |
| `HB_USER` | E-Mail deines Handelsblatt-Kontos |
| `HB_PASSWORD` | Passwort deines Handelsblatt-Kontos |

Passwörter gehören nur in diese Felder, nie in eine Datei.

## 6. Testen
1. Reiter „Actions“ → „Zeitung“ → „Run workflow“.
2. Dasselbe bei „Handelsblatt“.
3. Grüner Haken: Das Kindle ins WLAN bringen und ein paar Minuten warten.
4. Rotes Kreuz: Lauf anklicken, Fehlermeldung kopieren und an Claude schicken, ohne Passwörter.

## Gut zu wissen
- Die Läufe starten gegen 5 bis 6 Uhr, manchmal verspätet.
- Der Handelsblatt-Abruf ist ungetestet. Sind Artikel nach wenigen Sätzen abgeschnitten, hat die Anmeldung nicht geklappt.
- Prüfe, ob die Nutzungsbedingungen des Handelsblatts den automatischen Abruf erlauben.
- Das Handelsblatt wird nicht nach Stichwörtern gefiltert.
- Themen, Quellen und Länge der Zeitung änderst du in `config.yaml`.
