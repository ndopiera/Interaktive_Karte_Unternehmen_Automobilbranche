"""Einmalige Umstellung der bisherigen Lieferkettenrollen (Version 19)."""
from database import DB, connect
from klassifikationen import DEFINITIONEN
from veroeffentlichung import sichere_datenbank

UMBENENNEN = {'Fahrzeughersteller':'OEM', 'Zulieferer erster Stufe':'Tier 1',
              'Zulieferer zweiter Stufe':'Tier 2', 'Zulieferer dritter Stufe':'Tier 3 bis Tier n',
              'Tier 3':'Tier 3 bis Tier n'}
ENTFALLEN = ('Entwicklungsdienstleister', 'Anlagen- und Maschinenlieferant', 'Indirekter Zulieferer')

def migriere_lieferkettenrollen(path=DB):
    """Keine unbelegten Tier-Zuordnungen; Originalbeziehungen bleiben im Backup.
    Andere, individuell angelegte Rollen bleiben unberührt. Bei späteren
    Stammdatenänderungen wird die Migration nicht erneut angewendet.
    """
    with connect(path) as c:
        if c.execute('PRAGMA user_version').fetchone()[0] >= 19:
            return None
        backup = sichere_datenbank(path)
        c.execute('BEGIN IMMEDIATE')
        roles = {r['name']: r['rollen_id'] for r in c.execute('SELECT rollen_id,name FROM lieferkettenrolle')}
        defs = DEFINITIONEN['lieferkettenrolle']
        for alt, neu in UMBENENNEN.items():
            if alt not in roles:
                continue
            old_id = roles[alt]
            if neu in roles:
                # Preserve an explicitly existing canonical entry, including its definition.
                new_id = roles[neu]
                c.execute('INSERT OR IGNORE INTO unternehmen_lieferkettenrolle SELECT unternehmen_id,? FROM unternehmen_lieferkettenrolle WHERE rollen_id=?',(new_id,old_id))
                c.execute('UPDATE quellenverknuepfung SET rollen_id=? WHERE rollen_id=?',(new_id,old_id))
                c.execute('DELETE FROM unternehmen_lieferkettenrolle WHERE rollen_id=?',(old_id,))
                c.execute('DELETE FROM lieferkettenrolle WHERE rollen_id=?',(old_id,))
            else:
                c.execute('UPDATE lieferkettenrolle SET name=?,definition=? WHERE rollen_id=?',(neu,defs[neu],old_id))
                roles[neu] = old_id
            del roles[alt]
        # Record impacted companies even if a link was only present in the sources.
        betroffen=set()
        for alt in ENTFALLEN:
            if alt not in roles: continue
            rid=roles[alt]
            betroffen.update(r[0] for r in c.execute('SELECT unternehmen_id FROM unternehmen_lieferkettenrolle WHERE rollen_id=?',(rid,)))
            for q in c.execute('SELECT verknuepfung_id,unternehmen_id,belegnotiz FROM quellenverknuepfung WHERE rollen_id=?',(rid,)).fetchall():
                if q['unternehmen_id'] is not None:
                    betroffen.add(q['unternehmen_id'])
                    # No old role evidence is represented as proof of a new Tier.
                    note='[Frühere Lieferkettenrolle: '+alt+'; Zuordnung entfallen. Kein Nachweis einer Tier-Stufe.]'
                    if q['belegnotiz']: note=q['belegnotiz']+'\n'+note
                    c.execute("UPDATE quellenverknuepfung SET informationsart='unternehmen',rollen_id=NULL,datenfeld=NULL,belegnotiz=? WHERE verknuepfung_id=?",(note,q['verknuepfung_id']))
                else:
                    # The source record remains; the old standalone link is in the backup.
                    c.execute('DELETE FROM quellenverknuepfung WHERE verknuepfung_id=?',(q['verknuepfung_id'],))
            c.execute('DELETE FROM unternehmen_lieferkettenrolle WHERE rollen_id=?',(rid,))
            c.execute('DELETE FROM lieferkettenrolle WHERE rollen_id=?',(rid,))
        for cid in betroffen:
            if not c.execute('SELECT 1 FROM unternehmen_lieferkettenrolle WHERE unternehmen_id=?',(cid,)).fetchone():
                if 'Unbekannt' not in roles:
                    roles['Unbekannt']=c.execute('INSERT INTO lieferkettenrolle(name,definition) VALUES(?,?)',('Unbekannt',defs['Unbekannt'])).lastrowid
                c.execute('INSERT INTO unternehmen_lieferkettenrolle VALUES(?,?)',(cid,roles['Unbekannt']))
        if c.execute('PRAGMA foreign_key_check').fetchone() or c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
            raise ValueError('Integritätsfehler bei der Umstellung der Lieferkettenrollen.')
        c.execute('PRAGMA user_version=19')
        return backup
