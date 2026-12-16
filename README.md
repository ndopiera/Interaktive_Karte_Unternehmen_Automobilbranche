# Unternehmenskarte Automobilbranche – Unternehmensverwaltung

Lokal ausführbare Unternehmensverwaltung, Version 16. Die unten aufgeführten älteren Versionsabschnitte dokumentieren die Entwicklung; bei Abweichungen gilt Version 16. Die Datenbank, SQL-Dateien, Datenbankzugriffe, Ausgabedateien, Verwaltungsoberfläche und KI-Abfrage wurden aufeinander abgestimmt.

## Start unter Windows

1. Bisherige Anwendung und DB Browser schließen. Alte Datenbank separat sichern, insbesondere wenn bereits eigene Unternehmen erfasst wurden.
2. ZIP zunächst separat entpacken. Die Programmdateien in den Hauptordner des bestehenden GitHub-Desktop-Repositorys übernehmen (nicht den äußeren ZIP-Ordner hineinlegen). Eigene Datenbank, lokale KI-Anweisungen und den vorhandenen `.git`-Ordner unbedingt erhalten. Für die reine Dateneingabe ist auch ein separater Ordner möglich; Veröffentlichung benötigt das geklonte Repository.
3. Python 3.11 oder 3.12 installieren, falls noch nicht vorhanden (https://www.python.org/downloads/).
4. `02_Data_Management/Start_Windows.bat` öffnen. Das Skript richtet eine kurze, lokale virtuelle Python-Umgebung unter `%LOCALAPPDATA%\AutoKarte\venv` außerhalb des Git-Repositorys ein, installiert die Abhängigkeiten, prüft die DLL-Importe und startet Streamlit lokal. Bei Bedarf http://localhost:8501 im Browser öffnen.
5. In **Dateneingabe** entweder die Felder manuell ausfüllen oder nach Einrichten von THKI den Unternehmensnamen eingeben und **Mit KI ausfüllen** anklicken.

## KI-Wissensabfrage über THKI

- Unter **Systemverwaltung → KI** den Schlüssel direkt eintragen, optional im Windows-Anmeldeinformationsspeicher speichern und **THKI-Schlüssel speichern** wählen. Dann die Modellliste abrufen. Das Modell aus der Liste auswählen. Nur bei aktivierter Option **Modellauswahl manuell überschreiben** erscheint ein zusätzliches Feld für die exakte Modell-ID. Ein leeres Feld verwendet weiterhin das ausgewählte Modell. Schlüssel nicht in GitHub speichern oder weitergeben. Alternativ lokal die Umgebungsvariable `THKI_API_KEY` setzen.
- **Kurze KI-Testanfrage** prüft eine tatsächliche Modellantwort (nicht nur die Modellliste). Die gemessene Wartezeit wird angezeigt. Ein kleines Chatmodell ohne langes Schlussfolgern ausprobieren, sofern im Hochschulzugang verfügbar.
- Unternehmensnamen eingeben und **Mit KI ausfüllen** anklicken. Der Vorschlag ersetzt den aktuellen Entwurf, aber keine gespeicherten Unternehmen. Es wird nur `/chat/completions` angesprochen; kein Suchwerkzeug, keine Websuche und keine Pflichtquellen. Die Anfrage enthält den Namen und einen kompakten Katalog gültiger Klassifikationen. Die KI gibt ein kurzes JSON-Objekt zurück. Keine direkte Datenbankschreiboperation.
- Die Abfrage nutzt ausschließlich das Modellwissen. **Sie erfordert weiterhin eine Internetverbindung zur Hochschul-API.** Sie führt jedoch keine Internetrecherche durch. Ergebnisse sind möglicherweise unzutreffend, veraltet oder unvollständig. Die KI soll mögliche Quellen zu einzelnen Angaben vorschlagen. Diese sind ohne Websuche ungeprüft und können erfunden sein. Koordinaten werden nicht vorgeschlagen. Auch vorgeschlagene Webseiten, Adressen und Beschäftigtenzahlen sind ungeprüft.
- Zeitlimit je Netzwerkoperation: 60 Sekunden voreingestellt (30/60/90/120 Sekunden wählbar). Keine automatischen Wiederholungen durch die Anwendung. Das ist kein garantiertes maximales Gesamtzeitlimit; Netz- und Serverlaufzeit können abweichen. Bei Fehler bleibt der bisherige Entwurf erhalten. Bei HTTP 403 Modellberechtigungen prüfen; bei 429 Kontingent prüfen. Modellliste allein beweist keine Berechtigung für eine Modellanfrage.

## Registerkarten

Die Oberfläche ist zweistufig gegliedert:

- **Unternehmensverwaltung:** Übersicht, Dateneingabe, Datenfreigabe, Datenpflege und Quellenübersicht.
- **Veröffentlichung:** Exportvorschau, Git Commit & Push und Kartenaktualisierung.
- **Systemverwaltung:** KI, Klassifikationen (Definitionen) und Datensicherung.

Die Registerkarten behalten ihre bisherigen Funktionen und Entwürfe. Die Klassifikationsdefinitionen sind nun unter Systemverwaltung → Klassifikationen separat einsehbar.


1. **Dateneingabe:** Manuelle Eingabe oder Mit KI ausfüllen, Unternehmensinformationen einschließlich Größe, Klassifikation, mehrere Standorte mit Kartenvorschau und gemeinsame Speicherung. Quellen sind freiwillig direkt an den jeweiligen Feldern und ausgewählten Klassifikationen hinterlegbar. **Alles löschen** verwirft nach Bestätigung ausschließlich den aktuellen Entwurf; gespeicherte Unternehmen bleiben unverändert. Speichern erfolgt erst nach Bestätigung; KI-gestützte neue Datensätze erhalten `ausstehend`; bei rein manueller Erfassung ist die direkte Freigabe mit Prüfbestätigung, Kürzel, mindestens einer Quellenverknüpfung und einem kartierbaren Standort möglich.
2. **Datenfreigabe:** Nach Status und Unternehmensname filtern, Daten und Quellen prüfen, Die Daten erscheinen im selben Formular wie in der Dateneingabe, zunächst schreibgeschützt. Über **Bearbeitungsmodus aktivieren** können sie geändert werden. Am Ende stehen vier Statusknöpfe (Zur Prüfung, Freigeben, Ablehnen, Sperren). Änderungen und Statusentscheidung werden gemeinsam gespeichert; alternativ nur Änderungen mit unverändertem Status speichern. Standardmäßig werden ausstehende Unternehmen angezeigt; ohne Statusauswahl alle. Freigabe erfordert mindestens eine Quellenverknüpfung, mindestens einen kartierbaren Standort und die Bestätigung der menschlichen Prüfung.
3. **Datenpflege:** Unternehmen suchen, auswählen und direkt in dieser Registerkarte öffnen, vollständig bearbeiten und speichern (Stammdaten, Standorte, Klassifikationen, Quellenverknüpfungen). Die Dateneingabe besitzt einen unabhängigen Entwurf. Nach dem Speichern bleibt das bearbeitete Unternehmen geöffnet. Änderungen in der Datenpflege behalten den bestehenden Freigabestatus sowie Prüfvermerke bei. Bei einer erforderlichen erneuten Prüfung den Status in Datenfreigabe bewusst ändern. Direkte SQL-Änderungen und zentrale Quellenänderungen behalten die bisherige automatische Rücksetzung bei. Beim Wechsel auf einen anderen Datensatz wird vor dem Verwerfen der offenen Eingaben nachgefragt.
4. **Quellenübersicht:** Alle Quellen mit Titel, URL, bibliografischen Angaben und Anzahl ihrer Verknüpfungen. Suche nach Titel, URL, Autor und Herausgeber. Eine ausgewählte Quelle zeigt die konkreten Informationsnachweise. Unter **Quelle bearbeiten** können URL, Titel, Autor, Herausgeber, Veröffentlichungs- und Abrufdatum sowie Notizen zentral geändert werden. Quellen-ID und alle Verknüpfungen bleiben bestehen. Die Änderung muss bestätigt werden; bei Änderungen werden betroffene bereits freigegebene Unternehmen erneut zur Prüfung vorgemerkt.
5. **Übersicht:** Kennzahlen zum Datenbestand und Tabelle aller Unternehmen mit Freigabestatus.

6. **KI:** THKI-Schlüssel, Modellliste, Modellauswahl, Verbindungstest und Zeitlimit. Die Systemanweisung und der dynamische Klassifikationskatalog sind einsehbar. Der zuletzt gesendete Rechercheauftrag (auch bei API-Fehler) kann als JSON heruntergeladen werden. Die Vorschau und tatsächliche Anfrage verwenden dieselbe Funktion. API-Schlüssel werden nicht im angezeigten Auftrag gespeichert. Die inhaltlichen Rechercheanweisungen sind bearbeitbar und über **Rechercheauftrag speichern** dauerhaft lokal speicherbar (`02_Data_Management/rechercheanweisung_lokal.txt`). Die Standardanweisung kann wiederhergestellt werden. Das technische JSON-Ausgabeformat und die dynamischen Klassifikationen bleiben fest vorgegeben. Die vollständige aktive Anweisung ist zusätzlich einsehbar. Die lokale Datei ist von Git ausgeschlossen; bei einem Versionswechsel kann sie separat übernommen werden.

7. **Veröffentlichung:** Repository und Branch aus lokalem Git automatisch erkennen, Exportvorschau erstellen, Commit-Nachricht eingeben und Datenbank committen sowie pushen. GitHub Actions startet automatisch bei einem Push mit Datenbankänderung auf main. Nur freigegebene Standorte werden über GitHub Pages veröffentlicht. Vor dem Commit wird eine lokale Sicherung erstellt. Workflow-Status auf GitHub einsehen.
8. **Datensicherung:** Vollständige lokale SQLite-Sicherung erstellen, vorhandene Sicherungen anzeigen und herunterladen. Die Sicherung enthält alle gespeicherten Daten, nicht nur freigegebene.

Die bisherige Seitenleiste entfällt. Die KI-Anfrage wird nur durch einen ausdrücklichen Klick ausgelöst. Die KI-Hinweise werden in dieser Version nicht als separate Herkunftshistorie in der Datenbank gespeichert.

### Eigene Daten aus Version 03 bis 09 übernehmen

1. Beide Anwendungen sowie DB Browser schließen.
2. Die eigene bisherige Datenbank `01_Database/unternehmen_automobilbranche.db` separat sichern.
3. Die mitgelieferte Datenbank ebenfalls separat sichern und durch die eigene Datenbank ersetzen.
4. Anwendung starten. Bei Version 05 bis 09 ist keine Datenbankmigration erforderlich. Bei Version 03/04 wird die zusätzliche optionale Spalte `datenfeld` der Tabelle `quellenverknuepfung` einmalig ergänzt. Vor der Änderung erzeugt die Anwendung eine Sicherung im Ordner `01_Database/backups/`.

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
- `.github/workflows/deploy.yml` verwendet ausschließlich den regulären Export. Ab Version 10 startet die Veröffentlichung automatisch bei einem Push auf main, sofern die Datenbankdatei geändert wurde. Ein manueller Start (`workflow_dispatch`) bleibt möglich. Der Workflow prüft optional die erwartete Datenbank-Dateiprüfsumme, kontrolliert die Freigabe und veröffentlicht nur die neu erzeugte GeoJSON-Datei. Ein leerer Export wird ohne ausdrückliche Bestätigung abgebrochen.
- Öffentliches Repository: auch ungeprüfte Daten und Prüfnotizen sind öffentlich lesbar, wenn hochgeladen. Keine vertraulichen Informationen und keine Zugangsdaten speichern.

## Veröffentlichung über lokales Git (Version 10)

### Einmalige Einrichtung

1. Eigene bisherige Datenbank und gegebenenfalls `02_Data_Management/rechercheanweisung_lokal.txt` separat sichern. Die eigene deutsche Datenbank der Version 09 oder 10 kann übernommen werden; Version 11 ergänzt beim Start leere Klassifikationsdefinitionen und Recycling automatisch nach einer Sicherung. Die mitgelieferten 36 Testunternehmen nicht anstelle der eigenen Daten verwenden.
2. In GitHub Desktop das bestehende Repository öffnen, Fetch/Pull origin durchführen und Konflikte manuell lösen. Programmdateien der Version 10 einschließlich `.github/workflows/deploy.yml`, `03_Data_Export/export_geojson.py`, `02_Data_Management/` und `.gitignore` in den Hauptordner übernehmen. Den vorhandenen `.git`-Ordner, die eigene Datenbank und lokale Einstellungen beibehalten. Alte, nicht mehr verwendete Export-Workflows deaktivieren. Eventuelle frühere Testexporte im öffentlichen Ordner kontrollieren. GitHub Pages veröffentlicht nur die neu erzeugte Datei aus dem Workflow-Artefakt.
3. Programmdateien einmalig über GitHub Desktop committen und nach `main` pushen. GitHub Settings → Pages → Build and deployment → Source: GitHub Actions wählen. Der Workflow muss aktiv sein.
4. Git muss lokal verfügbar sein. Die Anwendung sucht Git im PATH, in üblichen Windows-Installationsordnern und im mit GitHub Desktop gelieferten Git. Bei Bedarf Git für Windows (https://git-scm.com/download/win) einschließlich Git Credential Manager installieren. GitHub Desktop und die Kommandozeile teilen nicht zwingend dieselbe Authentifizierung. Falls Fetch/Push fehlschlägt, einmalig Git Credential Manager für das Repository anmelden (beispielsweise `git fetch` in einem normalen Terminal ausführen und die Anmeldung abschließen). Bei SSH muss der SSH-Zugang bereits eingerichtet sein. Seit Version 14 kann alternativ ein GitHub-PAT unter Systemverwaltung → GitHub hinterlegt werden; seit Version 15 ist diese Variante für HTTPS-origin voreingestellt. Der THKI-Schlüssel bleibt separat im KI-Tab. Die Anwendung öffnet keine interaktiven Anmeldedialoge. Git-Benutzername und E-Mail müssen für Commits konfiguriert sein.

### Regulärer Ablauf

- Vor Bearbeitung den gemeinsamen Datenstand mit GitHub Desktop abgleichen; SQLite-Binärdateien lassen sich nicht automatisch auf Datensatzebene zusammenführen.
- Änderungen in der Verwaltungsoberfläche speichern. Unter **Veröffentlichung** werden Repository und Branch automatisch über `origin` und die aktuelle Git-Konfiguration angezeigt. Nur `main` wird unterstützt. Es muss sich um den Hauptordner des geklonten GitHub-Repositorys handeln.
- **Export vorbereiten** erstellt eine konsistente Vorschau, die nur freigegebene Standorte enthält. Diese kann als GeoJSON heruntergeladen werden. Die Vorschau wird nicht automatisch in Git eingecheckt.
- Commit-Nachricht eingeben, Datenabgleich bestätigen, **Commit & Push – Karte aktualisieren** anklicken. Die Anwendung prüft den Datenbankstand, ruft den aktuellen Remote-Branch ab, stoppt bei fremden oder fehlenden Commits, erstellt eine SQLite-Sicherung und committet ausschließlich die aktuelle Datenbankdatei. Andere vorgemerkte Dateien bleiben unangetastet. Git pusht ohne Force auf origin/main. Bei bereits unverändertem Datenbankstand wird kein Commit erstellt. Ein fehlgeschlagener Push lässt den lokalen Commit bestehen; eine Wiederholung für den passenden einzelnen Datenbank-Commit ist möglich.
- GitHub Actions startet beim Push einer Datenbankänderung, exportiert serverseitig ausschließlich freigegebene Standorte und stellt `unternehmen.geojson` über GitHub Pages bereit. Ein erfolgreicher Push ist noch keine abgeschlossene Veröffentlichung. Den Link **GitHub Actions öffnen** verwenden. Bei Erfolg uMap ggf. neu laden. Die öffentliche GeoJSON-URL bleibt unverändert.

**Leere Karte:** Automatische Veröffentlichung bei null freigegebenen kartierbaren Standorten ist gesperrt. Falls die Karte bewusst geleert werden soll (z. B. nach Sperrung des letzten Standorts), den aktuellen Datenbankstand nach ausdrücklicher Prüfung über GitHub Desktop committen und pushen. Anschließend den Workflow manuell mit `leere_karte=true` starten; der automatische Workflow bricht bei leerem Export ab und lässt die bisherige Karte bestehen. Ebenso kann der Workflow ohne neuen Datenbank-Commit manuell erneut ausgeführt werden.

**Zusammenarbeit:** Es gibt keinen automatischen Pull, Merge, Reset oder Force-Push. Bei abweichendem Remote-Stand bzw. nicht veröffentlichten anderen Commits stoppt die Anwendung. GitHub Desktop bleibt das Werkzeug für Konfliktlösung und Programmänderungen. Die vollständige Datenbank wird versioniert; bei öffentlichem Repository sind auch ungeprüfte Daten und Prüfnotizen einschließlich alter Git-Versionen öffentlich zugänglich. Nur die Kartenansicht wird gefiltert. Keine vertraulichen Daten oder Schlüssel eintragen. Offene SQLite-Journaldateien können die Veröffentlichung blockieren; dann DB Browser bzw. andere Datenbankanwendungen schließen und erneut vorbereiten.

Offizielle Dokumentation: https://git-scm.com/docs/git-commit, https://git-scm.com/docs/git-push, https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow.

## Datensicherung und Wiederherstellung

Unter **Systemverwaltung → Datensicherung** auf **Datenbank sichern** klicken. Die SQLite-Backup-Funktion erstellt eine konsistente Einzeldatei unter `01_Database/backups/` mit Datum, Uhrzeit und eindeutiger Kennung. Integrität und Fremdschlüssel werden geprüft. Die Sicherung enthält alle gespeicherten Daten einschließlich aller Freigabestatus, Standort- und Quellenverknüpfungen. Ungespeicherte Eingaben oder lokale KI-Einstellungen sind nicht Bestandteil der Datenbank. Die Sicherung kann im Tab heruntergeladen werden; `01_Database/backups/` und der alte Ordner `backups/` sind von Git ausgeschlossen. Vor der Veröffentlichung entsteht automatisch eine weitere Sicherung. Regelmäßig eine Kopie auf einem getrennten Datenträger ablegen.

Zur Wiederherstellung Streamlit und DB Browser schließen, die aktuelle Datenbank separat sichern, die Sicherung nach `01_Database` kopieren und in `unternehmen_automobilbranche.db` umbenennen. Keine alte WAL-/SHM-Datei neben der wiederhergestellten Datenbank belassen. Die Anwendung überschreibt oder löscht niemals automatisch eine vorhandene Datenbank. Die Datenbankstruktur wurde in Version 10 nicht geändert.

## Noch offen

Standortbezogene Klassifikationen, Stammdatenverwaltung, Löschung zentraler Quellen und automatischer Download bzw. Zusammenführung fremder Datenbankänderungen bleiben spätere Arbeitsschritte. Die Veröffentlichung über lokales Git und die lokale Datensicherung sind implementiert und mit einem lokalen Git-Testrepository geprüft; echter GitHub- und Streamlit-Livetest stehen aus. Die Einteilung in 9 Hauptkategorien, 17 Unterkategorien und 9 Rollen ist weiterhin vorläufig. Keine zusätzlichen Tabellen; die Quellenverknüpfung wurde um `datenfeld` erweitert. Die Datenbanktrigger decken nicht sämtliche möglichen direkten SQL-Änderungen ab; insbesondere kein manipulationssicherer Freigabeverlauf und keine Nutzeranmeldung in Streamlit.

## Tests

`py -3 -m unittest discover -s tests -v` im Hauptverzeichnis prüft auf Datenbankkopien: deutsche Tabellen, Integrität, feldbezogene Quellen, Migration mit Sicherung, SQL-Wiederherstellung, Datenspeicherung, Freigabe und Rücksetzung, GeoJSON-Export zentrale Quellenbearbeitung mit Erhalt der Verknüpfungen, Aktualisierung bestehender Unternehmen, Erhalt aller vier Statuswerte in der Datenpflege, direkte manuelle Freigabe, atomare Prüfentscheidung, Speichern und Verwenden des bearbeiteten Rechercheauftrags sowie simulierte KI-Antworten über Chat Completions ohne Websuche. Die Tests schreiben nicht in die ausgelieferte Originaldatenbank. Keine echten API-Schlüssel enthalten. Tatsächliche THKI-Anfragen, Streamlit im Browser und GitHub-/uMap-Veröffentlichung konnten in der Entwicklungsumgebung nicht live getestet werden.

Dokumentation:
- https://www.th-koeln.de/hochschule/thki_112385.php
- https://help.itc.rwth-aachen.de/service/1808737e10424937b76e564ed15d8028/article/4f07ebbbc8c4477a8db9baa441494941/
- https://docs.streamlit.io/develop/api-reference/layout/st.tabs


## Version 11 – Klassifikationsdefinitionen und Recycling

- Alle mitgelieferten Lieferkettenrollen (9), Hauptkategorien (10), Unterkategorien (17) und Größenklassen (4) besitzen eine deutsche Arbeitsdefinition. Die neue Hauptkategorie Recycling ist direkt auswählbar; bestehende IDs und Zuordnungen bleiben erhalten. Es wurden keine zusätzlichen Recycling-Unterkategorien angelegt.
- Unter Systemverwaltung → Klassifikationen sind die Stammdaten mit ihren Definitionen einsehbar. Die KI erhält diese Definitionen zusammen mit den verfügbaren IDs bei der nächsten Abfrage; dies kann die Eingabelänge der Anfrage erhöhen. Die definitorische Abgrenzung ist projektspezifisch und nicht als amtliche Klassifikation zu verstehen.
- Eigene Datenbank vor dem Kopieren der Programmdateien sichern und beibehalten. Beim Start wird die vorhandene deutsche Datenbank automatisch und wiederholbar aktualisiert. Nur fehlende Definitionen der bekannten Stammdaten werden ergänzt; eigene bereits ausgefüllte Definitionen werden nicht überschrieben. Recycling erhält die nächste freie ID, falls die Kategorie noch nicht vorhanden ist (im Lieferzustand ID 10). Selbst angelegte zusätzliche Klassifikationswerte werden nicht verändert.
- Alternativ kann `01_Database/klassifikationen_aktualisieren.sql` nach einer Sicherung im DB Browser für SQLite ausgeführt werden. Danach Änderungen schreiben und die Anwendung neu starten. Die Spalten und Tabellen wurden nicht geändert. Die vollständige SQL-Sicherung enthält den aktualisierten Lieferzustand.
- Die Definitionen sind in `01_Database/Datenbankstruktur.md` dokumentiert. Bestehende Unternehmen werden nicht automatisch neu klassifiziert, auch der Freigabestatus bleibt unverändert. Veröffentlichung und Git-Integration bleiben wie in Version 10.


## Version 12 – Navigation und Datensicherung

- Drei Hauptregisterkarten mit den oben beschriebenen Unterregistern. Die Veröffentlichung benötigt keine weitere Unterregisterkarte. KI-Einstellungen werden weiterhin vor dem Eingabeformular ausgewertet, damit die Abfragen auch bei verborgenem KI-Tab funktionieren.
- Neue manuelle Sicherungen und automatische Sicherungen vor Veröffentlichungen, Schema- und Klassifikationsupdates liegen unter `01_Database/backups/`. Der Ordner wird bei Bedarf automatisch erstellt. Alte Sicherungen im bisherigen `backups/`-Ordner werden nicht verschoben oder gelöscht. Die Datensicherungsübersicht zeigt beide Speicherorte und erlaubt den Download aus beiden Ordnern. Alte Sicherungen können bei geschlossener Anwendung manuell verschoben werden, sofern keine gleichnamige Datei überschrieben wird.
- Beide Sicherungsordner sind von Git ausgeschlossen. Bereits in Git eingecheckte Dateien werden durch `.gitignore` nicht nachträglich entfernt. Keine Backups absichtlich committen.
- Die mitgelieferte Datenbank und das Schema sind gegenüber Version 11 unverändert. Beim Update die eigene Datenbank, lokale KI-Anweisungen, vorhandene Backups und den `.git`-Ordner erhalten.


## Version 13 – Windows-Pfadlängen

Bei tief verschachtelten Repository-Pfaden (z. B. OneDrive) kann der Import von `pyarrow._compute` mit einem DLL-Pfadlängenfehler scheitern. Die neue `02_Data_Management/Start_Windows.bat` nutzt deshalb `%LOCALAPPDATA%\AutoKarte\venv` statt der bisherigen `.venv` im Repository. Die Anwendung wird weiterhin aus dem ursprünglichen Repository gestartet. Die Umgebung wird pro Windows-Benutzer für diese Anwendung gemeinsam genutzt. Beim ersten Start werden die Pakete neu installiert; Internetzugang ist erforderlich. Vor dem Streamlit-Start werden `pandas`, `pyarrow.compute` und `streamlit` testweise importiert.

Für das Update von Version 12 reicht es aus, die Anwendung zu beenden und die neue Startdatei zu übernehmen. Die alte `.venv` kann nach erfolgreichem Neustart optional gelöscht werden, sofern sie ausschließlich zu dieser Anwendung gehört. Sie wird nicht mehr verwendet und bleibt von Git ausgeschlossen. Die Datenbank, lokale KI-Anweisungen, Sicherungen und das Repository bleiben unverändert. Falls auch die neue Umgebung nicht funktioniert, bitte den vollständigen Fehler aus dem Startfenster prüfen. Die Änderung wurde nicht auf Windows ausgeführt.

## Version 14 – GitHub-Authentifizierung und erneuter Push

Die bisherige lokale Git-Integration bleibt erhalten. Unter **Systemverwaltung → GitHub** wird das Repository automatisch aus `origin` erkannt. Zwei Anmeldeverfahren stehen zur Verfügung:

- **Lokale Git-Anmeldung:** vorhandene Git-Zugangsdaten (Git Credential Manager oder SSH), wie bisher. Die Anwendung öffnet keine interaktiven Login-Dialoge. Bei Bedarf GitHub Desktop bzw. die Git-Kommandozeile zur Anmeldung verwenden.
- **GitHub-Token:** einen Fine-grained Personal Access Token unter https://github.com/settings/personal-access-tokens/new erstellen. Nur das eigene Karten-Repository auswählen; Repository permission **Contents: Read and write**, Metadata read-only. Actions-Schreibrechte sind nicht erforderlich, weil der bestehende Workflow auf einen Push der Datenbankdatei reagiert. Organisationsrichtlinien, Branch-Schutz und Ablaufdatum beachten. Der Token-Modus setzt ein HTTPS-Remote auf `github.com` ohne eingebettete Zugangsdaten voraus. Für SSH die lokale Anmeldung nutzen.

Token eingeben, optional **Token im Windows-Anmeldeinformationsspeicher speichern** aktivieren und **GitHub-Einstellungen speichern** wählen. Ohne Häkchen ist der Token nur für die Streamlit-Sitzung gültig. Unter Windows speichert die Anwendung den Token ausschließlich im Windows Credential Locker (Keyring), getrennt pro Repository; beim Neustart wird ein dort gespeicherter Token automatisch aktiviert. Außerhalb von Windows ist nur Sitzungsspeicherung verfügbar. Ein leer gelassenes Token-Feld behält den bereits aktiven Token. Beim Speichern der lokalen Git-Anmeldung wird der in dieser Anwendung hinterlegte Token entfernt; die regulären Git-Credential-Manager-Zugangsdaten bleiben unberührt. Es wird keine Klartext-Datei geschrieben, kein Token in die Remote-URL eingefügt und kein Git-Konfigurationswert dauerhaft verändert. Der Netzwerkprozess erhält den Token über eine temporäre Umgebungsvariable und einen Git-Credential-Helper; ausschließlich vertrauenswürdige lokale Repositorys und Git-Installationen verwenden. Der Token wird nicht in den Commit, die SQLite-Datenbank oder die ZIP geschrieben. Bei Verdacht auf Verlust den Token auf GitHub widerrufen.

**Verbindung überprüfen (Push-Trockenlauf)** führt `git push --dry-run` aus, ohne den Remote-Branch zu ändern. Dies ist ein Test des Git-Push-Wegs, keine Garantie für alle serverseitigen Regeln eines echten Pushs. Bei Fehlern werden bereinigte Git-Meldungen angezeigt. Die Zahl der nicht übertragenen/fehlenden Commits basiert zunächst auf dem zuletzt lokal bekannten `origin/main`, wird vor dem eigentlichen Push durch Fetch neu überprüft.

### Bereits fehlgeschlagener Push (z. B. Commit cc317c63cdeb)

1. Streamlit beenden und die eigene Datenbank sowie den `.git`-Ordner beibehalten. Die neuen Programmdateien in das bestehende Repository übernehmen. **Noch keinen weiteren Commit erstellen**, solange ein einzelner Datenbank-Commit aussteht; sonst kann die Schutzprüfung die Wiederholung blockieren. Der Workflow und die Datenbankstruktur sind gegenüber Version 13 unverändert.
2. `02_Data_Management/Start_Windows.bat` starten. Diese installiert die zusätzliche Windows-Abhängigkeit `keyring` automatisch in die bereits verwendete externe Python-Umgebung.
3. Unter Systemverwaltung → GitHub die gewünschte Anmeldung speichern und den Push-Trockenlauf testen.
4. Unter Veröffentlichung den unveränderten Datenbankstand erneut vorbereiten und den Datenabgleich bestätigen. **Vorhandenen Datenbank-Commit erneut pushen** anklicken. Die Anwendung prüft, dass genau ein eigener ausstehender reiner Datenbank-Commit zum geprüften Stand und zum aktuellen Remote-Branch passt. Sie erstellt bei diesem Knopf niemals einen weiteren Commit. Bei veränderter Datenbank, fremden Commits oder Konflikten den Stand in GitHub Desktop klären. Kein Force-Push, Reset oder automatisches Merge.
5. Nach erfolgreichem Push GitHub Actions kontrollieren. Danach können die neuen Programmdateien wie üblich über GitHub Desktop separat committet und gepusht werden.

Die vollständige Datenbank bleibt Git-versioniert und bei öffentlichem Repository öffentlich; der GeoJSON-Export bleibt auf freigegebene Standorte begrenzt. Keine Schlüssel oder vertraulichen Angaben in die Datenbank eintragen. 40 automatisierte Tests einschließlich echter lokaler Git-Vorgänge, Credential-Helper-Aufruf mit synthetischem Token, simulierter Windows-Tresor-Operationen und bereinigter Fehlermeldungen wurden erfolgreich ausgeführt. Echter GitHub-Login, Windows-Tresor und Streamlit-Darstellung sind noch vor Ort zu testen. Keine Datenbankmigration erforderlich.

Dokumentation: https://git-scm.com/docs/gitcredentials, https://docs.github.com/de/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens, https://keyring.readthedocs.io/en/stable/.


## Version 15 – THKI-Schlüssel im Windows-Anmeldeinformationsspeicher

- **Systemverwaltung → KI:** Kästchen **THKI-Schlüssel eingeben / ändern** aktivieren, Schlüssel eingeben, **THKI-Schlüssel im Windows-Anmeldeinformationsspeicher speichern** auswählen und **THKI-Schlüssel speichern** drücken. Unter Windows ist die dauerhafte Speicherung bei Neueingabe vorausgewählt. Ohne Häkchen bleibt der Schlüssel nur in der Sitzung. Nach Neustart wird der hinterlegte Schlüssel automatisch geladen; anschließend wie bisher die Modellliste abrufen und ein Modell wählen. Ein leer gelassenes Eingabefeld behält den aktiven Schlüssel. Die zusätzliche Option zum Entfernen löscht nach Bestätigung sowohl den aktiven Sitzungsschlüssel als auch die Windows-Kopie. Eine extern gesetzte Umgebungsvariable `THKI_API_KEY` bleibt davon unberührt und kann beim nächsten Sitzungsstart erneut geladen werden. Windows-Tresor hat beim Start Vorrang vor der Umgebungsvariable.
- **Systemverwaltung → GitHub:** GitHub-Token ist für geeignete HTTPS-Remotes standardmäßig ausgewählt. Lokale Anmeldung bleibt als Alternative verfügbar. Das Kästchen **GitHub-Token eingeben / ändern** öffnet das ansonsten nicht erzeugte Passwortfeld. Bestehende Windows-Einträge aus Version 14 bleiben nutzbar. Ohne gespeicherten oder aktivierten Token sind Netzwerkveröffentlichung und Push-Trockenlauf im Token-Modus gesperrt; es wird nicht stillschweigend die lokale Anmeldung verwendet. Nach erfolgreicher Einrichtung kann der Push aus Streamlit erfolgen, ohne GitHub Desktop zu öffnen. Die Git-Konfiguration, Remote-URL und Datenbank bleiben unverändert.
- **Browser:** Normale einzeilige Sachdateneingaben verwenden `autocomplete=off`. Nur die beiden explizit geöffneten Token-Felder sind Passwortfelder (`autocomplete=new-password`); nach erfolgreichem Speichern werden diese wieder entfernt. Chrome kann Autocomplete-Hinweise ignorieren und trotzdem das Speichern von Zugangsdaten anbieten. Die Anwendung kann das nicht vollständig erzwingen. Falls nötig, bei einer Chrome-Abfrage für die lokale Anwendungsadresse „Nie“ wählen. Windows-Anmeldeinformationsspeicher ist unabhängig von Chrome.
- Windows-Einträge: THKI `AutoKarte-THKI-API` / `chat.kiconnect.nrw`, GitHub wie zuvor `AutoKarte-GitHub-PAT` / Repository. Keine Schlüssel in Datenbank, Repository, Backups oder ZIP; die Anwendung nutzt explizit das Windows-Keyring-Backend, keinen Klartext-Ersatzspeicher. Außerhalb von Windows nur Sitzungsspeicherung (oder externe THKI-Umgebungsvariable). Die Windows-Einträge sind an das jeweilige Benutzerkonto gebunden.
- Datenbank, Klassifikationen, Workflow und Export gegenüber Version 14 unverändert. Eigene Datenbank und lokale Rechercheanweisung bei Übernahme erhalten. Tests nutzen ausschließlich synthetische Zugangsdaten. Windows-Tresor, Chrome-Verhalten und echte Netzwerkverbindungen sind vor Ort zu testen.


## Version 16 – Direkte Token-Eingabe und vollständige Systemanweisung

- **Systemverwaltung → GitHub:** ausschließlich Token-Authentifizierung in der Oberfläche. Repository und Branch werden weiterhin automatisch erkannt. Es muss ein HTTPS-origin auf github.com ohne eingebettete Zugangsdaten sein; bei SSH origin einmalig auf HTTPS umstellen. Ohne aktiven Token kein Push oder Push-Trockenlauf. Das Eingabefeld ist direkt sichtbar; der vorhandene Token wird nicht angezeigt und ein leeres Feld behält ihn beim Speichern. Die optionale Windows-Speicherung ist bei Neueingabe unter Windows vorausgewählt. Bestehende Windows-Einträge bleiben nutzbar. Es gibt eine bestätigte Löschfunktion. Git selbst wird weiterhin für Commit und Push verwendet. GitHub Desktop muss nicht geöffnet sein.
- **Systemverwaltung → KI:** direkt sichtbares Schlüssel-Eingabefeld; Link „THKI-API-Schlüssel erstellen“ öffnet https://chat.kiconnect.nrw/app. Dort Profil → API-Schlüsselverwaltung öffnen. Schlüssel selbst erstellen und in der Anwendung speichern. Windows-Speicherung wie zuvor. Die Bestätigung für das Löschen und die optionale dauerhafte Speicherung bleiben bewusst bestehen. Chrome kann weiterhin Passwort-Speicherabfragen zeigen; normale Texteingaben bleiben mit autocomplete=off gekennzeichnet.
- **Systemanweisung:** ein einziges bearbeitbares Textfeld enthält die gesamte tatsächlich an THKI gesendete Systemnachricht, einschließlich des JSON-Beispiels. Gespeichert in `02_Data_Management/systemanweisung_lokal.txt` (von Git ausgeschlossen). Eine vorhandene `rechercheanweisung_lokal.txt` aus früheren Versionen wird beim ersten Laden mit den bisherigen Ausgaberegeln und dem JSON-Beispiel ergänzt; die alte Datei bleibt unverändert. Nach dem Speichern hat die neue Datei Vorrang. „Standardanweisung wiederherstellen“ stellt die vollständige Standardanweisung wieder her. Unternehmensname und Klassifikationskatalog bleiben als separate dynamische User-Nachricht erhalten. Keine versteckten Zusätze zur Systemanweisung. Das JSON-Ausgabeformat sollte beibehalten werden; der Python-Parser, die Koordinatenbereinigung, die manuelle Quellenprüfung und die Freigabevalidierung bleiben unabhängig davon aktiv. Unpassende KI-Antworten werden weiterhin abgewiesen. Keine Zugangsdaten in Anweisungen schreiben. Beide lokalen Anweisungsdateien beim Update erhalten.
- **Veröffentlichung:** Die Exportvorschau enthält zusätzlich eine Liste der tatsächlich exportierten Unternehmen und Standorte mit Koordinaten. Der Exportcode und die Filterregeln bleiben unverändert. Wenn die GeoJSON-Datei mehrere Features enthält, aber uMap nur einen Marker anzeigt, Filter zurücksetzen, Kartenebenen und Kartenausschnitt prüfen. Externe Datenquelle statt einmaligem Import verwenden, Format GeoJSON, ggf. Cache aktualisieren. Die Datei enthält ausschließlich freigegebene Standorte mit gültigen Koordinaten; vollständige Datenbank bei öffentlichem Repository weiterhin öffentlich. Testdatensätze vor öffentlicher Freigabe prüfen.
- Datenbank, Schema und Workflow bleiben unverändert. Windows-Tresor, echte GitHub- und THKI-Anfragen sowie Browserdarstellung vor Ort prüfen.
