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
