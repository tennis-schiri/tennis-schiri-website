# Redaktionsplan Dezember 2026 – tennis-schiri.de

**Stand:** 1. Dezember 2026. **Status:** Redaktionelle Planung; keine automatische Veröffentlichung.

## Geplante Meldungen

| Geplant | Thema | Status / Voraussetzungen |
| --- | --- | --- |
| 02.12.2026 | Zwischen Weihnachten und Neujahr: SUNBALL TENNIS Winter-LK-Cup am 27.12. in Bad Saarow | **FREIGEGEBEN am 01.12.2026.** Artikel und Startseiten-Teaser im Repository vorbereitet. Veröffentlichung mit manuellem Live-Upload frühestens am 02.12.2026. Meldeschluss laut Turnierkalender: 25.12., 18 Uhr. |
| 07.–08.12.2026 | ClubDisplay: von der Idee zum Vereinsterminal | **VORGEMERKT**. Nach der für 06.12. vorgesehenen Vereinsdemo nur tatsächliche Ergebnisse und Erfahrungen veröffentlichen. |
| 11.12.2026 | TENNILO Founders: vier Projekte und eine gemeinsame Vision | **VORGEMERKT**. Geplanter Finanzierungsstart 14.12., 10 Uhr, vorbehaltlich Startnext-Freigabe; keine aktiven Zahlungsansprüche behaupten. |
| 16.12.2026 | Der Schiri entscheidet! Fünf Regelsituationen aus der Praxis | **VORGEMERKT**. Offizielle ITF-/DTB-Regelquellen und Formulierungen vor Veröffentlichung prüfen. |
| 20.12.2026 | Ausblick 2027: LK-Cups, Mixed und Regelworkshop | **VORGEMERKT**. Stand der Ausschreibungen und Anmeldelinks vorher erneut prüfen. |

## Regeln für die Veröffentlichung

- Das Datum in der News-Meldung ist das tatsächliche Veröffentlichungsdatum, kein fiktiver Termin.
- Texte, die noch nicht freigegeben sind, bleiben außerhalb von `public/` und damit außerhalb des Website-Deployments.
- **Freigabe für den Artikel vom 2. Dezember liegt seit dem 1. Dezember vor.** Bis zum manuellen Upload bleibt er auf der Live-Seite unveröffentlicht. Bitte den Live-Upload erst am 2. Dezember starten.
- Der Homepage-Bereich zeigt die neueste tatsächlich veröffentlichte Meldung groß sowie zwei kompakte Hinweise. Ab dem manuellen Upload am 2. Dezember sind die Hauptmeldung der Winter-LK-Cup und die beiden kleineren Beiträge vom November und Juni. Der Regelworkshop bleibt separat auf der Startseite präsent.
- Neue Artikel zuerst chronologisch auf `public/aktuelles/index.html` einfügen, danach die Teaser auf `public/index.html` aktualisieren; die Testdatei `tests/news-editorial-test.py` entsprechend dem genehmigten Stand anpassen.
- Nach jeder freigegebenen Websiteänderung den manuellen Live-Upload verwenden:
  https://github.com/tennis-schiri/tennis-schiri-website/actions/workflows/deploy-live.yml

Keine zeitgesteuerte Veröffentlichung oder Versendung ist eingerichtet.
