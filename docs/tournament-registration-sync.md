# Turniermeldungen: autorisierter Abgleich

Stand 30.12.2026: Die automatische GitHub-Abfrage am TVBB-Portal liefert
HTTP 403. Der reguläre Veranstalterzugang im Browser funktioniert grundsätzlich;
eine bestehende Anmeldung ist dafür erforderlich. GitHub Actions versuchen
nicht täglich erneut, auf den gesperrten Zugang zuzugreifen.

## Ablauf

1. Im regulären TVBB-/nuTurnier-Veranstalterzugang **lesend** die aktuelle
   Meldeliste oder den offiziellen Export je Turnier prüfen.
2. Alle Konkurrenzen aufnehmen, auch solche mit null Meldungen. Anzahl der
   tatsächlichen Meldungen zählen, einschließlich noch offener Meldungen;
   abgemeldete Einträge ausschließen. Nicht einfach Zulassungen, Hauptfeld,
   Teilnehmer oder abgeschlossene Matches als Meldestand verwenden.
   Einzelmeldungen und Doppel-/Mixed-Paarungen separat zählen, nicht die
   einzelnen Personen einer Paarung. Bei mehrdeutigen Angaben nicht raten.
3. Nur die aggregierten Summen in das untenstehende JSON-Format bringen.
   Datum und Turnier-ID müssen dem Website-Katalog entsprechen; für jeden
   Datensatz den tatsächlichen Erfassungszeitpunkt mit Zeitzone verwenden.
4. In GitHub Actions **Turniermeldungen täglich abgleichen** → **Run workflow**
   → Modus `capture` wählen. Das JSON im Eingabefeld `capture` übergeben.
   Die gesamte geprüfte Liste kann in einem Lauf übernommen werden.
   Roh-CSV, Namen, E-Mail-Adressen, IDs von Spielern, Zugangsdaten und
   Sessioninformationen gehören niemals in das Eingabefeld oder Repository.
5. Tests, Speicherung, atomarer Live-Upload und Vergleich mit der öffentlichen
   JSON-Datei erfolgen automatisch. Das Ergebnis am Ende des Runs prüfen.

Beispielstruktur (illustrative Werte, **keine echten Meldestände**; bei einem
realen Turnier müssen alle Konkurrenzen angegeben werden):

```json
{
  "events": {
    "turnier-bad-saarow-2027-01-30": {
      "date_start": "2027-01-30",
      "checked_at": "2026-12-30T14:00:00+01:00",
      "complete": true,
      "competitions": [
        {"name": "Herren", "type": "singles", "count": 5},
        {"name": "Mixed Aktive", "type": "teams", "count": 2}
      ]
    }
  }
}
```

Der Import lehnt unbekannte oder vergangene Turniere, falsche Daten,
mehrdeutige Kategorien, doppelte Schlüssel, fehlende zuvor bekannte
Konkurrenzen, unvollständige, zu alte und nicht neuere Erfassungen ab.
Neue Konkurrenzen können ergänzt werden. Wurde eine Konkurrenz tatsächlich
ausgeschrieben und später entfernt, ist zunächst eine gesonderte Prüfung
erforderlich. Die früheren Werte bleiben unverändert, wenn ein Datensatz
innerhalb der Stapelübernahme ungültig ist.

## Modi

- **public** (Standard täglich): Öffentliche NK4-Daten aktualisieren, nuLiga-
  Stände erhalten und nach 36 Stunden als veraltet kennzeichnen. Es wird kein
  nuLiga-Abruf vorgetäuscht; der ursprüngliche Zeitstempel bleibt erhalten.
- **capture**: Erfasste, geprüfte Summen stapelweise übernehmen. Keine
  Verbindung zu nuLiga erforderlich; kein Schreibzugriff auf Turnierportale.
- **authorized**: Alter automatischer Abruf nur manuell nach bestätigter
  Freigabe durch den Anbieter. Ein verweigerter Zugriff bleibt ein Fehler,
  kein Anlass, die Sperre zu umgehen.

Ein vollständig automatischer nuLiga-Abruf bleibt von einem freigegebenen
technischen Zugangsweg abhängig. Der Browser-/CSV-Weg ist eine
operatorgestützte Datenerfassung, keine automatische Kontenanmeldung.

## Lesende Vorschau und Veröffentlichungskontrolle (Pilot)

Das neue Audit-Skript verändert keine Dateien und ruft weder nuLiga noch
GitHub Actions noch FTP auf. Eingaben sind ausschließlich aggregierte
Capture-Daten oder die bereits öffentliche JSON-Struktur, keine Rohlisten.

```sh
# Vor einer autorisierten Capture-Übernahme (bestehende Python-Abhängigkeiten
# wie im Meldungsworkflow installieren, falls noch nicht vorhanden):
python3 scripts/registration_audit.py preview /pfad/zur/capture.json

# Zwei lokal vorliegende öffentliche JSON-Stände vergleichen:
python3 scripts/registration_audit.py compare /pfad/zur/live-meldedatei.json

# Bei Bedarf einen anderen erwarteten JSON-Stand angeben:
python3 scripts/registration_audit.py --expected /pfad/zum/commit-stand.json compare /pfad/zur/live-meldedatei.json
```

Die Vorschau nutzt den bestehenden Capture-Validator und kanonischen
Turnierkatalog. Sie zeigt vorher/nachher und Änderungen je Konkurrenz;
fehlende Basiswerte werden nicht als 0 interpretiert. Ein gleicher
Erfassungszeitpunkt, doppelte oder unvollständige Daten werden abgelehnt.
Der Vergleich verlangt vollständige JSON-Gleichheit einschließlich Status
und Zeitstempeln (Exit 0 = gleich, 1 = abweichend, 2 = Eingabefehler).
Der Wert in GitHub ist kein neuer Abruf aus nuLiga.

**Konkreter Rückfalltest vom 02.01.2027:** GitHub hatte einen validierten
manual-Capture-Stand von 02:21:57 MEZ; Live lieferte noch den Stand vom
30.12.2026. Der Live-Run 53229023349 war `skipped`. Ein direkter Commit
auf die Feed-Datei löst den Meldungsworkflow nicht aus und der Voll-Deploy
benötigt seine dokumentierte Freigabe/Markierung. Nicht direkt auf main
speichern, wenn die Veröffentlichung über den Capture-Workflow beauftragt
ist. Den dokumentierten Workflow verwenden; Run-Konklusion und eine
frisch geladene öffentliche JSON-Datei nach dem Upload prüfen. Kein
erneuter technischer nuLiga-Abruf auf Verdacht. Die statische
Schema-Prüfung und das Audit ersetzen nicht den bestätigten Quellenzugang.

Lokale Prüfungen ohne Netzwerk:

```sh
python3 -m unittest discover -s scripts -p 'test_registration_capture.py' -v
python3 -m unittest discover -s scripts -p 'test_registration_audit.py' -v
python3 tests/tournament-registrations-test.py
```

## Automatischer Übergangscheck vor dem Upload

Der Workflow sichert die vorherige öffentliche JSON-Datei nach dem Checkout
lokal und prüft nach dem Abgleich, aber vor Commit und FTP, den Übergang:

```sh
python3 scripts/registration_audit.py transition /pfad/zum/vorherigen-feed.json --mode public
```

Der Check trennt neue Beobachtungen von erhaltenen Werten, je Quelle.
Er blockiert unter anderem verlorene zukünftige Turniere, fehlende zuvor
bekannte Konkurrenzen, ältere/verlorene Beobachtungen, geänderte Summen
ohne neue Erfassung und vermeintliche nuLiga-Abrufe während der Pause.
Echte Meldungsrückgänge bei vollständiger, neuer Erfassung bleiben erlaubt.
Vergangene Turniere dürfen regulär aus dem Feed verschwinden. Änderungen
der Turnieridentität oder bewusst gestrichene Konkurrenzen sind gesondert
zu prüfen. Der Check benötigt keine Zugangsdaten und keinen Netzabruf.
