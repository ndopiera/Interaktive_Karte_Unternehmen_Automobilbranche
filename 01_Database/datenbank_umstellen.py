"""Überträgt eine Datenbank aus Prototyp 02 in das deutsche Schema. Original bleibt unverändert."""
import argparse, sqlite3
from contextlib import closing
from pathlib import Path

BEZEICHNUNGEN = {'company_size': 'unternehmensgroesse', 'supply_chain_role': 'lieferkettenrolle', 'main_category': 'hauptkategorie', 'subcategory': 'unterkategorie', 'company': 'unternehmen', 'location': 'standort', 'company_role': 'unternehmen_lieferkettenrolle', 'company_category': 'unternehmen_hauptkategorie', 'company_subcategory': 'unternehmen_unterkategorie', 'source': 'quelle', 'source_reference': 'quellenverknuepfung', 'size_id': 'groessen_id', 'role_id': 'rollen_id', 'maincategory_id': 'hauptkategorie_id', 'subcategory_id': 'unterkategorie_id', 'company_id': 'unternehmen_id', 'location_id': 'standort_id', 'source_id': 'quellen_id', 'reference_id': 'verknuepfung_id', 'website': 'webseite', 'description': 'beschreibung', 'employee_count': 'beschaeftigtenzahl', 'review_status': 'freigabestatus', 'reviewed_by': 'geprueft_von', 'reviewed_at': 'geprueft_am', 'review_note': 'pruefnotiz', 'address_line_1': 'strasse_hausnummer', 'address_line_2': 'adresszusatz', 'postal_code': 'postleitzahl', 'city': 'ort', 'state_province_region': 'bundesland_region', 'country_code': 'laendercode', 'latitude': 'breitengrad', 'longitude': 'laengengrad', 'title': 'titel', 'author': 'autor', 'publisher': 'herausgeber', 'published_on': 'veroeffentlicht_am', 'accessed_on': 'abgerufen_am', 'notes': 'notizen', 'information_type': 'informationsart', 'evidence_note': 'belegnotiz', 'pending': 'ausstehend', 'approved': 'freigegeben', 'rejected': 'abgelehnt', 'blocked': 'gesperrt', 'size': 'groesse', 'employees': 'beschaeftigte', 'role': 'rolle', 'category': 'hauptkategorie', 'roles': 'rollen', 'categories': 'hauptkategorien', 'subcategories': 'unterkategorien', 'sizes': 'groessen', 'locations': 'standorte', 'sources': 'quellen', 'research_note': 'recherchehinweis', 'location_number': 'standortnummer', 'classification_id': 'klassifikation_id', 'company_employees': 'unternehmen_beschaeftigtenzahl', 'address': 'adresse', 'company_changed': 'unternehmen_geaendert', 'sub_requires_main': 'unterkategorie_braucht_hauptkategorie', 'sub_update_requires_main': 'unterkategorie_aenderung_braucht_hauptkategorie', 'category_remove_guard': 'hauptkategorie_loeschschutz', 'category_update_guard': 'hauptkategorie_aenderungsschutz', 'sub_parent_guard': 'unterkategorie_verschiebeschutz', 'reset_location_insert': 'freigabe_zuruecksetzen_standort_einfuegen', 'reset_location_update': 'freigabe_zuruecksetzen_standort_aendern', 'reset_location_delete': 'freigabe_zuruecksetzen_standort_loeschen', 'reset_company_role_insert': 'freigabe_zuruecksetzen_unternehmen_lieferkettenrolle_einfuegen', 'reset_company_role_update': 'freigabe_zuruecksetzen_unternehmen_lieferkettenrolle_aendern', 'reset_company_role_delete': 'freigabe_zuruecksetzen_unternehmen_lieferkettenrolle_loeschen', 'reset_company_category_insert': 'freigabe_zuruecksetzen_unternehmen_hauptkategorie_einfuegen', 'reset_company_category_update': 'freigabe_zuruecksetzen_unternehmen_hauptkategorie_aendern', 'reset_company_category_delete': 'freigabe_zuruecksetzen_unternehmen_hauptkategorie_loeschen', 'reset_company_subcategory_insert': 'freigabe_zuruecksetzen_unternehmen_unterkategorie_einfuegen', 'reset_company_subcategory_update': 'freigabe_zuruecksetzen_unternehmen_unterkategorie_aendern', 'reset_company_subcategory_delete': 'freigabe_zuruecksetzen_unternehmen_unterkategorie_loeschen', 'reset_source_reference_insert': 'freigabe_zuruecksetzen_quellenverknuepfung_einfuegen', 'reset_source_reference_update': 'freigabe_zuruecksetzen_quellenverknuepfung_aendern', 'reset_source_reference_delete': 'freigabe_zuruecksetzen_quellenverknuepfung_loeschen', 'reset_source_update': 'freigabe_zuruecksetzen_quelle_aendern'}
TABELLEN = ['company_size','supply_chain_role','main_category','subcategory','company','location','company_role','company_category','company_subcategory','source','source_reference']
WERTE = {'pending':'ausstehend','approved':'freigegeben','rejected':'abgelehnt','blocked':'gesperrt','company':'unternehmen','location':'standort','size':'groesse','employees':'beschaeftigte','role':'rolle','category':'hauptkategorie','subcategory':'unterkategorie'}
ROLLEN = {'OEM':'Fahrzeughersteller','Tier 1':'Zulieferer erster Stufe','Tier 2':'Zulieferer zweiter Stufe','Tier 3':'Zulieferer dritter Stufe'}
KATEGORIEN = {'Elektronik, Software und Fahrzeugvernetzung':'Elektronik, Fahrzeugprogramme und Fahrzeugvernetzung','Motorsport und Performance-Entwicklung':'Motorsport und leistungsorientierte Entwicklung','Software':'Fahrzeugprogramme'}

def migrieren(alt,neu):
    alt,neu=Path(alt).resolve(),Path(neu).resolve()
    if not alt.is_file(): raise ValueError('Alte Datenbank nicht gefunden.')
    if neu.exists(): raise ValueError('Zieldatei existiert bereits. Anderen Dateinamen wählen.')
    schema=Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
    # Legacy-Import erhält das alte Größen-Schema, damit der reguläre Start die
    # Definitionen und Beschäftigtengrenzen samt Sicherung einmalig ergänzt.
    import re
    schema=re.sub(r'CREATE TABLE unternehmensgroesse\([^\n]*\);', 'CREATE TABLE unternehmensgroesse(groessen_id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE,definition TEXT);', schema,count=1)
    tabellen,trigger=schema.split('CREATE TRIGGER',1)
    neu.parent.mkdir(parents=True,exist_ok=True)
    try:
        with closing(sqlite3.connect(alt.as_uri()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(neu)) as n:
            a.row_factory=sqlite3.Row
            if a.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Alte Datenbank ist beschädigt.')
            if a.execute('PRAGMA foreign_key_check').fetchall(): raise ValueError('Alte Datenbank enthält ungültige Verknüpfungen.')
            n.executescript(tabellen)
            for t in TABELLEN:
                cols=[r[1] for r in a.execute(f'PRAGMA table_info({t})')]
                if not cols: raise ValueError(f'Tabelle {t} fehlt: erwartet wird die Datenbank aus Prototyp 02.')
                ziel=BEZEICHNUNGEN[t]; zielcols=[BEZEICHNUNGEN.get(x,x) for x in cols]
                q=f'INSERT INTO {ziel} ({",".join(zielcols)}) VALUES ({",".join("?" for _ in cols)})'
                for r in a.execute(f'SELECT * FROM {t}'):
                    vals=list(r)
                    for i,k in enumerate(cols):
                        v=vals[i]
                        if k in ('review_status','information_type'): vals[i]=WERTE[v]
                        if k=='name' and t=='supply_chain_role': vals[i]=ROLLEN.get(v,v)
                        if k=='name' and t in ('main_category','subcategory'): vals[i]=KATEGORIEN.get(v,v)
                    n.execute(q,vals)
                if a.execute(f'SELECT count(*) FROM {t}').fetchone()[0]!=n.execute(f'SELECT count(*) FROM {ziel}').fetchone()[0]: raise ValueError('Anzahl der Datensätze stimmt nicht überein.')
            n.executescript('CREATE TRIGGER'+trigger)
            if n.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or n.execute('PRAGMA foreign_key_check').fetchall(): raise ValueError('Integritätsprüfung fehlgeschlagen.')
            n.commit()
    except BaseException:
        neu.unlink(missing_ok=True)
        raise
    return neu

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('alt');p.add_argument('neu');args=p.parse_args()
    print('Migration erfolgreich:',migrieren(args.alt,args.neu))
