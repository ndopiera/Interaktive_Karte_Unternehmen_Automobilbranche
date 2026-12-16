# Datenbankstruktur

Deutsche SQL-Bezeichner; ASCII-Umschreibung der Umlaute. Primär- und Fremdschlüssel, Integritätsbedingungen und Auslöser sind vollständig in `schema.sql` definiert.

| Tabelle | Spalten (Datentyp) | Datensätze im Lieferzustand |
|---|---|---:|
| `hauptkategorie` | `hauptkategorie_id` (INTEGER) PK, `name` (TEXT), `definition` (TEXT) | 10 |
| `lieferkettenrolle` | `rollen_id` (INTEGER) PK, `name` (TEXT), `definition` (TEXT) | 9 |
| `quelle` | `quellen_id` (INTEGER) PK, `url` (TEXT), `titel` (TEXT), `autor` (TEXT), `herausgeber` (TEXT), `veroeffentlicht_am` (TEXT), `abgerufen_am` (TEXT), `notizen` (TEXT) | 41 |
| `quellenverknuepfung` | `verknuepfung_id` (INTEGER) PK, `quellen_id` (INTEGER), `informationsart` (TEXT), `unternehmen_id` (INTEGER), `standort_id` (INTEGER), `groessen_id` (INTEGER), `rollen_id` (INTEGER), `hauptkategorie_id` (INTEGER), `unterkategorie_id` (INTEGER), `belegnotiz` (TEXT), `datenfeld` (TEXT, optional) | 62 |
| `standort` | `standort_id` (INTEGER) PK, `unternehmen_id` (INTEGER), `strasse_hausnummer` (TEXT), `adresszusatz` (TEXT), `postleitzahl` (TEXT), `ort` (TEXT), `bundesland_region` (TEXT), `laendercode` (TEXT), `breitengrad` (REAL), `laengengrad` (REAL), `beschaeftigtenzahl` (INTEGER) | 36 |
| `unterkategorie` | `unterkategorie_id` (INTEGER) PK, `hauptkategorie_id` (INTEGER), `name` (TEXT), `definition` (TEXT) | 17 |
| `unternehmen` | `unternehmen_id` (INTEGER) PK, `name` (TEXT), `webseite` (TEXT), `beschreibung` (TEXT), `groessen_id` (INTEGER), `beschaeftigtenzahl` (INTEGER), `freigabestatus` (TEXT), `geprueft_von` (TEXT), `geprueft_am` (TEXT), `pruefnotiz` (TEXT) | 36 |
| `unternehmen_hauptkategorie` | `unternehmen_id` (INTEGER) PK, `hauptkategorie_id` (INTEGER) PK | 64 |
| `unternehmen_lieferkettenrolle` | `unternehmen_id` (INTEGER) PK, `rollen_id` (INTEGER) PK | 35 |
| `unternehmen_unterkategorie` | `unternehmen_id` (INTEGER) PK, `unterkategorie_id` (INTEGER) PK | 50 |
| `unternehmensgroesse` | `groessen_id` (INTEGER) PK, `name` (TEXT), `definition` (TEXT), `beschaeftigte_min` (INTEGER, optional), `beschaeftigte_max` (INTEGER, optional) | 4 |

## Bearbeitbare Größenklassen (ab Version 17)

`beschaeftigte_min` und `beschaeftigte_max` sind inklusive Grenzen. `beschaeftigte_max=NULL` bei gesetztem Minimum bedeutet unbegrenzt; beide NULL bedeuten keine automatische Zuordnung. Die Anwendung verhindert überlappende Bereiche und widersprüchliche Änderungen an vorhandenen Unternehmenszuordnungen. Beim Update werden die ursprünglichen vier Intervalle nach einer lokalen Datensicherung einmalig übernommen. Alle Stammdaten sind über Systemverwaltung → Klassifikationen ergänzbar und bearbeitbar; IDs, Belege und Freigabestatus bleiben erhalten. Die Tabellenzahl bleibt unverändert. Das ER-Diagramm muss um beide Spalten ergänzt werden.

## Feldbezogene Quellenverknüpfungen

`datenfeld` bezeichnet optional die konkret belegte Spalte. Die zulässigen Werte hängen von `informationsart` ab. `NULL` steht für einen allgemeinen Nachweis; ältere Verknüpfungen bleiben damit unverändert gültig. Mehrere Quellen können dasselbe Datenfeld belegen; eine Quelle kann mehrere Felder und Unternehmen belegen.

## Freigabestatus

- `ausstehend` – Überprüfung ausstehend
- `freigegeben` – Freigegeben
- `abgelehnt` – Abgelehnt
- `gesperrt` – Gesperrt

## Klassifikationen

Die folgenden projektbezogenen Arbeitsdefinitionen dienen der Zuordnung in der Unternehmenskarte. Sie sind keine amtliche Branchenklassifikation. Die Größenklassen verwenden ausschließlich die Beschäftigtenschwellen in Anlehnung an die Empfehlung 2003/361/EG, ohne Umsatz-, Bilanz- oder Beteiligungskriterien.

### Lieferkettenrollen

| ID | Bezeichnung | Definition |
|---:|---|---|
| 1 | Fahrzeughersteller | Unternehmen, das vollständige Fahrzeuge unter eigener Verantwortung entwickelt und/oder herstellt und als Fahrzeughersteller auftritt. |
| 2 | Zulieferer erster Stufe | Unternehmen, das Komponenten, Systeme oder produktbezogene Leistungen unmittelbar an einen Fahrzeughersteller liefert. |
| 3 | Zulieferer zweiter Stufe | Unternehmen, das Komponenten, Werkstoffe oder produktbezogene Leistungen an einen Zulieferer erster Stufe liefert. |
| 4 | Zulieferer dritter Stufe | Unternehmen, das Komponenten, Werkstoffe oder produktbezogene Leistungen an einen Zulieferer zweiter Stufe liefert. |
| 5 | Entwicklungsdienstleister | Unternehmen, das Entwicklungs-, Konstruktions-, Simulations-, Prüf- oder vergleichbare technische Dienstleistungen für die Automobilbranche erbringt. |
| 6 | Anlagen- und Maschinenlieferant | Unternehmen, das Maschinen, Anlagen oder Automatisierungslösungen für die Entwicklung oder Produktion von Fahrzeugen und Fahrzeugkomponenten liefert. |
| 7 | Indirekter Zulieferer | Unternehmen, das die automobile Wertschöpfung durch Lieferungen oder Leistungen mittelbar unterstützt, ohne dass eine konkrete Zulieferstufe eindeutig zugeordnet werden kann. |
| 8 | Nicht zutreffend | Akteur, für den eine Einordnung in die vorgesehenen Lieferkettenrollen sachlich nicht zutrifft, etwa eine unabhängige Forschungseinrichtung. |
| 9 | Unbekannt | Eine Lieferkettenrolle könnte zutreffen, lässt sich auf Grundlage der verfügbaren Informationen jedoch nicht zuverlässig bestimmen. |

### Hauptkategorien

| ID | Bezeichnung | Definition |
|---:|---|---|
| 1 | Fahrzeugherstellung | Entwicklung und Herstellung vollständiger Fahrzeuge, einschließlich Personen-, Nutz- und Spezialfahrzeugen. |
| 2 | Antriebs- und Energiesysteme | Entwicklung, Herstellung und Integration von Fahrzeugantrieben sowie Systemen zur Energiespeicherung, -versorgung und -umwandlung. |
| 3 | Fahrwerk, Karosserie und Innenraum | Entwicklung und Herstellung von Fahrzeugsystemen für Fahrverhalten, Fahrzeugstruktur, Schutz, Komfort und Innenraumausstattung. |
| 4 | Elektronik, Fahrzeugprogramme und Fahrzeugvernetzung | Entwicklung und Herstellung elektrischer, elektronischer und digitaler Fahrzeugsysteme einschließlich Steuerung, Datenverarbeitung und Kommunikation. |
| 5 | Maschinen-, Anlagenbau und Automatisierung | Entwicklung und Bereitstellung von Maschinen, Fertigungsanlagen und automatisierten Prozessen für die automobile Produktion. |
| 6 | Mechanische Komponenten, Werkstoffe und Fertigung | Herstellung und Bearbeitung mechanischer Bauteile sowie Bereitstellung von Werkstoffen und Fertigungsleistungen für Fahrzeuge und Fahrzeugkomponenten. |
| 7 | Entwicklung, Prüfung und Validierung | Technische Dienstleistungen zur Konzeption, Entwicklung, Erprobung und Überprüfung von Fahrzeugen, Komponenten und Systemen. |
| 8 | Motorsport und leistungsorientierte Entwicklung | Professioneller Motorsport sowie Entwicklung, Herstellung und Erprobung von Rennfahrzeugen und leistungsorientierten Fahrzeugkomponenten. |
| 9 | Forschung und Innovation | Systematische Forschung und Entwicklung neuer Erkenntnisse, Verfahren oder Technologien mit erkennbarem Bezug zur Automobilbranche. |
| 10 | Recycling | Demontage, Sortierung, Aufbereitung und stoffliche Verwertung von Altfahrzeugen, Fahrzeugkomponenten, Batterien oder automobilbezogenen Produktionsabfällen zur Rückgewinnung von Werkstoffen und Rohstoffen. Reiner Gebrauchtteilehandel, Reparatur und energetische Verwertung allein sind nicht erfasst. |

### Unterkategorien

| ID | Bezeichnung | Definition |
|---:|---|---|
| 101 | Pkw | Entwicklung und Herstellung vollständiger Personenkraftwagen zur überwiegenden Beförderung von Personen. |
| 102 | Nutzfahrzeuge | Entwicklung und Herstellung vollständiger Fahrzeuge zur Güterbeförderung, gewerblichen Personenbeförderung oder Erfüllung besonderer Arbeitsaufgaben. |
| 201 | Verbrennungsmotoren | Entwicklung und Herstellung von Fahrzeugmotoren, die die chemische Energie eines Kraftstoffs durch Verbrennung in mechanische Arbeit umwandeln, einschließlich unmittelbar zugehöriger Bauteile. |
| 202 | Elektroantriebe | Entwicklung und Herstellung elektrischer Antriebseinheiten und unmittelbar zugehöriger Komponenten zur Erzeugung und Übertragung der Antriebsleistung. |
| 203 | Batteriesysteme | Entwicklung und Herstellung von Batteriezellen, -modulen, -paketen und zugehörigen Überwachungs- oder Managementsystemen für Fahrzeuge. |
| 301 | Karosserie | Entwicklung und Herstellung tragender und nicht tragender Karosseriestrukturen sowie zugehöriger Bauteile und Außenverkleidungen. |
| 302 | Fahrwerk | Entwicklung und Herstellung von Systemen und Bauteilen für Radführung, Federung, Dämpfung, Lenkung, Bremsung und Fahrstabilität. |
| 303 | Innenraum | Entwicklung und Herstellung von Sitzen, Verkleidungen, Bedienelementen und weiteren Komponenten der Fahrzeuginnenausstattung. |
| 401 | Fahrzeugbeleuchtung | Entwicklung und Herstellung von Beleuchtungs- und Lichtsignalsystemen für den Innen- und Außenbereich von Fahrzeugen. |
| 402 | Fahrzeugelektronik | Entwicklung und Herstellung elektronischer Baugruppen und Fahrzeugsysteme wie Sensoren, Steuergeräte und elektronische Schaltungen. |
| 403 | Fahrzeugprogramme | Entwicklung von Programmen und digitalen Funktionen, die in Fahrzeugen eingesetzt werden oder unmittelbar deren Steuerung und Vernetzung dienen. |
| 501 | Produktionsanlagen | Entwicklung und Herstellung von Maschinen, Anlagen und Fertigungslinien für die Herstellung und Montage von Fahrzeugen und Fahrzeugkomponenten. |
| 502 | Automatisierung | Entwicklung und Bereitstellung von Robotik-, Steuerungs- und Automatisierungslösungen für automobile Fertigungs- und Montageprozesse. |
| 601 | Stahl und Metallwerkstoffe | Herstellung, Bereitstellung und Bearbeitung von Stahl, Nichteisenmetallen und metallischen Werkstoffen für automobile Anwendungen. |
| 602 | Mechanische Bauteile | Entwicklung und Herstellung mechanischer Einzelteile und Baugruppen, beispielsweise Lager, Verbindungselemente, Dichtungen oder metallische Formteile. |
| 701 | Fahrzeugentwicklung | Technische Konzeption, Konstruktion, Simulation, Integration und prototypische Entwicklung von Fahrzeugen und Fahrzeugsystemen. |
| 702 | Prüfung und Validierung | Durchführung technischer Prüfungen, Messungen und Erprobungen zur Beurteilung von Anforderungen, Funktion, Sicherheit oder Zuverlässigkeit von Fahrzeugen und Komponenten. |

### Unternehmensgrößen

| ID | Bezeichnung | Definition |
|---:|---|---|
| 1 | Kleinstunternehmen | 0–9 Beschäftigte |
| 2 | Kleinunternehmen | 10–49 Beschäftigte |
| 3 | Mittleres Unternehmen | 50–249 Beschäftigte |
| 4 | Großunternehmen | ab 250 Beschäftigten |

## Informationsarten der Quellenverknüpfungen

| Wert | Definition |
|---|---|
| `unternehmen` | Nachweis eines allgemeinen Unternehmensmerkmals. |
| `standort` | Nachweis eines konkreten Unternehmensstandorts, einschließlich seiner Adresse. |
| `beschaeftigte` | Nachweis einer Beschäftigtenzahl mit Unternehmens- oder Standortbezug. |
| `groesse` | Nachweis einer Größenklassenzuordnung oder der Definition einer Größenklasse. |
| `rolle` | Nachweis einer Lieferkettenrollenzuordnung oder der Definition einer Lieferkettenrolle. |
| `hauptkategorie` | Nachweis einer Hauptkategoriezuordnung oder der Definition einer Hauptkategorie. |
| `unterkategorie` | Nachweis einer Unterkategoriezuordnung oder der Definition einer Unterkategorie. |

Die Statuswerte sind im vorangehenden Abschnitt beschrieben. Für Recycling ist zunächst keine Unterkategorie angelegt; eine direkte Zuordnung der Hauptkategorie ist möglich.


### Geschütztes Löschen (Version 18)

Unreferenzierte Klassifikationen können über die Verwaltungsoberfläche nach Bestätigung und SQLite-Sicherung gelöscht werden. Unternehmenszuordnungen, Quellenverknüpfungen und untergeordnete Kategorien verhindern das Löschen. Keine kaskadierende Löschung von fachlichen Daten. Tabellen und Spalten bleiben unverändert.
