# AGENTS.md — Entwicklungsstandard 1.0

## Zusammenarbeit und Umfang
- Lies vor Änderungen die relevanten Projektdateien, aktuellen Branch und bestehenden Entscheidungen. Projektbezogene Ergänzungen unten und spezifischere AGENTS.md-Dateien gelten für ihren Bereich.
- Erfülle den Auftrag vollständig mit kleinen, überprüfbaren Änderungen. Erhalte bestehende Funktionen, Regeln, Design, Datenformate und Schnittstellen, sofern der Auftrag nichts anderes verlangt.
- Plane bei komplexen, riskanten oder mehrstufigen Aufgaben zuerst Änderungen, Risiken und Tests. Unterscheide gesicherte Fakten von Annahmen; weise auf Widersprüche hin. Frage nur bei einer echten Blockade oder einer notwendigen Entscheidung nach.
- Nutze bestehende Tools, Komponenten und Tests zuerst. Neue Abhängigkeiten, große Refactorings und Formatierungsänderungen nur bei begründetem Bedarf. Keine ungefragten Funktions-, Preis-, Marken- oder Versionsänderungen.

## Qualität und Sicherheit
- Prüfe den Diff und den aktuellen Stand vor jedem Commit bzw. PR. Bestehende fremde oder lokale Änderungen erhalten; keine unerwarteten Änderungen überschreiben.
- Führe die passenden vorhandenen Tests aus und prüfe betroffene Grenzfälle. UI: mobil/desktop bzw. native Zielgeräte, relevante Zustände, Lesbarkeit, Bedienbarkeit und reduzierte Bewegung. Reale Geräte- oder Browserprüfung ehrlich von statischen Tests unterscheiden.
- Tests mit Beispieldaten oder isolierten Testdiensten durchführen. Keine echten Buchungen, Nachrichten, Zahlungen oder produktiven Datenänderungen durch Tests auslösen.
- Keine Zugangsdaten, Tokens, private personenbezogene Daten oder Sessiondaten in Code, Git, Logs oder öffentlichen Artefakten. Nur bereits genehmigte Zugänge nutzen; Zugriffsbeschränkungen respektieren.
- Fehler untersuchen und sinnvoll beheben; nicht durch Abschalten von Tests oder Umgehen der Ursache kaschieren. Nicht ausgeführte oder fehlgeschlagene Prüfungen benennen.

## Auslieferung
- Vor einem Push Workflow-Trigger, Branch, Zielumgebung und Seiteneffekte prüfen; bei Unsicherheit einen isolierten Branch verwenden. Produktiv-Deployments, irreversible Aktionen und externe Veröffentlichungen nur entsprechend dem konkreten Auftrag; nie allein zur Demonstration auslösen.
- Nach autorisierter Veröffentlichung Ziel, Ausführungsstatus und tatsächliches Ergebnis prüfen. Ein Commit oder grüner Build ist kein Nachweis einer Live-Aktualisierung.
- Abschluss knapp berichten: Änderungen, Tests/Ergebnisse, offene Punkte und tatsächlicher Deployment-/Release-Status.

## Projektspezifische Ergänzung
### Tennis-Schiri Website
- Projekt: tennis-schiri.de (Live); neu.tennis-schiri.de (Test). Quellcode auf `main`, Website unter `public/`, Workshop separat unter `workshop-site/`. Wichtige Referenzen: `README.md`, `TYPOGRAPHY.md`, `docs/live-deployment.md`, `docs/tournament-registration-sync.md` und bei Bedarf die jeweiligen Fach-Dokumente.
- Live: `.github/workflows/deploy-live.yml` auf `main`; manuelle Auslösung oder Push mit Markierung `[deploy-live]` und passenden Pfaden. Test: `.github/workflows/deploy.yml` (manuell; kein Live-Nachweis). Workshop: `deploy-workshop.yml` separat. Vor Auslösung aktuelle YAML-Datei prüfen; keine Deployment-Markierung für reine Dokumentations-/Pilotänderungen.
- Turniermeldungen: autorisierte Quelle, richtige Turnier-ID, tatsächlicher Erfassungszeitpunkt, vollständige Konkurrenzen inkl. Nullmeldungen. Meldungen von Zulassungen/Teilnehmern unterscheiden; Einzelmeldungen und Doppel-/Mixed-Paarungen separat zählen, Abmeldungen ausschließen. Keine Schätzung als bestätigter Stand. Bei 403 nicht wiederholt versuchen; regulären autorisierten Lesezugang und den dokumentierten Capture-Prozess nutzen. Nur aggregierte Summen, keine Rohlisten/Namen/IDs/Zugangsdaten. Capture-Workflow kann live uploaden; nur bei tatsächlichem Auftrag einsetzen. Bei nicht gesichertem Stand letzten gültigen Wert mit Status beibehalten, nicht durch Null ersetzen.
- Turnierdaten und Regelwissen aus überprüfbaren offiziellen Quellen; DTB/ITF-/TVBB-Regeln und vereinbarte Sonderformate nicht vermischen. Kalender, Detailseiten und betroffene Startseiten-Inhalte konsistent halten.
- Markenstandards: `TYPOGRAPHY.md` beachten; Grün/Lime, vorhandene Inter-/Systemschrift, Original-Logos und Maskottchen bewahren. Keine unnötigen Schriftdownloads. Bei UI-Änderungen Startseite, Turniere, Regelwissen und relevante mobile/desktop/dark Varianten überprüfen; Kerninformationen und Anmeldung vor Effekten.
- Relevante Prüfungen ab Repo-Root: `python3 tests/tournament-registrations-test.py`, `python3 tests/tournament-pagination-test.py`, `python3 tests/tournament-detail-test.py`, `python3 tests/sticky-header-test.py`, `python3 tests/rules-library-test.py`, `node tests/rules-reference-test.mjs`, `php tests/contact-form-test.php`. Je Änderung die passenden Tests und Voraussetzungen anhand aktueller Workflows auswählen. Kein automatischer Versand/Live-Zugriff zum Testen. Bei Meldeständen auch `scripts/test_registration_capture.py` und `scripts/test_tournament_registrations.py` berücksichtigen.
- Bestehende automatisierte Instagram-/Meldungsabgleiche, Newsletter- und Anmeldeprozesse nicht unnötig ändern oder für Tests auslösen. Social-Planung getrennt von Website-Auslieferung halten.
- Wenn der Nutzer Live-Veröffentlichung beauftragt: korrekte Zieladresse prüfen, Live-Workflow-Ergebnis und öffentlich ausgelieferte Seite/JSON verifizieren. Bei reiner Arbeits- oder Testanweisung bleibt Live unverändert.

### Lesender Meldungs-Audit (Pilot 02.01.2027)
- Vor neuer autorisierter Capture-Übernahme Vorschau gemäß `docs/tournament-registration-sync.md` nutzen; aggregierte Vorher-/Nachher-Werte und unplausible/fehlende Daten prüfen. `scripts/registration_audit.py` führt keine Datenänderung, Netzwerkabfrage oder Veröffentlichung aus.
- Bei Live-Auftrag den tatsächlich ausgeführten Upload, Jobstatus und öffentlich ausgelieferten JSON-Stand prüfen. Ein `skipped`-Run ist kein Deployment; im Zweifel die Feed-Datei separat mit dem erwarteten Stand vergleichen.
- Ergänzender lokaler Test: `python3 -m unittest discover -s scripts -p 'test_registration_audit.py' -v`.
