# Datenbankstruktur

Deutsche SQL-Bezeichner; ASCII-Umschreibung der Umlaute. Primär- und Fremdschlüssel, Integritätsbedingungen und Auslöser sind vollständig in `schema.sql` definiert.

| Tabelle | Spalten (Datentyp) | Datensätze im Lieferzustand |
|---|---|---:|
| `hauptkategorie` | `hauptkategorie_id` (INTEGER) PK, `name` (TEXT), `definition` (TEXT) | 9 |
| `lieferkettenrolle` | `rollen_id` (INTEGER) PK, `name` (TEXT), `definition` (TEXT) | 9 |
| `quelle` | `quellen_id` (INTEGER) PK, `url` (TEXT), `titel` (TEXT), `autor` (TEXT), `herausgeber` (TEXT), `veroeffentlicht_am` (TEXT), `abgerufen_am` (TEXT), `notizen` (TEXT) | 41 |
| `quellenverknuepfung` | `verknuepfung_id` (INTEGER) PK, `quellen_id` (INTEGER), `informationsart` (TEXT), `unternehmen_id` (INTEGER), `standort_id` (INTEGER), `groessen_id` (INTEGER), `rollen_id` (INTEGER), `hauptkategorie_id` (INTEGER), `unterkategorie_id` (INTEGER), `belegnotiz` (TEXT), `datenfeld` (TEXT, optional) | 62 |
| `standort` | `standort_id` (INTEGER) PK, `unternehmen_id` (INTEGER), `strasse_hausnummer` (TEXT), `adresszusatz` (TEXT), `postleitzahl` (TEXT), `ort` (TEXT), `bundesland_region` (TEXT), `laendercode` (TEXT), `breitengrad` (REAL), `laengengrad` (REAL), `beschaeftigtenzahl` (INTEGER) | 36 |
| `unterkategorie` | `unterkategorie_id` (INTEGER) PK, `hauptkategorie_id` (INTEGER), `name` (TEXT), `definition` (TEXT) | 17 |
| `unternehmen` | `unternehmen_id` (INTEGER) PK, `name` (TEXT), `webseite` (TEXT), `beschreibung` (TEXT), `groessen_id` (INTEGER), `beschaeftigtenzahl` (INTEGER), `freigabestatus` (TEXT), `geprueft_von` (TEXT), `geprueft_am` (TEXT), `pruefnotiz` (TEXT) | 36 |
| `unternehmen_hauptkategorie` | `unternehmen_id` (INTEGER) PK, `hauptkategorie_id` (INTEGER) PK | 64 |
| `unternehmen_lieferkettenrolle` | `unternehmen_id` (INTEGER) PK, `rollen_id` (INTEGER) PK | 35 |
| `unternehmen_unterkategorie` | `unternehmen_id` (INTEGER) PK, `unterkategorie_id` (INTEGER) PK | 50 |
| `unternehmensgroesse` | `groessen_id` (INTEGER) PK, `name` (TEXT), `definition` (TEXT) | 4 |

## Feldbezogene Quellenverknüpfungen

`datenfeld` bezeichnet optional die konkret belegte Spalte. Die zulässigen Werte hängen von `informationsart` ab. `NULL` steht für einen allgemeinen Nachweis; ältere Verknüpfungen bleiben damit unverändert gültig. Mehrere Quellen können dasselbe Datenfeld belegen; eine Quelle kann mehrere Felder und Unternehmen belegen.

## Freigabestatus

- `ausstehend` – Überprüfung ausstehend
- `freigegeben` – Freigegeben
- `abgelehnt` – Abgelehnt
- `gesperrt` – Gesperrt

## Klassifikationen

### lieferkettenrolle

- 6: Anlagen- und Maschinenlieferant
- 5: Entwicklungsdienstleister
- 1: Fahrzeughersteller
- 7: Indirekter Zulieferer
- 8: Nicht zutreffend
- 9: Unbekannt
- 4: Zulieferer dritter Stufe
- 2: Zulieferer erster Stufe
- 3: Zulieferer zweiter Stufe

### hauptkategorie

- 2: Antriebs- und Energiesysteme
- 4: Elektronik, Fahrzeugprogramme und Fahrzeugvernetzung
- 7: Entwicklung, Prüfung und Validierung
- 3: Fahrwerk, Karosserie und Innenraum
- 1: Fahrzeugherstellung
- 9: Forschung und Innovation
- 5: Maschinen-, Anlagenbau und Automatisierung
- 6: Mechanische Komponenten, Werkstoffe und Fertigung
- 8: Motorsport und leistungsorientierte Entwicklung

### unterkategorie

- 102: Nutzfahrzeuge
- 101: Pkw
- 203: Batteriesysteme
- 202: Elektroantriebe
- 201: Verbrennungsmotoren
- 302: Fahrwerk
- 303: Innenraum
- 301: Karosserie
- 401: Fahrzeugbeleuchtung
- 402: Fahrzeugelektronik
- 403: Fahrzeugprogramme
- 502: Automatisierung
- 501: Produktionsanlagen
- 602: Mechanische Bauteile
- 601: Stahl und Metallwerkstoffe
- 701: Fahrzeugentwicklung
- 702: Prüfung und Validierung

### unternehmensgroesse

- 4: Großunternehmen
- 1: Kleinstunternehmen
- 2: Kleinunternehmen
- 3: Mittleres Unternehmen
