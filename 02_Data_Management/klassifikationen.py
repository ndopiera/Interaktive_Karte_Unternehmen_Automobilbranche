"""Projektbezogene Arbeitsdefinitionen für die Klassifikationsstammdaten.
Ergänzt nur leere Definitionen; vorhandene Definitionen und IDs bleiben erhalten.
"""
from pathlib import Path
from datetime import datetime
from contextlib import closing
import sqlite3
from database import DB, connect, backup_ordner

DEFINITIONEN = {
    'lieferkettenrolle': {
        'Fahrzeughersteller': 'Unternehmen, das vollständige Fahrzeuge unter eigener Verantwortung entwickelt und/oder herstellt und als Fahrzeughersteller auftritt.',
        'Zulieferer erster Stufe': 'Unternehmen, das Komponenten, Systeme oder produktbezogene Leistungen unmittelbar an einen Fahrzeughersteller liefert.',
        'Zulieferer zweiter Stufe': 'Unternehmen, das Komponenten, Werkstoffe oder produktbezogene Leistungen an einen Zulieferer erster Stufe liefert.',
        'Zulieferer dritter Stufe': 'Unternehmen, das Komponenten, Werkstoffe oder produktbezogene Leistungen an einen Zulieferer zweiter Stufe liefert.',
        'Entwicklungsdienstleister': 'Unternehmen, das Entwicklungs-, Konstruktions-, Simulations-, Prüf- oder vergleichbare technische Dienstleistungen für die Automobilbranche erbringt.',
        'Anlagen- und Maschinenlieferant': 'Unternehmen, das Maschinen, Anlagen oder Automatisierungslösungen für die Entwicklung oder Produktion von Fahrzeugen und Fahrzeugkomponenten liefert.',
        'Indirekter Zulieferer': 'Unternehmen, das die automobile Wertschöpfung durch Lieferungen oder Leistungen mittelbar unterstützt, ohne dass eine konkrete Zulieferstufe eindeutig zugeordnet werden kann.',
        'Nicht zutreffend': 'Akteur, für den eine Einordnung in die vorgesehenen Lieferkettenrollen sachlich nicht zutrifft, etwa eine unabhängige Forschungseinrichtung.',
        'Unbekannt': 'Eine Lieferkettenrolle könnte zutreffen, lässt sich auf Grundlage der verfügbaren Informationen jedoch nicht zuverlässig bestimmen.',
    },
    'hauptkategorie': {
        'Fahrzeugherstellung': 'Entwicklung und Herstellung vollständiger Fahrzeuge, einschließlich Personen-, Nutz- und Spezialfahrzeugen.',
        'Antriebs- und Energiesysteme': 'Entwicklung, Herstellung und Integration von Fahrzeugantrieben sowie Systemen zur Energiespeicherung, -versorgung und -umwandlung.',
        'Fahrwerk, Karosserie und Innenraum': 'Entwicklung und Herstellung von Fahrzeugsystemen für Fahrverhalten, Fahrzeugstruktur, Schutz, Komfort und Innenraumausstattung.',
        'Elektronik, Fahrzeugprogramme und Fahrzeugvernetzung': 'Entwicklung und Herstellung elektrischer, elektronischer und digitaler Fahrzeugsysteme einschließlich Steuerung, Datenverarbeitung und Kommunikation.',
        'Maschinen-, Anlagenbau und Automatisierung': 'Entwicklung und Bereitstellung von Maschinen, Fertigungsanlagen und automatisierten Prozessen für die automobile Produktion.',
        'Mechanische Komponenten, Werkstoffe und Fertigung': 'Herstellung und Bearbeitung mechanischer Bauteile sowie Bereitstellung von Werkstoffen und Fertigungsleistungen für Fahrzeuge und Fahrzeugkomponenten.',
        'Entwicklung, Prüfung und Validierung': 'Technische Dienstleistungen zur Konzeption, Entwicklung, Erprobung und Überprüfung von Fahrzeugen, Komponenten und Systemen.',
        'Motorsport und leistungsorientierte Entwicklung': 'Professioneller Motorsport sowie Entwicklung, Herstellung und Erprobung von Rennfahrzeugen und leistungsorientierten Fahrzeugkomponenten.',
        'Forschung und Innovation': 'Systematische Forschung und Entwicklung neuer Erkenntnisse, Verfahren oder Technologien mit erkennbarem Bezug zur Automobilbranche.',
        'Recycling': 'Demontage, Sortierung, Aufbereitung und stoffliche Verwertung von Altfahrzeugen, Fahrzeugkomponenten, Batterien oder automobilbezogenen Produktionsabfällen zur Rückgewinnung von Werkstoffen und Rohstoffen. Reiner Gebrauchtteilehandel, Reparatur und energetische Verwertung allein sind nicht erfasst.',
    },
    'unterkategorie': {
        'Pkw': 'Entwicklung und Herstellung vollständiger Personenkraftwagen zur überwiegenden Beförderung von Personen.',
        'Nutzfahrzeuge': 'Entwicklung und Herstellung vollständiger Fahrzeuge zur Güterbeförderung, gewerblichen Personenbeförderung oder Erfüllung besonderer Arbeitsaufgaben.',
        'Verbrennungsmotoren': 'Entwicklung und Herstellung von Fahrzeugmotoren, die die chemische Energie eines Kraftstoffs durch Verbrennung in mechanische Arbeit umwandeln, einschließlich unmittelbar zugehöriger Bauteile.',
        'Elektroantriebe': 'Entwicklung und Herstellung elektrischer Antriebseinheiten und unmittelbar zugehöriger Komponenten zur Erzeugung und Übertragung der Antriebsleistung.',
        'Batteriesysteme': 'Entwicklung und Herstellung von Batteriezellen, -modulen, -paketen und zugehörigen Überwachungs- oder Managementsystemen für Fahrzeuge.',
        'Karosserie': 'Entwicklung und Herstellung tragender und nicht tragender Karosseriestrukturen sowie zugehöriger Bauteile und Außenverkleidungen.',
        'Fahrwerk': 'Entwicklung und Herstellung von Systemen und Bauteilen für Radführung, Federung, Dämpfung, Lenkung, Bremsung und Fahrstabilität.',
        'Innenraum': 'Entwicklung und Herstellung von Sitzen, Verkleidungen, Bedienelementen und weiteren Komponenten der Fahrzeuginnenausstattung.',
        'Fahrzeugbeleuchtung': 'Entwicklung und Herstellung von Beleuchtungs- und Lichtsignalsystemen für den Innen- und Außenbereich von Fahrzeugen.',
        'Fahrzeugelektronik': 'Entwicklung und Herstellung elektronischer Baugruppen und Fahrzeugsysteme wie Sensoren, Steuergeräte und elektronische Schaltungen.',
        'Fahrzeugprogramme': 'Entwicklung von Programmen und digitalen Funktionen, die in Fahrzeugen eingesetzt werden oder unmittelbar deren Steuerung und Vernetzung dienen.',
        'Produktionsanlagen': 'Entwicklung und Herstellung von Maschinen, Anlagen und Fertigungslinien für die Herstellung und Montage von Fahrzeugen und Fahrzeugkomponenten.',
        'Automatisierung': 'Entwicklung und Bereitstellung von Robotik-, Steuerungs- und Automatisierungslösungen für automobile Fertigungs- und Montageprozesse.',
        'Stahl und Metallwerkstoffe': 'Herstellung, Bereitstellung und Bearbeitung von Stahl, Nichteisenmetallen und metallischen Werkstoffen für automobile Anwendungen.',
        'Mechanische Bauteile': 'Entwicklung und Herstellung mechanischer Einzelteile und Baugruppen, beispielsweise Lager, Verbindungselemente, Dichtungen oder metallische Formteile.',
        'Fahrzeugentwicklung': 'Technische Konzeption, Konstruktion, Simulation, Integration und prototypische Entwicklung von Fahrzeugen und Fahrzeugsystemen.',
        'Prüfung und Validierung': 'Durchführung technischer Prüfungen, Messungen und Erprobungen zur Beurteilung von Anforderungen, Funktion, Sicherheit oder Zuverlässigkeit von Fahrzeugen und Komponenten.',
    },
    'unternehmensgroesse': {
        'Kleinstunternehmen': '0–9 Beschäftigte',
        'Kleinunternehmen': '10–49 Beschäftigte',
        'Mittleres Unternehmen': '50–249 Beschäftigte',
        'Großunternehmen': 'ab 250 Beschäftigten',
    },
}


def aktualisierung_noetig(c):
    if c.execute("SELECT 1 FROM hauptkategorie WHERE name='Recycling'").fetchone() is None:
        return True
    return any(c.execute(f"SELECT 1 FROM {t} WHERE name=? AND (definition IS NULL OR trim(definition)='')", (name,)).fetchone() is not None
               for t, werte in DEFINITIONEN.items() for name in werte)


def aktualisiere_klassifikationen(path=DB):
    """Sichert vor der ersten Änderung, ergänzt Stammdaten atomar und wiederholbar."""
    path=Path(path).resolve()
    with connect(path) as c:
        if not aktualisierung_noetig(c):
            return None
        backup_dir=backup_ordner(path)
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup=backup_dir/f'vor_klassifikationsupdate_{datetime.now():%Y%m%d_%H%M%S_%f}.db'
        with closing(sqlite3.connect(backup)) as b:
            c.backup(b)
            b.execute('PRAGMA journal_mode=DELETE')
            if b.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or b.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('Sicherung vor Klassifikationsupdate ist nicht konsistent.')
        c.execute('BEGIN IMMEDIATE')
        c.execute("INSERT INTO hauptkategorie(name,definition) SELECT 'Recycling',? WHERE NOT EXISTS (SELECT 1 FROM hauptkategorie WHERE name='Recycling')", (DEFINITIONEN['hauptkategorie']['Recycling'],))
        for t, werte in DEFINITIONEN.items():
            c.executemany(f"UPDATE {t} SET definition=? WHERE name=? AND (definition IS NULL OR trim(definition)='')", [(definition,name) for name,definition in werte.items()])
        if c.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('Ungültige Fremdschlüssel nach Klassifikationsupdate.')
        return backup


def sql_aktualisierung():
    def q(s): return "'"+s.replace("'","''")+"'"
    statements=['PRAGMA foreign_keys=ON;', 'BEGIN IMMEDIATE;',
        "INSERT INTO hauptkategorie(name,definition) SELECT 'Recycling',"+q(DEFINITIONEN['hauptkategorie']['Recycling'])+" WHERE NOT EXISTS (SELECT 1 FROM hauptkategorie WHERE name='Recycling');"]
    for t,werte in DEFINITIONEN.items():
        for name,definition in werte.items():
            statements.append(f"UPDATE {t} SET definition={q(definition)} WHERE name={q(name)} AND (definition IS NULL OR trim(definition)='');")
    return '\n'.join(statements+['COMMIT;',''])
