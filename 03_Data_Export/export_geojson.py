"""Ein Kartenobjekt je Standort; regulär nur freigegebene Unternehmen."""
from pathlib import Path
import sqlite3,json, argparse, math
from contextlib import closing
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'01_Database'/'unternehmen_automobilbranche.db'

def export(db=DB,out=None,preview=False):
    out=Path(out or ROOT/('local_preview' if preview else 'public')/'unternehmen.geojson')
    if preview and (ROOT/'public').resolve() in out.resolve().parents:raise ValueError('Testexport darf nicht im öffentlichen Ordner liegen.')
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.row_factory=sqlite3.Row
        rows=c.execute('SELECT l.*,c.name,c.webseite,c.beschreibung,c.beschaeftigtenzahl AS unternehmen_beschaeftigtenzahl,c.freigabestatus,s.name AS groesse FROM standort l JOIN unternehmen c ON c.unternehmen_id=l.unternehmen_id LEFT JOIN unternehmensgroesse s ON s.groessen_id=c.groessen_id WHERE '+('1=1' if preview else "c.freigabestatus='freigegeben'")+' ORDER BY l.standort_id').fetchall()
        features=[]; skipped=0
        for row in rows:
            lat,lon=row['breitengrad'],row['laengengrad']
            if not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not(-90<=lat<=90 and -180<=lon<=180):skipped+=1;continue
            p={k:row[k] for k in ('unternehmen_id','standort_id','name','webseite','beschreibung','groesse','unternehmen_beschaeftigtenzahl','beschaeftigtenzahl','strasse_hausnummer','adresszusatz','postleitzahl','ort','bundesland_region','laendercode')}
            p['breitengrad']=lat;p['laengengrad']=lon
            p['adresse']=', '.join(filter(None,[row['strasse_hausnummer'],row['adresszusatz'],' '.join(filter(None,[row['postleitzahl'],row['ort']])),row['bundesland_region'],row['laendercode']]))
            for key,table,junction,idcol in [('rollen','lieferkettenrolle','unternehmen_lieferkettenrolle','rollen_id'),('hauptkategorien','hauptkategorie','unternehmen_hauptkategorie','hauptkategorie_id'),('unterkategorien','unterkategorie','unternehmen_unterkategorie','unterkategorie_id')]:
                values=[x[0] for x in c.execute(f'SELECT t.name FROM {junction} j JOIN {table} t ON t.{idcol}=j.{idcol} WHERE j.unternehmen_id=? ORDER BY t.name',(row['unternehmen_id'],))]
                p[key]='; '.join(values);p[key+'_filter']=','.join(v.replace(',',' /') for v in values)
            # Alte uMap-Vorlagen bleiben kompatibel; die eigentliche Datenbank ist vollständig deutsch.
            aliases={'company_id':'unternehmen_id','location_id':'standort_id','website':'webseite','description':'beschreibung','size':'groesse','company_employees':'unternehmen_beschaeftigtenzahl','employee_count':'beschaeftigtenzahl','address_line_1':'strasse_hausnummer','address_line_2':'adresszusatz','postal_code':'postleitzahl','city':'ort','state_province_region':'bundesland_region','country_code':'laendercode','latitude':'breitengrad','longitude':'laengengrad','address':'adresse','roles':'rollen','categories':'hauptkategorien','subcategories':'unterkategorien','roles_filter':'rollen_filter','categories_filter':'hauptkategorien_filter','subcategories_filter':'unterkategorien_filter'}
            for alt,neu in aliases.items(): p[alt]=p[neu]
            if preview:p['freigabestatus']=row['freigabestatus'];p['test_preview']=True
            features.append({'type':'Feature','id':row['standort_id'],'geometry':{'type':'Point','coordinates':[lon,lat]},'properties':p})
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8');tmp.replace(out)
    print(f'{len(features)} Standorte exportiert; {skipped} ohne gültige Koordinaten. {out}')
    return features

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true',help='Lokaler Testexport einschließlich ungeprüfter Daten; nicht veröffentlichen.')
    args=p.parse_args();export(preview=args.preview)
