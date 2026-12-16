import json,shutil,sys,tempfile,unittest,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'02_Data_Management'),str(ROOT/'03_Data_Export')]
from database import connect,catalog,blank,save,load,set_status,sanitize_ai,schema_erweitern,quelle_bearbeiten
from research import research_thki, thki_models
from export_geojson import export

class Prototype(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.db';shutil.copyfile(ROOT/'01_Database'/'unternehmen_automobilbranche.db',self.path)
    def demo(self):
        d=blank('Fiktiver Testbetrieb')
        d.update(webseite='https://example.org/',beschreibung='Test',beschaeftigtenzahl=80,groessen_id=3,rollen=[2],hauptkategorien=[2,4],unterkategorien=[202,402])
        d['standorte']=[dict(ort='Köln',breitengrad=50.94,laengengrad=6.96,laendercode='DE',beschaeftigtenzahl=35),dict(ort='Bonn')]
        d['quellen']=[dict(url='https://example.org/',titel='Test',informationsart='unternehmen',standortnummer=None,klassifikation_id=None),dict(url='https://example.org/',titel='Test',informationsart='standort',standortnummer=1,klassifikation_id=None),dict(url='https://example.org/',titel='Test',informationsart='unterkategorie',standortnummer=None,klassifikation_id=202)]
        return d
    def test_seed_and_preview(self):
        with connect(self.path) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(c.execute('SELECT count(*) FROM unternehmen').fetchone()[0],36)
            self.assertEqual(c.execute("SELECT count(*) FROM unternehmen WHERE freigabestatus='ausstehend'").fetchone()[0],36)
        self.assertEqual(len(export(self.path,Path(self.tmp.name)/'public.json')),0)
        self.assertEqual(len(export(self.path,Path(self.tmp.name)/'preview.json',True)),36)
    def test_save_review_export_and_reset(self):
        with connect(self.path) as c:
            cid=save(c,self.demo());self.assertEqual(c.execute('SELECT freigabestatus FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()[0],'ausstehend')
            self.assertEqual(c.execute("SELECT count(*) FROM quelle WHERE url='https://example.org/'").fetchone()[0],1)
            d=load(c,cid);self.assertEqual(len(d['standorte']),2);self.assertEqual(d['unterkategorien'],[202,402]);self.assertEqual(len(d['quellen']),3)
            with self.assertRaises(ValueError):set_status(c,cid,'freigegeben','',None,False)
            set_status(c,cid,'freigegeben','TEST','Nur automatisierter Test',True)
        features=export(self.path,Path(self.tmp.name)/'public.json');self.assertEqual(len(features),1);self.assertEqual(features[0]['geometry']['coordinates'],[6.96,50.94])
        with connect(self.path) as c:
            c.execute('UPDATE standort SET ort=? WHERE unternehmen_id=?',('Aachen',cid));self.assertEqual(c.execute('SELECT freigabestatus FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()[0],'ausstehend')
            d=load(c,cid);d['beschreibung']='Änderung';save(c,d,cid);self.assertEqual(c.execute('SELECT count(*) FROM standort WHERE unternehmen_id=?',(cid,)).fetchone()[0],2);self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(export(self.path,Path(self.tmp.name)/'public.json'),[])
    def test_validation(self):
        d=self.demo();d['hauptkategorien']=[4]
        with self.assertRaises(ValueError):
            with connect(self.path) as c:save(c,d)
        d=self.demo();d['standorte'][0]['laengengrad']=None
        with self.assertRaises(ValueError):
            with connect(self.path) as c:save(c,d)
        with connect(self.path) as c:self.assertEqual(c.execute('SELECT count(*) FROM unternehmen').fetchone()[0],36)
    def test_mock_api_ohne_websuche(self):
        d=self.demo();d['rollen']=[2,999];d['hauptkategorien']=[4]
        def mock(path,key,payload,timeout):
            self.assertEqual(path,'/chat/completions');self.assertEqual(timeout,30)
            self.assertNotIn('tools',payload);self.assertNotIn('source_text',payload)
            self.assertIn('klassifikationen',json.loads(payload['messages'][1]['content']))
            return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(d)}}]}
        with connect(self.path) as c:
            cat=catalog(c)
            for fn in (research_thki,):
                got,urls=fn('Fiktiver Testbetrieb',cat,'fake-test-key','Modell A',timeout=30,transport=mock)
                got=sanitize_ai(got,cat);self.assertEqual(got['rollen'],[2]);self.assertIn(2,got['hauptkategorien']);self.assertEqual(urls,[]);self.assertEqual(got['quellen'],[])
                self.assertIsNone(got['standorte'][0]['breitengrad']);self.assertIn('ohne Webrecherche',got['recherchehinweis'])
            cid=save(c,got)
            self.assertEqual(load(c,cid)['quellen'],[])
            with self.assertRaises(ValueError):set_status(c,cid,'freigegeben','TEST',None,True)
    def test_rechercheauftrag_und_quellenvorschlaege(self):
        from research import rechercheauftrag
        d=self.demo();d['standorte'].insert(0,{'ort':''})
        d['quellenvorschlaege']=[
            {'url':'https://example.org/bericht','titel':'Bericht','belege':[
                {'datenfeld':'beschreibung'}, {'datenfeld':'webseite'},
                {'datenfeld':'ort','standortnummer':2},
                {'datenfeld':'standort','standortnummer':2},
                {'datenfeld':'ort','standortnummer':1},
                {'datenfeld':'rollen_id','klassifikation_id':2},
                {'datenfeld':'rollen_id','klassifikation_id':999},
                {'datenfeld':'breitengrad','standortnummer':2},
                {'datenfeld':'groessen_id','klassifikation_id':3},
                {'datenfeld':'beschreibung'}]},
            {'titel':'Geschäftsbericht','belege':[{'datenfeld':'beschaeftigtenzahl'}]},
            {'url':'javascript:alert(1)','belege':[{'datenfeld':'name'}]},
            {'url':'https://example.org/','belege':[{'datenfeld':['name']}]},
        ]
        auftraege=[]
        with connect(self.path) as c:
            cat=catalog(c)
            def mock(path,key,payload,timeout):
                self.assertEqual(payload,rechercheauftrag('Fiktiver Testbetrieb',cat,'Modell A'))
                self.assertNotIn('secret',json.dumps(payload));self.assertNotIn('tools',payload)
                return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(d)}}]}
            got,_=research_thki('Fiktiver Testbetrieb',cat,'secret','Modell A',transport=mock,on_request=auftraege.append)
            got=sanitize_ai(got,cat)
            self.assertEqual(len(auftraege),1)
            self.assertEqual(len(got['quellenvorschlaege']),6)
            self.assertEqual([q['standortnummer'] for q in got['quellenvorschlaege'] if q['informationsart']=='standort' and q['datenfeld'] is None],[1])
            self.assertEqual(got['quellen'],[])
            cid=save(c,got);self.assertEqual(load(c,cid)['quellen'],[])
            q=got['quellenvorschlaege'][0];got['quellen']=[dict(q,belegnotiz='KI-Quellenvorschlag; vom Anwender als geprüft übernommen.')]
            save(c,got,cid);self.assertEqual(load(c,cid)['quellen'][0]['datenfeld'],'beschreibung')
            self.assertIn('KI-Quellenvorschlag',load(c,cid)['quellen'][0]['belegnotiz'])

    def test_failed_api_no_write(self):
        with connect(self.path) as c:
            for result in ({'choices':[{'finish_reason':'length','message':{'content':'{}'}}]}, {'choices':[{'finish_reason':'stop','message':{'content':'kein JSON'}}]}):
                with self.assertRaises(RuntimeError):research_thki('Test',catalog(c),'fake','Modell A',transport=lambda *a,**kw:result)
            self.assertEqual(c.execute('SELECT count(*) FROM unternehmen').fetchone()[0],36)
    def test_thki_modelle_und_testanfrage(self):
        from research import pruefe_verbindung
        self.assertEqual(thki_models('fake',lambda p,k:{'data':[{'id':'Modell A'}]}),['Modell A'])
        def mock(path,key,payload,timeout):
            self.assertEqual(path,'/chat/completions');self.assertEqual(payload['model'],'Modell A');self.assertEqual(timeout,30)
            return {'choices':[{'finish_reason':'stop','message':{'content':'Bereit'}}]}
        self.assertEqual(pruefe_verbindung('fake','Modell A',30,transport=mock),'Bereit')
    def test_deutsche_datenbank(self):
        with connect(self.path) as c:
            tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertEqual(tables,{'unternehmen','standort','unternehmensgroesse','lieferkettenrolle','hauptkategorie','unterkategorie','unternehmen_lieferkettenrolle','unternehmen_hauptkategorie','unternehmen_unterkategorie','quelle','quellenverknuepfung'})
            self.assertEqual(c.execute('SELECT name FROM lieferkettenrolle WHERE rollen_id=1').fetchone()[0],'Fahrzeughersteller')
            self.assertEqual(c.execute('SELECT count(*) FROM quelle').fetchone()[0], self.original_count('quelle'))
    def test_feldbezogene_quellen(self):
        d=self.demo();d['quellen'][0]['datenfeld']='webseite';d['quellen'][1]['datenfeld']='ort';d['quellen'][2]['datenfeld']='unterkategorie_id'
        d['quellen'].append(dict(d['quellen'][0],datenfeld='beschreibung'))
        d['quellen'].append(dict(d['quellen'][1],informationsart='beschaeftigte',datenfeld='beschaeftigtenzahl',standortnummer=1))
        with connect(self.path) as c:
            cid=save(c,d);got=load(c,cid)
            self.assertEqual([q['datenfeld'] for q in got['quellen']],['webseite','ort','unterkategorie_id','beschreibung','beschaeftigtenzahl'])
            self.assertEqual(len({q['quellen_id'] for q in got['quellen']}),1)
            self.assertEqual(got['quellen'][-1]['standortnummer'],1)
            save(c,got,cid)
            self.assertEqual(load(c,cid)['quellen'],got['quellen'])
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("UPDATE quellenverknuepfung SET datenfeld='ort' WHERE unternehmen_id=? AND informationsart='unternehmen'",(cid,))
            got['quellen'][0]['datenfeld']='ort'
            with self.assertRaises(ValueError):save(c,got,cid)
    def test_zentrale_quellenbearbeitung(self):
        with connect(self.path) as c:
            cid=save(c,self.demo())
            d=self.demo();d['name']='Zweiter Testbetrieb';cid2=save(c,d)
            for i in (cid,cid2):set_status(c,i,'freigegeben','TEST','Test',True)
            sid=load(c,cid)['quellen'][0]['quellen_id']
            old=dict(c.execute('SELECT * FROM quelle WHERE quellen_id=?',(sid,)).fetchone())
            refs=[tuple(r) for r in c.execute('SELECT * FROM quellenverknuepfung WHERE quellen_id=? ORDER BY verknuepfung_id',(sid,))]
            self.assertEqual(quelle_bearbeiten(c,sid,old),[])
            with self.assertRaises(ValueError):quelle_bearbeiten(c,sid,dict(old,url='javascript:alert(1)'))
            changed=dict(old,titel='Geänderter Titel',url='https://example.org/bericht',notizen='Neue Notiz',abgerufen_am='2026-12-15')
            self.assertEqual(set(quelle_bearbeiten(c,sid,changed)),{cid,cid2})
            self.assertEqual([tuple(r) for r in c.execute('SELECT * FROM quellenverknuepfung WHERE quellen_id=? ORDER BY verknuepfung_id',(sid,))],refs)
            for i in (cid,cid2):
                self.assertEqual(c.execute('SELECT freigabestatus FROM unternehmen WHERE unternehmen_id=?',(i,)).fetchone()[0],'ausstehend')
                self.assertEqual(load(c,i)['quellen'][0]['titel'],'Geänderter Titel')
                self.assertEqual(load(c,i)['quellen'][0]['quellen_id'],sid)
            self.assertEqual(c.execute('SELECT notizen FROM quelle WHERE quellen_id=?',(sid,)).fetchone()[0],'Neue Notiz')
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_bearbeitung_vorhandenes_unternehmen(self):
        with connect(self.path) as c:
            cid=save(c,self.demo());d=load(c,cid)
            locid=d['standorte'][0]['standort_id'];sid=d['quellen'][0]['quellen_id']
            set_status(c,cid,'freigegeben','TEST','Test',True)
            d['name']='Umbenannter Testbetrieb';d['beschreibung']='Neue Beschreibung';d['standorte'][0]['ort']='Aachen';d['rollen']=[2,3]
            self.assertEqual(save(c,d,cid),cid)
            got=load(c,cid)
            self.assertEqual(got['name'],'Umbenannter Testbetrieb');self.assertEqual(got['rollen'],[2,3]);self.assertEqual(got['standorte'][0]['standort_id'],locid)
            self.assertEqual(got['standorte'][0]['ort'],'Aachen');self.assertEqual(got['quellen'][0]['quellen_id'],sid)
            self.assertEqual(len(got['quellen']),3);self.assertEqual(c.execute('SELECT count(*) FROM unternehmen').fetchone()[0],37)
            self.assertEqual(c.execute('SELECT freigabestatus FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()[0],'ausstehend')

    def test_datenpflege_behaelt_alle_statuswerte(self):
        with connect(self.path) as c:
            cid=save(c,self.demo())
            for status in ('freigegeben','gesperrt','abgelehnt','ausstehend'):
                set_status(c,cid,status,'TEST','Prüfnotiz',True)
                vorher=tuple(c.execute('SELECT freigabestatus,geprueft_von,geprueft_am,pruefnotiz FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone())
                d=load(c,cid);d['beschreibung']='Pflege '+status
                quellen=d['quellen'];d['standorte'][0]['ort']='Aachen'
                save(c,d,cid,status_beibehalten=True)
                self.assertEqual(tuple(c.execute('SELECT freigabestatus,geprueft_von,geprueft_am,pruefnotiz FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()),vorher)
                self.assertEqual(load(c,cid)['quellen'],quellen)
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_manuell_direkt_freigeben_und_export(self):
        with connect(self.path) as c:
            cid=save(c,self.demo())
            set_status(c,cid,'freigegeben','TEST','Manuell geprüft',True)
        self.assertEqual(len(export(self.path,Path(self.tmp.name)/'manuell.json')),1)
        # Fehlende Prüfbestätigung: neue Erfassung + Freigabe müssen gemeinsam zurückrollen.
        with self.assertRaises(ValueError):
            with connect(self.path) as c:
                d=self.demo();d['name']='Nicht bestätigter Test';cid2=save(c,d)
                set_status(c,cid2,'freigegeben','TEST',None,False)
        with connect(self.path) as c:
            self.assertIsNone(c.execute("SELECT 1 FROM unternehmen WHERE name='Nicht bestätigter Test'").fetchone())

    def test_pruefmodus_bearbeitung_und_entscheidung_atomar(self):
        with connect(self.path) as c:
            cid=save(c,self.demo());d=load(c,cid);d['beschreibung']='Geprüft und korrigiert'
            save(c,d,cid,status_beibehalten=True);set_status(c,cid,'freigegeben','TEST','Prüfung',True)
        with self.assertRaises(ValueError):
            with connect(self.path) as c:
                d=load(c,cid);d['beschreibung']='Ungespeicherte Änderung'
                save(c,d,cid,status_beibehalten=True);set_status(c,cid,'gesperrt','TEST','',True)
        with connect(self.path) as c:
            self.assertEqual(load(c,cid)['beschreibung'],'Geprüft und korrigiert')
            self.assertEqual(c.execute('SELECT freigabestatus FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()[0],'freigegeben')

    def test_rechercheanweisung_speichern_und_senden(self):
        from research import lade_rechercheanweisung,speichere_rechercheanweisung,STANDARD_RECHERCHEANWEISUNG,rechercheauftrag
        pfad=Path(self.tmp.name)/'anweisung.txt'
        self.assertEqual(lade_rechercheanweisung(pfad),STANDARD_RECHERCHEANWEISUNG)
        text='Bevorzuge Unternehmensstandorte in Aachen. Nur Deutsch.'
        self.assertEqual(speichere_rechercheanweisung(text,pfad),text)
        self.assertEqual(lade_rechercheanweisung(pfad),text)
        with self.assertRaises(ValueError):speichere_rechercheanweisung(' ',pfad)
        self.assertEqual(lade_rechercheanweisung(pfad),text)
        with connect(self.path) as c:
            cat=catalog(c)
            def mock(path,key,payload,timeout):
                self.assertEqual(payload['messages'][0]['content'],text)
                self.assertIn('klassifikationen',json.loads(payload['messages'][1]['content']))
                return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(self.demo())}}]}
            research_thki('Test',cat,'fake','Modell A',transport=mock,anweisung=lade_rechercheanweisung(pfad))
        speichere_rechercheanweisung(STANDARD_RECHERCHEANWEISUNG,pfad)
        self.assertEqual(lade_rechercheanweisung(pfad),STANDARD_RECHERCHEANWEISUNG)

    def test_vollstaendige_systemanweisung_uebernahme(self):
        from research import lade_rechercheanweisung,speichere_rechercheanweisung,rechercheauftrag
        alt=Path(self.tmp.name)/'alt.txt'; neu=Path(self.tmp.name)/'neu.txt'
        alt.write_text('Meine eigene bisherige Anweisung.',encoding='utf-8')
        voll=lade_rechercheanweisung(neu,alt)
        self.assertTrue(voll.startswith('Meine eigene bisherige Anweisung.'))
        self.assertIn('standortnummer',voll)
        self.assertFalse(neu.exists())
        bearbeitet=voll.replace('Maximal drei Standorte.', 'Bevorzuge einen Standort.')
        speichere_rechercheanweisung(bearbeitet,neu)
        self.assertEqual(lade_rechercheanweisung(neu,alt),bearbeitet)
        self.assertEqual(alt.read_text(encoding='utf-8'),'Meine eigene bisherige Anweisung.')
        with connect(self.path) as c:
            request=rechercheauftrag('Beispiel',catalog(c),'Modell',bearbeitet)
        self.assertEqual(request['messages'][0]['content'],bearbeitet)
        self.assertEqual(json.loads(request['messages'][1]['content'])['unternehmen'],'Beispiel')

    def test_migration_mit_sicherung(self):
        path=Path(self.tmp.name)/'01_Database'/'alt.db';path.parent.mkdir();shutil.copyfile(self.path,path)
        with connect(path) as c:
            c.execute('ALTER TABLE quellenverknuepfung DROP COLUMN datenfeld')
            old=[tuple(r) for r in c.execute('SELECT * FROM quellenverknuepfung ORDER BY verknuepfung_id')]
        backup=schema_erweitern(path);self.assertTrue(backup.is_file())
        self.assertEqual(backup.parent,path.parent/'backups')
        self.assertIsNone(schema_erweitern(path))
        with connect(backup) as c:self.assertEqual([tuple(r) for r in c.execute('SELECT * FROM quellenverknuepfung ORDER BY verknuepfung_id')],old)
        with connect(path) as c:
            self.assertEqual([tuple(r) for r in c.execute('SELECT * FROM quellenverknuepfung ORDER BY verknuepfung_id')],[r+(None,) for r in old]);self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_sql_wiederherstellung(self):
        for fname in ('schema.sql','datenbank_komplett.sql'):
            with sqlite3.connect(':memory:') as c:
                c.executescript((ROOT/'01_Database'/fname).read_text(encoding='utf-8'))
                self.assertIn('datenfeld',[r[1] for r in c.execute('PRAGMA table_info(quellenverknuepfung)')]);self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
                if fname=='datenbank_komplett.sql':self.assertEqual(c.execute('SELECT count(*) FROM unternehmen').fetchone()[0],36)
    def original_count(self,t):
        with connect(ROOT/'01_Database'/'unternehmen_automobilbranche.db') as c:return c.execute(f'SELECT count(*) FROM {t}').fetchone()[0]

if __name__=='__main__':unittest.main(verbosity=2)
