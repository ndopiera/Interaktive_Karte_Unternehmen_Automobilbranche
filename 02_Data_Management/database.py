"""Database operations for prototype 01. AI results are always saved as pending."""
from pathlib import Path
from datetime import datetime, date, timezone
import sqlite3, math, re
from contextlib import contextmanager
from research import valid_url
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'01_Database'/'automotive_industry_companies.db'
CATALOG={'roles':('supply_chain_role','role_id'),'categories':('main_category','maincategory_id'),'subcategories':('subcategory','subcategory_id'),'sizes':('company_size','size_id')}
LOCATION_FIELDS=['city','address_line_1','address_line_2','postal_code','state_province_region','country_code','latitude','longitude','employee_count']
SOURCE_FIELDS=['url','title','author','publisher','published_on']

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


def size_for(n):
    return None if n is None else 1 if n<10 else 2 if n<50 else 3 if n<250 else 4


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
    return dict(name=name,website=None,description=None,employee_count=None,size_id=None,roles=[],categories=[],subcategories=[],locations=[],sources=[],research_note='')


def normalize(d, cat):
    """Strict pre-save check. Does not silently fix unconfirmed data."""
    out=blank(clean_text(d.get('name')) or '')
    if not out['name']: raise ValueError('Unternehmensname fehlt.')
    for k in ['website','description','research_note']: out[k]=clean_text(d.get(k))
    if out['website'] and not valid_url(out['website']): raise ValueError('Website: vollständige http(s)-URL erforderlich.')
    out['employee_count']=number(d.get('employee_count'),'Beschäftigtenzahl',True)
    out['size_id']=number(d.get('size_id'),'Größenklasse',True)
    if out['size_id'] is not None and out['size_id'] not in ids(cat,'sizes'): raise ValueError('Unbekannte Größenklasse.')
    if out['employee_count'] is not None:
        expected=size_for(out['employee_count'])
        if out['size_id'] not in (None,expected): raise ValueError('Größenklasse widerspricht der Beschäftigtenzahl.')
        if expected in ids(cat,'sizes'): out['size_id']=expected
    for key in ['roles','categories','subcategories']:
        vals=list(dict.fromkeys(d.get(key,[])))
        if any(type(x) is not int or x not in ids(cat,key) for x in vals): raise ValueError(f'Ungültige IDs in {key}.')
        out[key]=vals
    parent={r['subcategory_id']:r['maincategory_id'] for r in cat['subcategories']}
    if any(parent[x] not in out['categories'] for x in out['subcategories']): raise ValueError('Unterkategorie ohne zugehörige Hauptkategorie.')
    for i,loc in enumerate(d.get('locations',[]),1):
        row={k:clean_text(loc.get(k)) for k in LOCATION_FIELDS}
        if not row['city']: raise ValueError(f'Standort {i}: Stadt fehlt.')
        if row['country_code']:
            row['country_code']=row['country_code'].upper()
            if not re.fullmatch('[A-Z]{2}',row['country_code']): raise ValueError(f'Standort {i}: Ländercode muss zweistellig sein.')
        row['latitude']=number(loc.get('latitude'),f'Standort {i}: Breitengrad')
        row['longitude']=number(loc.get('longitude'),f'Standort {i}: Längengrad')
        row['employee_count']=number(loc.get('employee_count'),f'Standort {i}: Beschäftigte',True)
        lat,lon=row['latitude'],row['longitude']
        if (lat is None)!=(lon is None) or (lat is not None and not (-90<=lat<=90 and -180<=lon<=180)): raise ValueError(f'Standort {i}: Koordinaten müssen paarweise und gültig vorliegen.')
        if loc.get('location_id') is not None: row['location_id']=int(loc['location_id'])
        out['locations'].append(row)
    for i,src in enumerate(d.get('sources',[]),1):
        row={k:clean_text(src.get(k)) for k in SOURCE_FIELDS+['evidence_note','information_type']}
        if not valid_url(row['url']): raise ValueError(f'Quelle {i}: gültige http(s)-URL erforderlich.')
        kind=row['information_type']; loc=number(src.get('location_number'),f'Quelle {i}: Standortnummer',True); cl=number(src.get('classification_id'),f'Quelle {i}: Klassifikations-ID',True)
        if kind not in ('company','location','size','employees','role','category','subcategory'): raise ValueError(f'Quelle {i}: ungültiger Informationstyp.')
        if loc is not None and not (1<=loc<=len(out['locations'])): raise ValueError(f'Quelle {i}: Standort existiert nicht.')
        if kind=='location' and loc is None: raise ValueError(f'Quelle {i}: Standort auswählen.')
        if kind not in ('location','employees') and loc is not None: raise ValueError(f'Quelle {i}: Standortbezug passt nicht zum Informationstyp.')
        if kind in ('role','category','subcategory'):
            key={'role':'roles','category':'categories','subcategory':'subcategories'}[kind]
            if cl not in out[key]: raise ValueError(f'Quelle {i}: Klassifikations-ID ist nicht zugeordnet.')
        elif kind=='size':
            if cl is not None and cl!=out['size_id']: raise ValueError(f'Quelle {i}: Größen-ID passt nicht.')
        elif cl is not None: raise ValueError(f'Quelle {i}: Klassifikations-ID passt nicht.')
        row.update(location_number=loc,classification_id=cl)
        out['sources'].append(row)
    return out


def sanitize_ai(d, cat):
    """Convert API draft into editable values; surface any corrections in research_note."""
    result=blank(d.get('name','')); result.update({k:v for k,v in d.items() if k in result})
    warnings=[]
    for key in ['roles','categories','subcategories']:
        values=result.get(key) or []
        result[key]=list(dict.fromkeys(x for x in values if type(x) is int and x in ids(cat,key)))
        if len(values)!=len(result[key]): warnings.append(f'{key}: unbekannte oder doppelte IDs entfernt.')
    parent={r['subcategory_id']:r['maincategory_id'] for r in cat['subcategories']}
    for x in result['subcategories']:
        if parent[x] not in result['categories']:
            result['categories'].append(parent[x]);warnings.append('Zugehörige Hauptkategorie ergänzt; bitte prüfen.')
    try:
        result['employee_count']=number(result['employee_count'],'Beschäftigte',True)
    except ValueError:
        result['employee_count']=None;warnings.append('Ungültige Beschäftigtenzahl entfernt.')
    if result['employee_count'] is not None:
        expected=size_for(result['employee_count'])
        if result['size_id'] not in (None,expected): warnings.append('Größenklasse aus Beschäftigtenzahl neu abgeleitet.')
        result['size_id']=expected
    elif result.get('size_id') not in ids(cat,'sizes'):
        result['size_id']=None
    for loc in result.get('locations') or []:
        try:
            a,b=number(loc.get('latitude'),'Breite'),number(loc.get('longitude'),'Länge')
            if (a is None)!=(b is None) or (a is not None and not (-90<=a<=90 and -180<=b<=180)): raise ValueError
        except ValueError:
            loc['latitude']=loc['longitude']=None;warnings.append('Ungültige Koordinaten entfernt.')
    result['research_note']='\n'.join(filter(None,[result.get('research_note'),*warnings]))
    return result


def save(c,d,company_id=None):
    d=normalize(d,catalog(c)); name=d['name']
    if c.execute('SELECT 1 FROM company WHERE lower(trim(name))=lower(?) AND company_id<>?',(name,company_id or -1)).fetchone(): raise ValueError('Unternehmen mit diesem Namen existiert bereits. Bitte bearbeiten statt neu anlegen.')
    values=tuple(d[k] for k in ['name','website','description','size_id','employee_count'])
    if company_id is None:
        company_id=c.execute('INSERT INTO company(name,website,description,size_id,employee_count) VALUES (?,?,?,?,?)',values).lastrowid
    else:
        if not c.execute('SELECT 1 FROM company WHERE company_id=?',(company_id,)).fetchone(): raise ValueError('Unternehmen nicht mehr vorhanden.')
        c.execute("UPDATE company SET name=?,website=?,description=?,size_id=?,employee_count=?,review_status='pending',reviewed_by=NULL,reviewed_at=NULL,review_note=NULL WHERE company_id=?",values+(company_id,))
        c.execute('DELETE FROM source_reference WHERE company_id=? OR location_id IN (SELECT location_id FROM location WHERE company_id=?)',(company_id,company_id))
        for table in ('company_subcategory','company_category','company_role'): c.execute(f'DELETE FROM {table} WHERE company_id=?',(company_id,))
    existing={r[0] for r in c.execute('SELECT location_id FROM location WHERE company_id=?',(company_id,))}
    loc_ids=[]
    for loc in d['locations']:
        lid=loc.get('location_id'); vals=[loc[k] for k in LOCATION_FIELDS]
        if lid in existing and lid not in loc_ids:
            c.execute('UPDATE location SET '+','.join(k+'=?' for k in LOCATION_FIELDS)+' WHERE location_id=?',vals+[lid])
        else:
            lid=c.execute('INSERT INTO location(company_id,'+','.join(LOCATION_FIELDS)+') VALUES ('+','.join('?' for _ in range(len(vals)+1))+')',[company_id]+vals).lastrowid
        loc_ids.append(lid)
    for lid in existing-set(loc_ids): c.execute('DELETE FROM location WHERE location_id=?',(lid,))
    for key,table,column in [('roles','company_role','role_id'),('categories','company_category','maincategory_id'),('subcategories','company_subcategory','subcategory_id')]:
        c.executemany(f'INSERT INTO {table}(company_id,{column}) VALUES (?,?)',[(company_id,x) for x in d[key]])
    for src in d['sources']:
        vals=tuple(src[k] for k in SOURCE_FIELDS)
        sid=c.execute('SELECT source_id FROM source WHERE url=? AND title IS ? AND author IS ? AND publisher IS ? AND published_on IS ? ORDER BY source_id LIMIT 1',vals).fetchone()
        if sid: sid=sid[0]
        else: sid=c.execute('INSERT INTO source(url,title,author,publisher,published_on,accessed_on) VALUES (?,?,?,?,?,?)',vals+(date.today().isoformat(),)).lastrowid
        kind=src['information_type']; loc=src['location_number']; cl=src['classification_id']
        c.execute('INSERT INTO source_reference(source_id,information_type,company_id,location_id,size_id,role_id,maincategory_id,subcategory_id,evidence_note) VALUES (?,?,?,?,?,?,?,?,?)',
            (sid,kind,None if loc else company_id,loc_ids[loc-1] if loc else None,cl if kind=='size' else None,cl if kind=='role' else None,cl if kind=='category' else None,cl if kind=='subcategory' else None,src['evidence_note']))
    return company_id


def load(c,cid):
    r=c.execute('SELECT * FROM company WHERE company_id=?',(cid,)).fetchone()
    if r is None: raise ValueError('Unternehmen nicht gefunden.')
    d=blank(r['name']);d.update({k:r[k] for k in ['website','description','size_id','employee_count']})
    for key,table,col in [('roles','company_role','role_id'),('categories','company_category','maincategory_id'),('subcategories','company_subcategory','subcategory_id')]:
        d[key]=[x[0] for x in c.execute(f'SELECT {col} FROM {table} WHERE company_id=? ORDER BY {col}',(cid,))]
    d['locations']=[dict(x) for x in c.execute('SELECT * FROM location WHERE company_id=? ORDER BY location_id',(cid,))]
    positions={x['location_id']:i for i,x in enumerate(d['locations'],1)}
    for x in c.execute('SELECT s.*,r.information_type,r.location_id,r.size_id,r.role_id,r.maincategory_id,r.subcategory_id,r.evidence_note FROM source_reference r JOIN source s ON s.source_id=r.source_id WHERE r.company_id=? OR r.location_id IN (SELECT location_id FROM location WHERE company_id=?) ORDER BY r.reference_id',(cid,cid)):
        y={k:x[k] for k in SOURCE_FIELDS+['information_type','evidence_note']}; y['location_number']=positions.get(x['location_id']);y['classification_id']=next((x[k] for k in ['size_id','role_id','maincategory_id','subcategory_id'] if x[k] is not None),None);d['sources'].append(y)
    return d


def set_status(c,cid,status,reviewer,note,confirmed=False):
    if status not in ('pending','approved','rejected','blocked'): raise ValueError('Unzulässiger Status.')
    if not c.execute('SELECT 1 FROM company WHERE company_id=?',(cid,)).fetchone(): raise ValueError('Unternehmen nicht vorhanden.')
    if status=='approved':
        if not confirmed or not (reviewer or '').strip(): raise ValueError('Prüfung bestätigen und prüfende Person angeben.')
        if not c.execute('SELECT 1 FROM source_reference WHERE company_id=? OR location_id IN (SELECT location_id FROM location WHERE company_id=?)',(cid,cid)).fetchone(): raise ValueError('Mindestens eine Quellenverknüpfung erforderlich.')
        if not c.execute('SELECT 1 FROM location WHERE company_id=? AND latitude IS NOT NULL AND longitude IS NOT NULL',(cid,)).fetchone(): raise ValueError('Mindestens ein kartierbarer Standort erforderlich.')
    if status in ('rejected','blocked') and not (note or '').strip(): raise ValueError('Bitte eine Begründung angeben.')
    c.execute('UPDATE company SET review_status=?,reviewed_by=?,reviewed_at=?,review_note=? WHERE company_id=?',(status,clean_text(reviewer),datetime.now(timezone.utc).isoformat(timespec='seconds') if status!='pending' else None,clean_text(note),cid))
