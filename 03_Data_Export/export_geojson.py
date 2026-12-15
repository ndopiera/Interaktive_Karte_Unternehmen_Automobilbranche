"""One feature per location; by default only approved records, no special icons."""
from pathlib import Path
import sqlite3,json, argparse, math
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'01_Database'/'automotive_industry_companies.db'

def export(db=DB,out=None,preview=False):
    out=Path(out or ROOT/('local_preview' if preview else 'public')/'unternehmen.geojson')
    if preview and (ROOT/'public').resolve() in out.resolve().parents:raise ValueError('Testexport darf nicht im öffentlichen Ordner liegen.')
    with sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True) as c:
        c.row_factory=sqlite3.Row
        rows=c.execute('SELECT l.*,c.name,c.website,c.description,c.employee_count AS company_employees,c.review_status,s.name AS size FROM location l JOIN company c ON c.company_id=l.company_id LEFT JOIN company_size s ON s.size_id=c.size_id WHERE '+('1=1' if preview else "c.review_status='approved'")+' ORDER BY l.location_id').fetchall()
        features=[]; skipped=0
        for row in rows:
            lat,lon=row['latitude'],row['longitude']
            if not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not(-90<=lat<=90 and -180<=lon<=180):skipped+=1;continue
            p={k:row[k] for k in ('company_id','location_id','name','website','description','size','company_employees','employee_count','address_line_1','address_line_2','postal_code','city','state_province_region','country_code')}
            p['latitude']=lat;p['longitude']=lon
            p['address']=', '.join(filter(None,[row['address_line_1'],row['address_line_2'],' '.join(filter(None,[row['postal_code'],row['city']])),row['state_province_region'],row['country_code']]))
            for key,table,junction,idcol in [('roles','supply_chain_role','company_role','role_id'),('categories','main_category','company_category','maincategory_id'),('subcategories','subcategory','company_subcategory','subcategory_id')]:
                values=[x[0] for x in c.execute(f'SELECT t.name FROM {junction} j JOIN {table} t ON t.{idcol}=j.{idcol} WHERE j.company_id=? ORDER BY t.name',(row['company_id'],))]
                p[key]='; '.join(values);p[key+'_filter']=','.join(v.replace(',',' /') for v in values)
            if preview:p['review_status']=row['review_status'];p['test_preview']=True
            features.append({'type':'Feature','id':row['location_id'],'geometry':{'type':'Point','coordinates':[lon,lat]},'properties':p})
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8');tmp.replace(out)
    print(f'{len(features)} Standorte exportiert; {skipped} ohne gültige Koordinaten. {out}')
    return features

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true',help='Lokaler Testexport einschließlich ungeprüfter Daten; nicht veröffentlichen.')
    args=p.parse_args();export(preview=args.preview)
