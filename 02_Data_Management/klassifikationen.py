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

# Bearbeitung über stabile IDs, geschütztes Löschen und keine automatische Umklassifizierung.
from database import CATALOG, number

GROESSEN_GRENZEN={1:(0,9),2:(10,49),3:(50,249),4:(250,None)}
GROESSEN_SPALTEN=('beschaeftigte_min','beschaeftigte_max')


def groessen_migration(path=DB):
    """Einmalig die bisher fest programmierten Grenzen in SQLite übernehmen."""
    with connect(path) as c:
        cols={r[1] for r in c.execute('PRAGMA table_info(unternehmensgroesse)')}
        if set(GROESSEN_SPALTEN)<=cols: return None
        if set(GROESSEN_SPALTEN)&cols: raise ValueError('Unvollständige Größenmigration.')
    from veroeffentlichung import sichere_datenbank
    backup=sichere_datenbank(path)
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        cols={r[1] for r in c.execute('PRAGMA table_info(unternehmensgroesse)')}
        if set(GROESSEN_SPALTEN)<=cols: return None
        c.execute('ALTER TABLE unternehmensgroesse ADD COLUMN beschaeftigte_min INTEGER CHECK(beschaeftigte_min>=0)')
        c.execute('ALTER TABLE unternehmensgroesse ADD COLUMN beschaeftigte_max INTEGER CHECK(beschaeftigte_max IS NULL OR (beschaeftigte_min IS NOT NULL AND beschaeftigte_max>=beschaeftigte_min))')
        c.executemany('UPDATE unternehmensgroesse SET beschaeftigte_min=?,beschaeftigte_max=? WHERE groessen_id=?',[(a,b,i) for i,(a,b) in GROESSEN_GRENZEN.items()])
    return backup


def klassifikation_speichern(c,art,ident,name,definition,hauptkategorie_id=None,minimum=None,maximum=None):
    """Legt eine Klassifikation an oder ändert sie, ohne Zuordnungen zu verlieren."""
    if art not in CATALOG: raise ValueError('Unbekannte Klassifikationsart.')
    t,pk=CATALOG[art]
    name=name.strip(); definition=definition.strip()
    if not name or not definition: raise ValueError('Bezeichnung und Definition sind erforderlich.')
    if not c.in_transaction: c.execute('BEGIN IMMEDIATE')
    alt=c.execute(f'SELECT * FROM {t} WHERE {pk}=?',(ident,)).fetchone() if ident is not None else None
    if ident is not None and alt is None: raise ValueError('Klassifikation nicht mehr vorhanden.')
    felder={'name':name,'definition':definition}
    if art=='unterkategorien':
        if not c.execute('SELECT 1 FROM hauptkategorie WHERE hauptkategorie_id=?',(hauptkategorie_id,)).fetchone():
            raise ValueError('Hauptkategorie auswählen.')
        if alt and alt['hauptkategorie_id']!=hauptkategorie_id and (c.execute('SELECT 1 FROM unternehmen_unterkategorie WHERE unterkategorie_id=?',(ident,)).fetchone() or c.execute('SELECT 1 FROM quellenverknuepfung WHERE unterkategorie_id=?',(ident,)).fetchone()):
            raise ValueError('Verwendete Unterkategorie kann nicht verschoben werden. Bestehende Zuordnungen und Belege zuerst klären.')
        felder['hauptkategorie_id']=hauptkategorie_id
    if art=='groessen':
        lo=number(minimum,'Mindestbeschäftigte',True); hi=number(maximum,'Höchstbeschäftigte',True)
        if lo is None and hi is not None or lo is not None and hi is not None and hi<lo:
            raise ValueError('Ungültiger Beschäftigtenbereich.')
        if lo is not None:
            for r in c.execute('SELECT * FROM unternehmensgroesse'):
                if r['groessen_id']==ident or r['beschaeftigte_min'] is None: continue
                if (hi is None or r['beschaeftigte_min']<=hi) and (r['beschaeftigte_max'] is None or lo<=r['beschaeftigte_max']):
                    raise ValueError('Beschäftigtenbereich überschneidet sich mit '+r['name']+'.')
        # Keine stillen Änderungen von bestehenden Größen-Zuordnungen.
        if alt and (lo,hi)!=(alt['beschaeftigte_min'],alt['beschaeftigte_max']):
            if lo is not None and c.execute('SELECT 1 FROM unternehmen WHERE groessen_id=? AND beschaeftigtenzahl IS NOT NULL AND (beschaeftigtenzahl<? OR (? IS NOT NULL AND beschaeftigtenzahl>?))',(ident,lo,hi,hi)).fetchone():
                raise ValueError('Bestehende Unternehmen liegen außerhalb des neuen Bereichs. Zuerst deren Größen-Zuordnung klären.')
        if (not alt or (lo,hi)!=(alt['beschaeftigte_min'],alt['beschaeftigte_max'])) and lo is not None and c.execute('SELECT 1 FROM unternehmen WHERE groessen_id IS NOT NULL AND groessen_id IS NOT ? AND beschaeftigtenzahl>=? AND (? IS NULL OR beschaeftigtenzahl<=?)',(ident,lo,hi,hi)).fetchone():
            raise ValueError('Der Bereich würde bestehenden Unternehmen eine andere Größenklasse zuweisen. Zuordnungen zuerst klären.')
        felder.update(beschaeftigte_min=lo,beschaeftigte_max=hi)
    # Gleiche Bezeichnung innerhalb der gleichen Ebene vermeiden, auch ohne Beachtung der Großschreibung.
    for r in c.execute(f'SELECT * FROM {t}'):
        if r[pk]!=ident and r['name'].strip().casefold()==name.casefold() and (art!='unterkategorien' or r['hauptkategorie_id']==hauptkategorie_id):
            raise ValueError('Diese Bezeichnung existiert bereits.')
    if ident is None:
        cur=c.execute(f'INSERT INTO {t} ({",".join(felder)}) VALUES ({",".join("?" for _ in felder)})',tuple(felder.values()))
        return cur.lastrowid
    c.execute(f'UPDATE {t} SET '+','.join(k+'=?' for k in felder)+f' WHERE {pk}=?',(*felder.values(),ident))
    return ident


# Nur feste, intern definierte Tabellen- und Spaltennamen verwenden.
_ZUORDNUNGSTABELLEN = {
    'rollen': 'unternehmen_lieferkettenrolle',
    'hauptkategorien': 'unternehmen_hauptkategorie',
    'unterkategorien': 'unternehmen_unterkategorie',
    'groessen': 'unternehmen',
}


def klassifikation_verwendungen(c, art, ident):
    """Alle direkten Fremdschlüsselbezüge, einschließlich allgemeiner Quellen."""
    if art not in CATALOG: raise ValueError('Unbekannte Klassifikationsart.')
    t, pk = CATALOG[art]
    if not c.execute(f'SELECT 1 FROM {t} WHERE {pk}=?', (ident,)).fetchone():
        raise ValueError('Klassifikation nicht mehr vorhanden.')
    zuordnung = _ZUORDNUNGSTABELLEN[art]
    unternehmen = [dict(r) for r in c.execute(
        f'SELECT u.unternehmen_id,u.name FROM unternehmen u WHERE u.unternehmen_id IN '
        f'(SELECT unternehmen_id FROM {zuordnung} WHERE {pk}=?) ORDER BY u.name,u.unternehmen_id', (ident,))]
    quellen = [dict(r) for r in c.execute(
        f'SELECT v.verknuepfung_id,q.quellen_id,q.titel,q.url,v.unternehmen_id '
        f'FROM quellenverknuepfung v JOIN quelle q ON q.quellen_id=v.quellen_id '
        f'WHERE v.{pk}=? ORDER BY v.verknuepfung_id', (ident,))]
    kinder = [dict(r) for r in c.execute(
        'SELECT unterkategorie_id,name FROM unterkategorie WHERE hauptkategorie_id=? ORDER BY name', (ident,))] if art=='hauptkategorien' else []
    return {'Unternehmen': unternehmen, 'Quellenverknüpfungen': quellen, 'Unterkategorien': kinder}


def klassifikation_loeschen(art, ident, path=DB, erwartet=None):
    """Löscht nur unreferenzierte Stammdaten; Prüfung, Backup und Löschung atomar geschützt."""
    from veroeffentlichung import sichere_datenbank
    if art not in CATALOG: raise ValueError('Unbekannte Klassifikationsart.')
    t, pk = CATALOG[art]
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        bezuege = klassifikation_verwendungen(c, art, ident)
        if any(bezuege.values()):
            raise ValueError('Löschen nicht möglich: '+', '.join(f'{len(v)} {k}' for k,v in bezuege.items() if v)+'. Zuerst die bestehenden Verknüpfungen klären.')
        if erwartet is not None:
            aktuell = dict(c.execute(f'SELECT * FROM {t} WHERE {pk}=?',(ident,)).fetchone())
            if aktuell != erwartet:
                raise ValueError('Der Eintrag wurde zwischenzeitlich geändert. Bitte erneut auswählen.')
        # Die reservierte Schreibsperre verhindert Änderungen zwischen Prüfung,
        # konsistenter Sicherung (separate Leseverbindung) und Löschen.
        backup = sichere_datenbank(path)
        c.execute(f'DELETE FROM {t} WHERE {pk}=?', (ident,))
        if c.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('Ungültige Fremdschlüssel; Löschung rückgängig gemacht.')
    return backup


def entferne_entwurfsreferenzen(state, art, ident, widgets=False):
    """Entfernt nur Bezüge auf den gelöschten Wert, nicht den übrigen Entwurf."""
    informationsart, widgetfeld = {
        'rollen': ('rolle','rollen'), 'hauptkategorien': ('hauptkategorie','hauptkategorien'),
        'unterkategorien': ('unterkategorie','subs'), 'groessen': ('groesse','groesse'),
    }[art]
    for key in ('draft','pflege_draft'):
        if key not in state: continue
        d = dict(state[key])
        if art=='groessen':
            if d.get('groessen_id')==ident: d['groessen_id']=None
        else: d[art]=[i for i in d.get(art,[]) if i!=ident]
        for feld in ('quellen','quellenvorschlaege'):
            d[feld]=[q for q in d.get(feld,[]) if not (q.get('informationsart')==informationsart and q.get('klassifikation_id')==ident)]
        state[key]=d
    if widgets:
        import re
        for key in list(state.keys()):
            if not isinstance(key,str) or not key.startswith(('draft_','pflege_','review_')): continue
            if re.fullmatch(r'(?:draft_\d+_|pflege_\d+_|review_\d+_\d+_)'+widgetfeld,key):
                if art=='groessen':
                    if state[key]==ident: state[key]=None
                else: state[key]=[i for i in state[key] if i!=ident]
            elif any(f'beleg_{informationsart}_{f}_None_{ident}_' in key for f in (CATALOG[art][1],None)):
                del state[key]
