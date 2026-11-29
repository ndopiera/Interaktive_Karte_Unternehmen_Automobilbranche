# Basisversion Unternehmenskarte

Vorläufiger Export, passend zur bisher im Chat dokumentierten SQL-Struktur.
Die Originaldatenbank und das Exposé waren nicht lesbar; ein exakter Abgleich
steht noch aus. Nur öffentlich freigabefähige Daten in der Datenbank verwenden.

1. Bestehendes Repository sichern. Alte Pages-Workflows deaktivieren.
2. Datenbank unter 01_Database/automotive_industry_companies.db ablegen.
3. Dateien aus dem ZIP in das Repository übernehmen (auch .github).
4. In DB Browser Änderungen schreiben, dann committen und pushen.
5. GitHub Settings > Pages > Source: GitHub Actions.
6. Actions > Unternehmenskarte exportieren > Run workflow.
7. https://ndopiera.github.io/automotive_industry_map/unternehmen.geojson öffnen.
8. In uMap eine neue Ebene mit dieser URL als ausgelagerte GeoJSON-Daten erstellen.
   Standardmarker verwenden, dynamisch laden und beim Laden anzeigen.

Keine Python-Zusatzpakete, Token oder eigener Server nötig.
Ein lokaler Export ist mit python 02_Data_Export/export_geojson.py möglich.
