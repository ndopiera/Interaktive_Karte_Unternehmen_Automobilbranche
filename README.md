# Automotive-Unternehmenskarte – Prototyp 01

Stand: 15.12.2026. Ziel dieser Version: KI-Recherche anhand eines Unternehmensnamens und automatisches Vorbefüllen einer **bearbeitbaren** Streamlit-Eingabemaske. Keine automatische Freigabe und kein automatischer Upload aus der Maske.

## Start unter Windows

1. ZIP vollständig in einen **neuen Ordner** entpacken (nicht über ein bestehendes Repository kopieren).
2. Python 3.11 oder 3.12 installieren (https://www.python.org/downloads/). Der Windows-Python-Launcher `py` muss verfügbar sein.
3. `02_Data_Management/Start_Windows.bat` öffnen. Das Skript richtet eine lokale virtuelle Python-Umgebung ein, installiert Streamlit und startet den lokalen Server. Beim ersten Start ist eine Internetverbindung erforderlich. Die Anwendung öffnet sich im Browser; andernfalls http://localhost:8501 öffnen.
4. Zunächst ohne API testen: „Aktuellen Entwurf … ersetzen“ bestätigen, dann „Demo ohne API“ wählen. Alle beispielhaften Felder werden vorausgefüllt. Die Demo ist fiktiv; nicht freigeben. Änderungen können in der Maske vorgenommen werden. Die Datenbank enthält bereits 36 ungeprüfte Testunternehmen.
5. Für echte Recherche: OpenAI API-Schlüssel unter https://platform.openai.com/api-keys erstellen; API-Abrechnung separat vom ChatGPT-Abonnement einrichten. Schlüssel links in der Maske eintragen (oder Umgebungsvariable `OPENAI_API_KEY` setzen). Das voreingestellte Modell `gpt-5-mini` kann geändert werden. Das Modell muss für das Konto verfügbar sein und Responses API, Websuche und Structured Outputs unterstützen.
6. Den gewünschten Unternehmensnamen eintragen (z.B. einen noch nicht enthaltenen Automobilakteur), Ersetzen bestätigen und „KI-Recherche starten“ wählen. Eine echte API-Anfrage ist kostenpflichtig. Die Recherche dauert abhängig von Modell und Anfrage. Fehlende Angaben bleiben leer, soweit das Modell die Anweisungen befolgt. Kontrolliere jede Angabe und den zugeordneten Quellennachweis.
7. Optional speichern: Checkbox bestätigen und „Unternehmen speichern (pending)“. Ein bereits existierender Name muss über „Vorhandenes Unternehmen bearbeiten“ geladen werden; neue Recherche überschreibt bestehende Datensätze nicht automatisch. Die Bearbeitung eines vorhandenen Datensatzes setzt den Freigabestatus auf pending. Wenn du bereits einen lokalen Entwurf bearbeitet hast, ersetzt die Recherche ihn erst nach der ausdrücklichen Bestätigung.
8. Anwendung beenden: Terminal mit Strg+C schließen. Die SQLite-Datei wird direkt auf deinem Rechner gespeichert. Vor dem Austausch der Dateien oder einem Pull/Push die Anwendung und DB Browser schließen und die Datenbank sichern.

## Datenbank und Funktionsumfang

- `01_Database/automotive_industry_companies.db`: zentrale SQLite-Datei (11 Tabellen). Grundlage: Draw.io-Datei `Unternehmenskarte_Datenbankschema_Quellen_CK.drawio` (11 Tabellen, 17 Unterkategorien). Ergänzt: Status `blocked`, Standortbeschäftigtenzahl, die bereits vorgesehenen Hauptkategorien Motorsport und Forschung sowie drei frühere Lieferkettenrollen (indirekt, nicht zutreffend, unbekannt). Die 36 alten Testunternehmen stammen aus `Datenbank_Reparatur.zip`, nicht aus einer aktuellen Live-Recherche. Frühere detaillierte Unterkategorien wurden soweit möglich auf die 17 aktuellen Unterkategorien zusammengeführt; 15 alte Zuordnungen ohne geeignete Entsprechung wurden nicht übernommen. Die originale Datei bleibt unverändert. Alle 36 sind pending; die Koordinaten und Quellen sind zum Teil nur ungefähre Testangaben. Unternehmensgröße 5 (Unbekannt) ist jetzt NULL. Ein Quellenbeleg für die Beschäftigtenschwellen ist in der Datenbank enthalten; keine vollständige EU-KMU-Klassifikation.
- `schema.sql`: Tabellen und Trigger, ohne Inhalte. `datenbank_komplett.sql`: vollständiger SQL-Dump der ausgelieferten Datenbank, nur in einer neuen leeren Datenbank ausführen.
- `02_Data_Management`: App, Datenbankfunktionen, KI-Modul und Startskript. Die API erhält die aktuellen Klassifikationen, nicht die gesamte Datenbank. Die Quellen-URLs werden mit den vom Suchwerkzeug gemeldeten URLs verglichen; dies ist keine inhaltliche Quellenprüfung. Es wird keine KI-Freigabe ausgeführt. Quellen können mehreren Informationen zugeordnet werden. Die Bearbeitung von Stammdaten direkt in der Maske ist für eine spätere Version vorgesehen. Die derzeitigen Stammdaten können in DB Browser bearbeitet werden (Größen-IDs 1–4 beibehalten, da die Grenzen in Python hinterlegt sind).
- Einfache Freigabe in der Maske: Mensch prüft Daten und Quellen, bestätigt die Prüfung und hinterlegt ein Prüferkürzel. Für Freigabe ist mindestens ein gültiger Standort und eine Quellenverknüpfung erforderlich. Dies ersetzt keine vollständige inhaltliche Prüfung. Bei Änderung der Unternehmensdaten, Standorte, Klassifikationszuordnungen und verknüpften Quellen wird ein freigegebener Datensatz durch Trigger wieder auf pending gesetzt. Die Trigger decken nicht alle denkbaren externen SQL-Änderungen ab (z.B. Änderungen von Stammdaten-Definitionen). Kein Login und keine manipulationssichere Prüfungshistorie. Keine automatische Freigabe der alten Beispieldaten.
- Standortbezogene Beschäftigtenzahl bereits vorhanden; standortbezogene Klassifikationen, vollständige Stammdaten-/Quellenverwaltung, Sicherungsbutton, Git-Synchronisierung und Veröffentlichung per App folgen in späteren Schritten. Diese Version unterstützt die Klassifikation auf Unternehmensebene, wie im aktuellen Draw.io-Schema.
- Keine Zugangsdaten in der ZIP, kein API-Key in Code/DB. Der lokal eingegebene Schlüssel wird nur in der Sitzung verwendet. Das vorgesehene Repository ist öffentlich, also sind auch ungeprüfte Datensätze und Prüfnotizen dort lesbar. Keine vertraulichen Angaben, personenbezogenen privaten Daten oder Zugangsdaten hochladen.

## Karte / Export (erst nach dem lokalen Test)

- `03_Data_Export/Start_Export_Windows.bat` erzeugt `public/unternehmen.geojson` aus **ausschließlich approved**-Unternehmen. Ohne Freigaben ist die Datei absichtlich eine leere FeatureCollection; dies ist kein Fehler.
- `03_Data_Export/Start_Testexport_Windows.bat` erzeugt `local_preview/unternehmen.geojson` mit allen kartierbaren Daten. Dieser Ordner ist per .gitignore ausgeschlossen und wird nicht durch den Workflow veröffentlicht. Für einen Test kann die Datei lokal in eine **separate, nicht öffentliche** uMap-Testkarte importiert werden. Ein normaler uMap-Import überträgt die Daten an die Kartenanwendung; nur durchführen, wenn die Daten dafür geeignet sind.
- Der GitHub-Workflow `.github/workflows/deploy.yml` verwendet den regulären Export ohne Vorschau. Die bestehende Repo-Konfiguration nicht blind überschreiben; vorher sichern und Pfade/alte Workflows abgleichen. Nach späterem Upload: Settings > Pages > Source > GitHub Actions. In uMap wird wie bisher `https://ndopiera.github.io/automotive_industry_map/unternehmen.geojson` als externe GeoJSON-Datenquelle verwendet. Keine mehrfarbigen Marker. Eine gemeinsame Ebene, ein GeoJSON-Feature pro Standort.
- Für diesen Entwicklungsschritt **noch nicht pushen**. Die aktuell veröffentlichte Karte könnte sonst leer werden, da die neue Datenbank keine freigegebenen Unternehmen enthält. Zuerst lokal testen, dann gezielt die Veröffentlichung einrichten.

## Tests und technische Quellen

`python -m unittest discover -s tests -v` im Hauptverzeichnis prüft auf Kopien der Datenbank: Integrität, Mock-API, Eingabevalidierung, Speicherung, Quellenverknüpfung, Freigabe und GeoJSON-Export. Alle fünf Tests erfolgreich. Python-Syntax geprüft. Streamlit-Live-Oberfläche, echte API-Anfrage und GitHub/uMap-Live-Deployment sind noch nicht getestet; Streamlit konnte in der Testumgebung nicht installiert werden und es liegt kein API-Schlüssel vor.

Offizielle Dokumentation:
- https://developers.openai.com/api/docs/guides/tools-web-search
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state
- https://eur-lex.europa.eu/eli/reco/2003/361/oj?locale=de (EU-Beschäftigtenschwellen)

## Nächste Versionen

Jede neue Version soll als vollständiges ZIP vorliegen. Falls du in der Zwischenzeit Unternehmensdaten änderst, sichere die Datenbank und übergib für eine Datenbankmigration die aktuelle Version der DB; die mitgelieferte Beispieldatenbank darf sie nicht überschreiben.
