# Neustart Unternehmenskarte NRW
Die Datenbank ist eine Rekonstruktion des im Chat dokumentierten Schemas, nicht
gegen das derzeit unzugängliche Exposé geprüft. Kategorien/Rollen vorläufig.
Koordinaten sind ungefähre Testwerte, nicht adressgenau. Größen der einzelnen
Unternehmen sind nicht recherchiert und bleiben NULL.

DB ist bereits befüllt. Alternativ SQL in eine NEUE leere SQLite-Datei ausführen.
Vorhandene Dateien sichern und die neue DB als 01_Database/automotive_industry_companies.db
ins lokale Repository kopieren. Der vorhandene Export und Workflow sind kompatibel.
Nur einen Pages-Workflow aktiv lassen. Änderungen committen und pushen.
GitHub Settings > Pages > Source: GitHub Actions.
In uMap neue Ebene, ausgelagerte Daten, GeoJSON, Standardmarker:
https://ndopiera.github.io/automotive_industry_map/unternehmen.geojson

Quellen für Unternehmensstandorte und Tätigkeiten:
- https://www.ford.de/ford-entdecken/highlights-und-aktuelles/new-cologne-electric-vehicle-center-opening
- https://www.hella.com/de/Newsroom/Pressemitteilungen/28-07-2023-Hochmodern-nachhaltig-und-reprasentativ-HELLA-errichtet-neuen-Hauptsitz-am-Standort-Lippstadt-1813/
- https://www.deutz.com/austria/en/imprint/
- https://fka.de/40-jahre-creating-ideas-driving-innovations-in-aachen/
- https://www.thyssenkrupp-steel.com/de/unternehmen/standorte/standorte-uebersicht.html
- EU Größenklassen: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=legissum%3An26026

## Ergänzung auf 30 Unternehmen
31 Standorte, ungefähre Testkoordinaten, Rollen und Kategorien vorläufig.
Die zusätzlichen Einträge sind eine Auswahl für den Funktionstest, nicht
vollständig einzeln recherchiert. Websites dienen als Ausgangspunkt für die
spätere Verifikation. Ergänzungsskript nur auf die vorherige 5er-Datenbank anwenden.
Kompletter SQL-Neuaufbau nur in einer leeren Datenbank ausführen.
Weitere Rechercheansätze:
https://automotive.nrw/engineering-dienstleister/
https://automotive.nrw/zulieferindustrie/
https://www.kostal.com/de/unternehmen/standorte/
https://www.fev.com/standort-deutschland/
https://www.zf.com/site/locations/de/europe/germany_locations/germany.html
