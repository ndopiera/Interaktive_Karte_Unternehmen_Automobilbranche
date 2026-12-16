"""Datenbankoperationen für die Unternehmensverwaltung. Neue Datensätze bleiben ungeprüft."""
from pathlib import Path
from datetime import datetime, date, timezone
import sqlite3, math, re
from contextlib import contextmanager, closing
from research import valid_url
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'01_Database'/'unternehmen_automobilbranche.db'
CATALOG={'rollen':('lieferkettenrolle','rollen_id'),'hauptkategorien':('hauptkategorie','hauptkategorie_id'),'unterkategorien':('unterkategorie','unterkategorie_id'),'groessen':('unternehmensgroesse','groessen_id')}
LOCATION_FIELDS=['ort','strasse_hausnummer','adresszusatz','postleitzahl','bundesland_region','laendercode','breitengrad','laengengrad','beschaeftigtenzahl']
DATENFELDER={
    'unternehmen':('name','webseite','beschreibung'),
    'standort':('ort','strasse_hausnummer','adresszusatz','postleitzahl','bundesland_region','laendercode','breitengrad','laengengrad'),
    'beschaeftigte':('beschaeftigtenzahl',),
    'groesse':('groessen_id',),
    'rolle':('rollen_id',),
    'hauptkategorie':('hauptkategorie_id',),
    'unterkategorie':('unterkategorie_id',),
}
FELD_BEZEICHNUNGEN={'name':'Unternehmensname','webseite':'Internetseite','beschreibung':'Beschreibung','ort':'Stadt','strasse_hausnummer':'Straße / Hausnummer','adresszusatz':'Adresszusatz','postleitzahl':'Postleitzahl','bundesland_region':'Bundesland / Region','laendercode':'Ländercode','breitengrad':'Breitengrad','laengengrad':'Längengrad','beschaeftigtenzahl':'Beschäftigtenzahl','groessen_id':'Unternehmensgröße','rollen_id':'Lieferkettenrolle','hauptkategorie_id':'Hauptkategorie','unterkategorie_id':'Unterkategorie'}
ART_BEZEICHNUNGEN={'unternehmen':'Unternehmen','standort':'Standort','groesse':'Unternehmensgröße','beschaeftigte':'Beschäftigtenzahl','rolle':'Lieferkettenrolle','hauptkategorie':'Hauptkategorie','unterkategorie':'Unterkategorie'}
FELD_BEDINGUNG='datenfeld IS NULL OR ('+' OR '.join("(informationsart='"+art+"' AND datenfeld IN ("+','.join("'"+f+"'" for f in felder)+"))" for art,felder in DATENFELDER.items())+')'


def backup_ordner(path=DB):
    """Lokale Sicherungen direkt neben der jeweiligen Datenbank ablegen."""
    return Path(path).resolve().parent/'backups'


def schema_erweitern(path=DB):
    """Einmalige, additive Migration mit SQLite-Sicherung vor der Änderung."""
    with connect(path) as c:
        cols={r[1] for r in c.execute('PRAGMA table_info(quellenverknuepfung)')}
        if 'datenfeld' in cols: return None
        if not cols: raise ValueError('Tabelle quellenverknuepfung fehlt.')
        backup_dir=backup_ordner(path)
        backup_dir.mkdir(parents=True,exist_ok=True)
        backup=backup_dir/f'vor_quellenumstellung_{datetime.now().strftime("%Y%m%d_%H%M%S_%f")}.db'
        with closing(sqlite3.connect(backup)) as b: c.backup(b)
        c.execute('BEGIN IMMEDIATE')
        c.execute('ALTER TABLE quellenverknuepfung ADD COLUMN datenfeld TEXT CHECK ('+FELD_BEDINGUNG+')')
        if c.execute('PRAGMA foreign_key_check').fetchall(): raise ValueError('Ungültige Fremdschlüssel nach der Umstellung.')
        return backup


SOURCE_FIELDS=['url','titel','autor','herausgeber','veroeffentlicht_am']

@contextmanager
def connect(path=DB):
    # mode=rw prevents silent creation of an empty DB when path is wrong.
    c=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=rw',uri=True,timeout=10)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    try:
        with c: yield c
    finally: c.close()


def catalog(c):
    return {key:[dict(row) for row in c.execute(f'SELECT * FROM {table} ORDER BY {idcol}')] for key,(table,idcol) in CATALOG.items()}


def ids(cat,key):
    return {r[CATALOG[key][1]] for r in cat[key]}


def size_for(n,cat=None):
    if n is None: return None
    if cat is not None and not cat['groessen']: return None
    if cat is None or not any('beschaeftigte_min' in r for r in cat['groessen']):
        return 1 if n<10 else 2 if n<50 else 3 if n<250 else 4
    treffer=[r['groessen_id'] for r in cat['groessen'] if r.get('beschaeftigte_min') is not None and r['beschaeftigte_min']<=n and (r.get('beschaeftigte_max') is None or n<=r['beschaeftigte_max'])]
    if len(treffer)>1: raise ValueError('Überlappende Größenklassen. Klassifikationen prüfen.')
    return treffer[0] if treffer else None


def clean_text(v):
    return str(v).strip() or None if v is not None else None


def number(v, label, integer=False):
    if v is None or str(v).strip()=='': return None
    try:
        x=float(str(v).replace(',','.'))
        if not math.isfinite(x) or (integer and (x<0 or x!=int(x))): raise ValueError
        return int(x) if integer else x
    except (ValueError,OverflowError,TypeError): raise ValueError(f'{label}: ungültiger Zahlenwert.') from None


def blank(name=''):
    return dict(name=name,webseite=None,beschreibung=None,beschaeftigtenzahl=None,groessen_id=None,rollen=[],hauptkategorien=[],unterkategorien=[],standorte=[],quellen=[],quellenvorschlaege=[],recherchehinweis='')


def normalize(d, cat):
    """Strict pre-save check. Does not silently fix unconfirmed data."""
    out=blank(clean_text(d.get('name')) or '')
    if not out['name']: raise ValueError('Unternehmensname fehlt.')
    for k in ['webseite','beschreibung','recherchehinweis']: out[k]=clean_text(d.get(k))
    if out['webseite'] and not valid_url(out['webseite']): raise ValueError('Website: vollständige http(s)-URL erforderlich.')
    out['beschaeftigtenzahl']=number(d.get('beschaeftigtenzahl'),'Beschäftigtenzahl',True)
    out['groessen_id']=number(d.get('groessen_id'),'Größenklasse',True)
    if out['groessen_id'] is not None and out['groessen_id'] not in ids(cat,'groessen'): raise ValueError('Unbekannte Größenklasse.')
    if out['beschaeftigtenzahl'] is not None:
        expected=size_for(out['beschaeftigtenzahl'],cat)
        if expected is not None and out['groessen_id'] not in (None,expected): raise ValueError('Größenklasse widerspricht der Beschäftigtenzahl.')
        if expected is None and out['groessen_id'] is not None and any(r['groessen_id']==out['groessen_id'] and r.get('beschaeftigte_min') is not None for r in cat['groessen']): raise ValueError('Größenklasse widerspricht der Beschäftigtenzahl.')
        if expected in ids(cat,'groessen'): out['groessen_id']=expected
    for key in ['rollen','hauptkategorien','unterkategorien']:
        vals=list(dict.fromkeys(d.get(key,[])))
        if any(type(x) is not int or x not in ids(cat,key) for x in vals): raise ValueError(f'Ungültige IDs in {key}.')
        out[key]=vals
    parent={r['unterkategorie_id']:r['hauptkategorie_id'] for r in cat['unterkategorien']}
    if any(parent[x] not in out['hauptkategorien'] for x in out['unterkategorien']): raise ValueError('Unterkategorie ohne zugehörige Hauptkategorie.')
    for i,loc in enumerate(d.get('standorte',[]),1):
        row={k:clean_text(loc.get(k)) for k in LOCATION_FIELDS}
        if not row['ort']: raise ValueError(f'Standort {i}: Stadt fehlt.')
        if row['laendercode']:
            row['laendercode']=row['laendercode'].upper()
            if not re.fullmatch('[A-Z]{2}',row['laendercode']): raise ValueError(f'Standort {i}: Ländercode muss zweistellig sein.')
        row['breitengrad']=number(loc.get('breitengrad'),f'Standort {i}: Breitengrad')
        row['laengengrad']=number(loc.get('laengengrad'),f'Standort {i}: Längengrad')
        row['beschaeftigtenzahl']=number(loc.get('beschaeftigtenzahl'),f'Standort {i}: Beschäftigte',True)
        lat,lon=row['breitengrad'],row['laengengrad']
        if (lat is None)!=(lon is None) or (lat is not None and not (-90<=lat<=90 and -180<=lon<=180)): raise ValueError(f'Standort {i}: Koordinaten müssen paarweise und gültig vorliegen.')
        if loc.get('standort_id') is not None: row['standort_id']=int(loc['standort_id'])
        out['standorte'].append(row)
    for i,src in enumerate(d.get('quellen',[]),1):
        row={k:clean_text(src.get(k)) for k in SOURCE_FIELDS+['belegnotiz','informationsart','datenfeld']}
        if not valid_url(row['url']): raise ValueError(f'Quelle {i}: gültige http(s)-URL erforderlich.')
        kind=row['informationsart']; loc=number(src.get('standortnummer'),f'Quelle {i}: Standortnummer',True); cl=number(src.get('klassifikation_id'),f'Quelle {i}: Klassifikations-ID',True)
        if kind not in DATENFELDER: raise ValueError(f'Quelle {i}: ungültiger Informationstyp.')
        if row['datenfeld'] is not None and row['datenfeld'] not in DATENFELDER[kind]: raise ValueError(f'Quelle {i}: Datenfeld passt nicht zur Informationsart.')
        if loc is not None and not (1<=loc<=len(out['standorte'])): raise ValueError(f'Quelle {i}: Standort existiert nicht.')
        if kind=='standort' and loc is None: raise ValueError(f'Quelle {i}: Standort auswählen.')
        if kind not in ('standort','beschaeftigte') and loc is not None: raise ValueError(f'Quelle {i}: Standortbezug passt nicht zum Informationstyp.')
        if kind in ('rolle','hauptkategorie','unterkategorie'):
            key={'rolle':'rollen','hauptkategorie':'hauptkategorien','unterkategorie':'unterkategorien'}[kind]
            if cl not in out[key]: raise ValueError(f'Quelle {i}: Klassifikations-ID ist nicht zugeordnet.')
        elif kind=='groesse':
            if cl is not None and cl!=out['groessen_id']: raise ValueError(f'Quelle {i}: Größen-ID passt nicht.')
        elif cl is not None: raise ValueError(f'Quelle {i}: Klassifikations-ID passt nicht.')
        row.update(standortnummer=loc,klassifikation_id=cl,quellen_id=number(src.get('quellen_id'),f'Quelle {i}: Quellen-ID',True))
        out['quellen'].append(row)
    return out


def sanitize_ai(d, cat):
    """Convert API draft into editable values; surface any corrections in recherchehinweis."""
    result=blank(d.get('name','')); result.update({k:v for k,v in d.items() if k in result})
    warnings=[]
    for key in ['rollen','hauptkategorien','unterkategorien']:
        values=result.get(key) or []
        result[key]=list(dict.fromkeys(x for x in values if type(x) is int and x in ids(cat,key)))
        if len(values)!=len(result[key]): warnings.append(f'{key}: unbekannte oder doppelte IDs entfernt.')
    parent={r['unterkategorie_id']:r['hauptkategorie_id'] for r in cat['unterkategorien']}
    for x in result['unterkategorien']:
        if parent[x] not in result['hauptkategorien']:
            result['hauptkategorien'].append(parent[x]);warnings.append('Zugehörige Hauptkategorie ergänzt; bitte prüfen.')
    try:
        result['beschaeftigtenzahl']=number(result['beschaeftigtenzahl'],'Beschäftigte',True)
    except ValueError:
        result['beschaeftigtenzahl']=None;warnings.append('Ungültige Beschäftigtenzahl entfernt.')
    if result['beschaeftigtenzahl'] is not None:
        expected=size_for(result['beschaeftigtenzahl'],cat)
        if result['groessen_id'] not in (None,expected): warnings.append('Größenklasse aus Beschäftigtenzahl neu abgeleitet.')
        result['groessen_id']=expected
    elif result.get('groessen_id') not in ids(cat,'groessen'):
        result['groessen_id']=None
    for loc in result.get('standorte') or []:
        try:
            a,b=number(loc.get('breitengrad'),'Breite'),number(loc.get('laengengrad'),'Länge')
            if (a is None)!=(b is None) or (a is not None and not (-90<=a<=90 and -180<=b<=180)): raise ValueError
        except ValueError:
            loc['breitengrad']=loc['laengengrad']=None;warnings.append('Ungültige Koordinaten entfernt.')
    # Belegvorschläge strikt an vorhandene, befüllte Felder und gültige Zuordnungen binden.
    vorschlaege=[]; seen=set()
    klassen={'rollen_id':('rolle','rollen'),'hauptkategorie_id':('hauptkategorie','hauptkategorien'),'unterkategorie_id':('unterkategorie','unterkategorien')}
    for q in result.get('quellenvorschlaege') or []:
        if not isinstance(q,dict):continue
        f=q.get('datenfeld');n=q.get('standortnummer');cl=q.get('klassifikation_id')
        if not isinstance(f,str) or (n is not None and type(n) is not int) or (cl is not None and type(cl) is not int):continue
        if n is not None:
            if not 1<=n<=len(result['standorte']) or cl is not None:continue
            if f not in DATENFELDER['standort']+('beschaeftigtenzahl','standort') or f in ('breitengrad','laengengrad'):continue
            if f!='standort' and result['standorte'][n-1].get(f) in (None,''):continue
            art='standort'; f=None
        elif f in klassen:
            art,key=klassen[f]
            if cl not in result[key]:continue
        elif f=='groessen_id':
            art='groesse'
            if cl is None or cl!=result['groessen_id']:continue
        elif f in DATENFELDER['unternehmen']+('beschaeftigtenzahl',):
            if cl is not None or result.get(f) in (None,''):continue
            art='beschaeftigte' if f=='beschaeftigtenzahl' else 'unternehmen'
        else:continue
        url=q.get('url');titel=q.get('titel')
        if not (valid_url(url) or isinstance(titel,str) and titel.strip()):continue
        ref=(art,f,n,cl,url,titel)
        if ref in seen:continue
        seen.add(ref);vorschlaege.append(dict(q,informationsart=art,datenfeld=f))
    result['quellenvorschlaege']=vorschlaege
    result['recherchehinweis']='\n'.join(filter(None,[result.get('recherchehinweis'),*warnings]))
    return result


def save(c,d,unternehmen_id=None,status_beibehalten=False):
    d=normalize(d,catalog(c)); name=d['name']
    bisher=None
    if unternehmen_id is not None and status_beibehalten:
        bisher=c.execute('SELECT freigabestatus,geprueft_von,geprueft_am,pruefnotiz FROM unternehmen WHERE unternehmen_id=?',(unternehmen_id,)).fetchone()
    if c.execute('SELECT 1 FROM unternehmen WHERE lower(trim(name))=lower(?) AND unternehmen_id<>?',(name,unternehmen_id or -1)).fetchone(): raise ValueError('Unternehmen mit diesem Namen existiert bereits. Bitte bearbeiten statt neu anlegen.')
    values=tuple(d[k] for k in ['name','webseite','beschreibung','groessen_id','beschaeftigtenzahl'])
    if unternehmen_id is None:
        unternehmen_id=c.execute('INSERT INTO unternehmen(name,webseite,beschreibung,groessen_id,beschaeftigtenzahl) VALUES (?,?,?,?,?)',values).lastrowid
    else:
        if not c.execute('SELECT 1 FROM unternehmen WHERE unternehmen_id=?',(unternehmen_id,)).fetchone(): raise ValueError('Unternehmen nicht mehr vorhanden.')
        c.execute("UPDATE unternehmen SET name=?,webseite=?,beschreibung=?,groessen_id=?,beschaeftigtenzahl=?,freigabestatus='ausstehend',geprueft_von=NULL,geprueft_am=NULL,pruefnotiz=NULL WHERE unternehmen_id=?",values+(unternehmen_id,))
        c.execute('DELETE FROM quellenverknuepfung WHERE unternehmen_id=? OR standort_id IN (SELECT standort_id FROM standort WHERE unternehmen_id=?)',(unternehmen_id,unternehmen_id))
        for table in ('unternehmen_unterkategorie','unternehmen_hauptkategorie','unternehmen_lieferkettenrolle'): c.execute(f'DELETE FROM {table} WHERE unternehmen_id=?',(unternehmen_id,))
    existing={r[0] for r in c.execute('SELECT standort_id FROM standort WHERE unternehmen_id=?',(unternehmen_id,))}
    loc_ids=[]
    for loc in d['standorte']:
        lid=loc.get('standort_id'); vals=[loc[k] for k in LOCATION_FIELDS]
        if lid in existing and lid not in loc_ids:
            c.execute('UPDATE standort SET '+','.join(k+'=?' for k in LOCATION_FIELDS)+' WHERE standort_id=?',vals+[lid])
        else:
            lid=c.execute('INSERT INTO standort(unternehmen_id,'+','.join(LOCATION_FIELDS)+') VALUES ('+','.join('?' for _ in range(len(vals)+1))+')',[unternehmen_id]+vals).lastrowid
        loc_ids.append(lid)
    for lid in existing-set(loc_ids): c.execute('DELETE FROM standort WHERE standort_id=?',(lid,))
    for key,table,column in [('rollen','unternehmen_lieferkettenrolle','rollen_id'),('hauptkategorien','unternehmen_hauptkategorie','hauptkategorie_id'),('unterkategorien','unternehmen_unterkategorie','unterkategorie_id')]:
        c.executemany(f'INSERT INTO {table}(unternehmen_id,{column}) VALUES (?,?)',[(unternehmen_id,x) for x in d[key]])
    for src in d['quellen']:
        vals=tuple(src[k] for k in SOURCE_FIELDS)
        sid=c.execute('SELECT quellen_id FROM quelle WHERE quellen_id=? AND url=? AND titel IS ? AND autor IS ? AND herausgeber IS ? AND veroeffentlicht_am IS ?', (src['quellen_id'],)+vals).fetchone() if src['quellen_id'] else None
        if sid is None: sid=c.execute('SELECT quellen_id FROM quelle WHERE url=? AND titel IS ? AND autor IS ? AND herausgeber IS ? AND veroeffentlicht_am IS ? ORDER BY quellen_id LIMIT 1',vals).fetchone()
        if sid: sid=sid[0]
        else: sid=c.execute('INSERT INTO quelle(url,titel,autor,herausgeber,veroeffentlicht_am,abgerufen_am) VALUES (?,?,?,?,?,?)',vals+(date.today().isoformat(),)).lastrowid
        kind=src['informationsart']; loc=src['standortnummer']; cl=src['klassifikation_id']
        c.execute('INSERT INTO quellenverknuepfung(quellen_id,informationsart,unternehmen_id,standort_id,groessen_id,rollen_id,hauptkategorie_id,unterkategorie_id,belegnotiz,datenfeld) VALUES (?,?,?,?,?,?,?,?,?,?)',
            (sid,kind,None if loc else unternehmen_id,loc_ids[loc-1] if loc else None,cl if kind=='groesse' else None,cl if kind=='rolle' else None,cl if kind=='hauptkategorie' else None,cl if kind=='unterkategorie' else None,src['belegnotiz'],src['datenfeld']))
    # Auslöser bleiben für direkte SQL-Änderungen aktiv. Bei einer bewussten
    # Datenpflege werden Status und Prüfangaben innerhalb derselben Transaktion wiederhergestellt.
    if bisher is not None:
        c.execute('UPDATE unternehmen SET freigabestatus=?,geprueft_von=?,geprueft_am=?,pruefnotiz=? WHERE unternehmen_id=?',tuple(bisher)+(unternehmen_id,))
    return unternehmen_id


def load(c,cid):
    r=c.execute('SELECT * FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()
    if r is None: raise ValueError('Unternehmen nicht gefunden.')
    d=blank(r['name']);d.update({k:r[k] for k in ['webseite','beschreibung','groessen_id','beschaeftigtenzahl']})
    for key,table,col in [('rollen','unternehmen_lieferkettenrolle','rollen_id'),('hauptkategorien','unternehmen_hauptkategorie','hauptkategorie_id'),('unterkategorien','unternehmen_unterkategorie','unterkategorie_id')]:
        d[key]=[x[0] for x in c.execute(f'SELECT {col} FROM {table} WHERE unternehmen_id=? ORDER BY {col}',(cid,))]
    d['standorte']=[dict(x) for x in c.execute('SELECT * FROM standort WHERE unternehmen_id=? ORDER BY standort_id',(cid,))]
    positions={x['standort_id']:i for i,x in enumerate(d['standorte'],1)}
    for x in c.execute('SELECT s.*,r.informationsart,r.standort_id,r.groessen_id,r.rollen_id,r.hauptkategorie_id,r.unterkategorie_id,r.belegnotiz,r.datenfeld FROM quellenverknuepfung r JOIN quelle s ON s.quellen_id=r.quellen_id WHERE r.unternehmen_id=? OR r.standort_id IN (SELECT standort_id FROM standort WHERE unternehmen_id=?) ORDER BY r.verknuepfung_id',(cid,cid)):
        y={k:x[k] for k in SOURCE_FIELDS+['informationsart','belegnotiz','datenfeld','quellen_id']}; y['standortnummer']=positions.get(x['standort_id']);y['klassifikation_id']=next((x[k] for k in ['groessen_id','rollen_id','hauptkategorie_id','unterkategorie_id'] if x[k] is not None),None);d['quellen'].append(y)
    return d


def set_status(c,cid,status,reviewer,note,confirmed=False):
    if status not in ('ausstehend','freigegeben','abgelehnt','gesperrt'): raise ValueError('Unzulässiger Status.')
    if not c.execute('SELECT 1 FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone(): raise ValueError('Unternehmen nicht vorhanden.')
    if status=='freigegeben':
        if not confirmed or not (reviewer or '').strip(): raise ValueError('Prüfung bestätigen und prüfende Person angeben.')
        if not c.execute('SELECT 1 FROM quellenverknuepfung WHERE unternehmen_id=? OR standort_id IN (SELECT standort_id FROM standort WHERE unternehmen_id=?)',(cid,cid)).fetchone(): raise ValueError('Mindestens eine Quellenverknüpfung erforderlich.')
        if not c.execute('SELECT 1 FROM standort WHERE unternehmen_id=? AND breitengrad IS NOT NULL AND laengengrad IS NOT NULL',(cid,)).fetchone(): raise ValueError('Mindestens ein kartierbarer Standort erforderlich.')
    if status in ('abgelehnt','gesperrt') and not (note or '').strip(): raise ValueError('Bitte eine Begründung angeben.')
    c.execute('UPDATE unternehmen SET freigabestatus=?,geprueft_von=?,geprueft_am=?,pruefnotiz=? WHERE unternehmen_id=?',(status,clean_text(reviewer),datetime.now(timezone.utc).isoformat(timespec='seconds') if status!='ausstehend' else None,clean_text(note),cid))


def quelle_bearbeiten(c, sid, daten):
    """Zentrale Metadaten ändern, Identität und alle Nachweise erhalten."""
    felder=SOURCE_FIELDS+['abgerufen_am','notizen']
    alt=c.execute('SELECT * FROM quelle WHERE quellen_id=?',(sid,)).fetchone()
    if alt is None: raise ValueError('Quelle nicht mehr vorhanden.')
    vals=tuple(clean_text(daten.get(k)) for k in felder)
    if not valid_url(vals[0]): raise ValueError('Vollständige http(s)-URL erforderlich.')
    try: date.fromisoformat(vals[5] or '')
    except ValueError: raise ValueError('Abrufdatum im Format JJJJ-MM-TT erforderlich.') from None
    if vals==tuple(alt[k] for k in felder): return []
    # Auch Nachweise für Stammdaten können alle zugeordneten Unternehmen betreffen.
    betroffen=[r[0] for r in c.execute('''SELECT DISTINCT u.unternehmen_id FROM unternehmen u
        JOIN quellenverknuepfung v ON v.quellen_id=? AND (
        v.unternehmen_id=u.unternehmen_id OR v.standort_id IN (SELECT standort_id FROM standort WHERE unternehmen_id=u.unternehmen_id)
        OR (v.unternehmen_id IS NULL AND v.standort_id IS NULL AND (
        v.groessen_id=u.groessen_id OR v.rollen_id IN (SELECT rollen_id FROM unternehmen_lieferkettenrolle WHERE unternehmen_id=u.unternehmen_id)
        OR v.hauptkategorie_id IN (SELECT hauptkategorie_id FROM unternehmen_hauptkategorie WHERE unternehmen_id=u.unternehmen_id)
        OR v.unterkategorie_id IN (SELECT unterkategorie_id FROM unternehmen_unterkategorie WHERE unternehmen_id=u.unternehmen_id))))
        WHERE u.freigabestatus='freigegeben' ''',(sid,))]
    c.execute('UPDATE quelle SET '+','.join(k+'=?' for k in felder)+' WHERE quellen_id=?',vals+(sid,))
    c.executemany("UPDATE unternehmen SET freigabestatus='ausstehend',geprueft_von=NULL,geprueft_am=NULL,pruefnotiz=NULL WHERE unternehmen_id=?",[(i,) for i in betroffen])
    return betroffen
