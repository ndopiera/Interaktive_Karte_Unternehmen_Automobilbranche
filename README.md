# Unternehmenskarte Automobilbranche – Unternehmensverwaltung

Lokal ausführbare Unternehmensverwaltung, Version 08. Die Datenbank, SQL-Dateien, Datenbankzugriffe, Ausgabedateien, Verwaltungsoberfläche und KI-Abfrage wurden aufeinander abgestimmt.

## Start unter Windows

1. Bisherige Anwendung und DB Browser schließen. Alte Datenbank separat sichern, insbesondere wenn bereits eigene Unternehmen erfasst wurden.
2. ZIP vollständig in einen **neuen Ordner** entpacken. Nicht über die vorige Version entpacken.
3. Python 3.11 oder 3.12 installieren, falls noch nicht vorhanden (https://www.python.org/downloads/).
4. `02_Data_Management/Start_Windows.bat` öffnen. Das Skript richtet eine virtuelle Python-Umgebung ein, installiert die Abhängigkeiten und startet Streamlit lokal. Bei Bedarf http://localhost:8501 im Browser öffnen.
5. In **Dateneingabe** entweder die Felder manuell ausfüllen oder nach Einrichten von THKI den Unternehmensnamen eingeben und **Mit KI ausfüllen** anklicken.

## KI-Wissensabfrage über THKI

- In der Registerkarte **KI** vorhandenen THKI-API-Schlüssel eintragen und die Modellliste abrufen. Das Modell aus der Liste auswählen. Nur bei aktivierter Option **Modellauswahl manuell überschreiben** erscheint ein zusätzliches Feld für die exakte Modell-ID. Ein leeres Feld verwendet weiterhin das ausgewählte Modell. Schlüssel nicht in GitHub speichern oder weitergeben. Alternativ lokal die Umgebungsvariable `THKI_API_KEY` setzen.
- **Kurze KI-Testanfrage** prüft eine tatsächliche Modellantwort (nicht nur die Modellliste). Die gemessene Wartezeit wird angezeigt. Ein kleines Chatmodell ohne langes Schlussfolgern ausprobieren, sofern im Hochschulzugang verfügbar.
- Unternehmensnamen eingeben und **Mit KI ausfüllen** anklicken. Der Vorschlag ersetzt den aktuellen Entwurf, aber keine gespeicherten Unternehmen. Es wird nur `/chat/completions` angesprochen; kein Suchwerkzeug, keine Websuche und keine Pflichtquellen. Die Anfrage enthält den Namen und einen kompakten Katalog gültiger Klassifikationen. Die KI gibt ein kurzes JSON-Objekt zurück. Keine direkte Datenbankschreiboperation.
- Die Abfrage nutzt ausschließlich das Modellwissen. **Sie erfordert weiterhin eine Internetverbindung zur Hochschul-API.** Sie führt jedoch keine Internetrecherche durch. Ergebnisse sind möglicherweise unzutreffend, veraltet oder unvollständig. Die KI soll mögliche Quellen zu einzelnen Angaben vorschlagen. Diese sind ohne Websuche ungeprüft und können erfunden sein. Koordinaten werden nicht vorgeschlagen. Auch vorgeschlagene Webseiten, Adressen und Beschäftigtenzahlen sind ungeprüft.
- Zeitlimit je Netzwerkoperation: 60 Sekunden voreingestellt (30/60/90/120 Sekunden wählbar). Keine automatischen Wiederholungen durch die Anwendung. Das ist kein garantiertes maximales Gesamtzeitlimit; Netz- und Serverlaufzeit können abweichen. Bei Fehler bleibt der bisherige Entwurf erhalten. Bei HTTP 403 Modellberechtigungen prüfen; bei 429 Kontingent prüfen. Modellliste allein beweist keine Berechtigung für eine Modellanfrage.

## Registerkarten

1. **Dateneingabe:** Manuelle Eingabe oder Mit KI ausfüllen, Unternehmensinformationen einschließlich Größe, Klassifikation, mehrere Standorte mit Kartenvorschau und gemeinsame Speicherung. Quellen sind freiwillig direkt an den jeweiligen Feldern und ausgewählten Klassifikationen hinterlegbar. **Alles löschen** verwirft nach Bestätigung ausschließlich den aktuellen Entwurf; gespeicherte Unternehmen bleiben unverändert. Speichern erfolgt erst nach Bestätigung; KI-gestützte neue Datensätze erhalten `ausstehend`; bei rein manueller Erfassung ist die direkte Freigabe mit Prüfbestätigung, Kürzel, mindestens einer Quellenverknüpfung und einem kartierbaren Standort möglich.
2. **Datenfreigabe:** Nach Status und Unternehmensname filtern, Daten und Quellen prüfen, Die Daten erscheinen im selben Formular wie in der Dateneingabe, zunächst schreibgeschützt. Über **Bearbeitungsmodus aktivieren** können sie geändert werden. Am Ende stehen vier Statusknöpfe (Zur Prüfung, Freigeben, Ablehnen, Sperren). Änderungen und Statusentscheidung werden gemeinsam gespeichert; alternativ nur Änderungen mit unverändertem Status speichern. Standardmäßig werden ausstehende Unternehmen angezeigt; ohne Statusauswahl alle. Freigabe erfordert mindestens eine Quellenverknüpfung, mindestens einen kartierbaren Standort und die Bestätigung der menschlichen Prüfung.
3. **Datenpflege:** Unternehmen suchen, auswählen und direkt in dieser Registerkarte öffnen, vollständig bearbeiten und speichern (Stammdaten, Standorte, Klassifikationen, Quellenverknüpfungen). Die Dateneingabe besitzt einen unabhängigen Entwurf. Nach dem Speichern bleibt das bearbeitete Unternehmen geöffnet. Änderungen in der Datenpflege behalten den bestehenden Freigabestatus sowie Prüfvermerke bei. Bei einer erforderlichen erneuten Prüfung den Status in Datenfreigabe bewusst ändern. Direkte SQL-Änderungen und zentrale Quellenänderungen behalten die bisherige automatische Rücksetzung bei. Beim Wechsel auf einen anderen Datensatz wird vor dem Verwerfen der offenen Eingaben nachgefragt.
4. **Quellenübersicht:** Alle Quellen mit Titel, URL, bibliografischen Angaben und Anzahl ihrer Verknüpfungen. Suche nach Titel, URL, Autor und Herausgeber. Eine ausgewählte Quelle zeigt die konkreten Informationsnachweise. Unter **Quelle bearbeiten** können URL, Titel, Autor, Herausgeber, Veröffentlichungs- und Abrufdatum sowie Notizen zentral geändert werden. Quellen-ID und alle Verknüpfungen bleiben bestehen. Die Änderung muss bestätigt werden; bei Änderungen werden betroffene bereits freigegebene Unternehmen erneut zur Prüfung vorgemerkt.
5. **Übersicht:** Kennzahlen zum Datenbestand und Tabelle aller Unternehmen mit Freigabestatus.

6. **KI:** THKI-Schlüssel, Modellliste, Modellauswahl, Verbindungstest und Zeitlimit. Die Systemanweisung und der dynamische Klassifikationskatalog sind einsehbar. Der zuletzt gesendete Rechercheauftrag (auch bei API-Fehler) kann als JSON heruntergeladen werden. Die Vorschau und tatsächliche Anfrage verwenden dieselbe Funktion. API-Schlüssel werden nicht im angezeigten Auftrag gespeichert. Die inhaltlichen Rechercheanweisungen sind bearbeitbar und über **Rechercheauftrag speichern** dauerhaft lokal speicherbar (`02_Data_Management/rechercheanweisung_lokal.txt`). Die Standardanweisung kann wiederhergestellt werden. Das technische JSON-Ausgabeformat und die dynamischen Klassifikationen bleiben fest vorgegeben. Die vollständige aktive Anweisung ist zusätzlich einsehbar. Die lokale Datei ist von Git ausgeschlossen; bei einem Versionswechsel kann sie separat übernommen werden.

Die bisherige Seitenleiste entfällt. Die KI-Anfrage wird nur durch einen ausdrücklichen Klick ausgelöst. Die KI-Hinweise werden in dieser Version nicht als separate Herkunftshistorie in der Datenbank gespeichert.

### Eigene Daten aus Version 03, 04, 05 oder 06 übernehmen

1. Beide Anwendungen sowie DB Browser schließen.
2. Die eigene bisherige Datenbank `01_Database/unternehmen_automobilbranche.db` separat sichern.
3. Die mitgelieferte Datenbank ebenfalls separat sichern und durch die eigene Datenbank ersetzen.
4. Anwendung starten. Bei Version 05 und 06 ist keine Datenbankmigration erforderlich. Bei Version 03/04 wird die zusätzliche optionale Spalte `datenfeld` der Tabelle `quellenverknuepfung` einmalig ergänzt. Vor der Änderung erzeugt die Anwendung eine Sicherung im Ordner `backups/`.

Alle bisherigen Tabellen, IDs, Quellen und Nachweise bleiben erhalten. Alte, allgemeine Nachweise haben `datenfeld = NULL` und werden weiterhin angezeigt. Die neue Datenbankstruktur ist nicht mit der älteren Verwaltungsoberfläche zum Bearbeiten feldbezogener Quellen geeignet. Alte Versionen nicht parallel zur Bearbeitung verwenden.

### Quellen angeben

Bei einer KI-Abfrage werden Quellenvorschläge nach Möglichkeit an den jeweiligen Feldern im Quellen-Aufklappbereich angezeigt. Vorschläge mit unbekannter URL können nur als Titel erscheinen. Sie können korrigiert und erst nach eigener Prüfung über **Quelle aufgerufen, Beleg überprüft und übernehmen** in die Quellenliste übernommen werden. Ein vollständiger URL ist dafür erforderlich. Nicht ausgewählte Vorschläge bleiben ausschließlich im aktuellen Entwurf und werden beim Speichern nicht in die Datenbank übernommen. Die übernommenen Verknüpfungen enthalten eine Belegnotiz zur Herkunft. Die Anwendung prüft nicht selbst, ob eine URL tatsächlich existiert oder die Information belegt. Die Datenbankstruktur bleibt gegenüber Version 05 unverändert.

Unter einem Feld bzw. einer ausgewählten Klassifikation auf **Quellen: …** klicken. Die Anzahl der Quellen auf mindestens 1 stellen, eine vorhandene Quelle auswählen oder eine neue URL mit freiwilligen bibliografischen Angaben erfassen. Mehrere Quellen je Feld sind möglich. Eine bestehende Quelle kann in verschiedenen Feldern erneut ausgewählt werden. Identische Quellenmetadaten werden beim Speichern wiederverwendet. Eine neu eingegebene Quelle erscheint nach Speicherung des Unternehmens im zentralen Quellenbestand. Pro Standort gibt es nur noch einen gemeinsamen Quellenbereich, in dem bei Bedarf auch mehrere Quellen eingetragen werden können. Alte feldbezogene Standortnachweise erscheinen dort mit ihrem bisherigen Bezug und bleiben erhalten. KI-Vorschläge zu einzelnen Standortfeldern werden zusammengefasst. Allgemeine Unternehmensnachweise bleiben möglich. Quellen sind beim Erfassen freiwillig; für die Freigabe bleibt mindestens ein Informationsnachweis erforderlich. Wenn ein Standort oder eine Klassifikation aus der Eingabe entfernt wird, entfallen beim Speichern auch nicht mehr passende Verknüpfungen; die Quellen selbst werden nicht gelöscht.

## Deutsche Datenbank

`01_Database/unternehmen_automobilbranche.db` enthält dieselben 36 Testunternehmen und 36 Standorte aus Version 02. Alle Tabellen, Spalten, Statuswerte, Informationstypen, Auslöser (Trigger) und die ursprünglichen englischen Rollen- und Kategoriebezeichnungen wurden auf Deutsch umgestellt. Die numerischen IDs, Beziehungen, vorhandenen Quelleneinträge und Unternehmensdaten bleiben erhalten. Seit Version 05 vorhanden ist die optionale Spalte `datenfeld` in `quellenverknuepfung`. Eigennamen, URLs und Originalquellentitel werden nicht übersetzt. SQL-Schlüsselwörter, technische Standards und Programmierschnittstellen behalten ihre vorgeschriebene Syntax. Umlaute in SQL-Bezeichnern werden als ae/oe/ue und ß als ss geschrieben.

- `schema.sql`: deutsche Tabellenstruktur inklusive Integritätsbedingungen und Auslöser.
- `datenbank_komplett.sql`: vollständiger SQL-Dump der mitgelieferten Datenbank; nur in eine neue, leere Datenbank importieren.
- `datenbank_umstellen.py`: Übernahme einer eigenen lokalen Datenbank aus Version 02 ohne Änderung der Originaldatei.
- `Datenbankstruktur.md`: Übersicht der deutschen Tabellen und Spalten für die Studienarbeit.

### Eigene Daten aus Version 02 übernehmen

Wenn du seit Version 02 keine Daten gespeichert oder bearbeitet hast, kannst du mit der enthaltenen Datenbank direkt starten.

Andernfalls: Anwendung und DB Browser schließen. Im neuen Hauptordner eine Eingabeaufforderung öffnen. Den Pfad zur gesicherten alten Datei im folgenden Befehl ersetzen:

```bat
py -3 01_Database\datenbank_umstellen.py "C:\Pfad\zur\alten\automotive_industry_companies.db" "01_Database\unternehmen_uebernommen.db"
```

Das Skript schreibt ausschließlich eine neue Datei und prüft Integrität, Fremdschlüssel und Datensatzanzahlen. Wenn die Zieldatei bereits existiert, wird abgebrochen. Nach erfolgreicher Übernahme die mitgelieferte `unternehmen_automobilbranche.db` als Sicherung aus dem Ordner verschieben; anschließend `unternehmen_uebernommen.db` in `unternehmen_automobilbranche.db` umbenennen. Keine laufende Anwendung während des Dateiaustauschs. Das Skript erwartet die Tabellenstruktur von Version 02; beliebige ältere Datenbanken werden nicht automatisch migriert.

## Karte, Freigabe und Veröffentlichung

- Der normale Export `03_Data_Export/Start_Export_Windows.bat` erstellt `public/unternehmen.geojson` nur mit freigegebenen Unternehmen und gültigen Koordinaten. Alle mitgelieferten Testunternehmen sind ungeprüft: der normale Export ist daher zunächst leer.
- `03_Data_Export/Start_Testexport_Windows.bat` erstellt `local_preview/unternehmen.geojson` mit kartierbaren ungeprüften Testdaten. Nur lokal oder in einer geeigneten nicht öffentlichen Testkarte verwenden. Der Ordner wird nicht veröffentlicht.
- Die deutschen GeoJSON-Sachattribute werden ausgegeben; die bisherigen englischen Sachattribut-Schlüssel zusätzlich als Kompatibilitätsnamen für bestehende uMap-Informationsfenster und Filter. Die standardisierten GeoJSON-Schlüssel bleiben unverändert. Übersetzte Klassifikationswerte können eine Anpassung bereits eingestellter Filterwerte erfordern.
- `.github/workflows/deploy.yml` verwendet den regulären Export. GitHub-Deployment und uMap nicht in diesem Schritt ändern. Noch nicht hochladen: die öffentliche Karte könnte sonst aufgrund fehlender Freigaben leer werden.
- Öffentliches Repository: auch ungeprüfte Daten und Prüfnotizen sind öffentlich lesbar, wenn hochgeladen. Keine vertraulichen Informationen und keine Zugangsdaten speichern.

## Noch offen

Standortbezogene Klassifikationen, Stammdatenverwaltung und Löschung zentraler Quellen, Sicherungsfunktion in der Oberfläche, GitHub-Synchronisierung und Veröffentlichung per Oberfläche bleiben spätere Arbeitsschritte. Die Einteilung in 9 Hauptkategorien, 17 Unterkategorien und 9 Rollen ist weiterhin vorläufig. Keine zusätzlichen Tabellen; die Quellenverknüpfung wurde um `datenfeld` erweitert. Die Datenbanktrigger decken nicht sämtliche möglichen direkten SQL-Änderungen ab; insbesondere kein manipulationssicherer Freigabeverlauf und keine Nutzeranmeldung in Streamlit.

## Tests

`py -3 -m unittest discover -s tests -v` im Hauptverzeichnis prüft auf Datenbankkopien: deutsche Tabellen, Integrität, feldbezogene Quellen, Migration mit Sicherung, SQL-Wiederherstellung, Datenspeicherung, Freigabe und Rücksetzung, GeoJSON-Export zentrale Quellenbearbeitung mit Erhalt der Verknüpfungen, Aktualisierung bestehender Unternehmen, Erhalt aller vier Statuswerte in der Datenpflege, direkte manuelle Freigabe, atomare Prüfentscheidung, Speichern und Verwenden des bearbeiteten Rechercheauftrags sowie simulierte KI-Antworten über Chat Completions ohne Websuche. Die Tests schreiben nicht in die ausgelieferte Originaldatenbank. Keine echten API-Schlüssel enthalten. Tatsächliche THKI-Anfragen, Streamlit im Browser und GitHub-/uMap-Veröffentlichung konnten in der Entwicklungsumgebung nicht live getestet werden.

Dokumentation:
- https://www.th-koeln.de/hochschule/thki_112385.php
- https://help.itc.rwth-aachen.de/service/1808737e10424937b76e564ed15d8028/article/4f07ebbbc8c4477a8db9baa441494941/
- https://docs.streamlit.io/develop/api-reference/layout/st.tabs
