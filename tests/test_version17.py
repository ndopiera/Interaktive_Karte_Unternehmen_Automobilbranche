import ast, json, shutil, sqlite3, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
from database import connect,catalog,normalize,blank,size_for,sanitize_ai
from klassifikationen import groessen_migration,klassifikation_speichern
from modell_einstellungen import STANDARD_MODELL,lade_standardmodell,speichere_standardmodell,modelloptionen
from research import rechercheauftrag

class Version17(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
        self.db=self.root/'test.db';shutil.copyfile(ROOT/'01_Database'/'unternehmen_automobilbranche.db',self.db)
    def test_standardmodell_neustart_und_liste(self):
        p=self.root/'modell.txt'
        self.assertEqual(lade_standardmodell(p),'openai-gpt-5.6-sol')
        self.assertEqual(speichere_standardmodell(' test-modell ',p),'test-modell')
        self.assertEqual(lade_standardmodell(p),'test-modell')
        self.assertEqual(modelloptionen('test-modell',['a','test-modell','b'],'b'),['test-modell','b','a'])
        self.assertEqual(modelloptionen('test-modell',[]),['test-modell'])
        with self.assertRaises(ValueError):speichere_standardmodell('a b',p)
        self.assertEqual(lade_standardmodell(p),'test-modell')
    def test_migration_und_sicherung(self):
        # Originalschema ohne neue Spalten, inklusive bestehender Fremdschlüssel.
        sql=(ROOT/'01_Database'/'datenbank_komplett.sql').read_text()
        import re
        sql=re.sub(r'CREATE TABLE unternehmensgroesse\([^\n]*\);','CREATE TABLE unternehmensgroesse(groessen_id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE,definition TEXT);',sql,count=1)
        sql=re.sub(r'(INSERT INTO "unternehmensgroesse" VALUES\(\d+,.*?),\d+,(?:\d+|NULL)\);',r'\1);',sql)
        old=self.root/'old.db'
        with sqlite3.connect(old) as c:c.executescript(sql)
        with connect(old) as c: before=[tuple(r) for r in c.execute('SELECT * FROM unternehmen')]
        b=groessen_migration(old);self.assertTrue(b.is_file());self.assertEqual(b.parent,old.parent/'backups')
        with connect(b) as c:self.assertNotIn('beschaeftigte_min',[r[1] for r in c.execute('PRAGMA table_info(unternehmensgroesse)')])
        with connect(old) as c:
            self.assertEqual(before,[tuple(r) for r in c.execute('SELECT * FROM unternehmen')]);self.assertEqual(size_for(250,catalog(c)),4)
        self.assertIsNone(groessen_migration(old))
    def test_alle_arten_und_zuordnungen(self):
        with connect(self.db) as c:
            tabellen=['unternehmen','standort','quellenverknuepfung','unternehmen_lieferkettenrolle','unternehmen_hauptkategorie','unternehmen_unterkategorie']
            vorher={t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in tabellen}
            rolle=klassifikation_speichern(c,'rollen',None,'Neue Rolle','Definition')
            haupt=klassifikation_speichern(c,'hauptkategorien',None,'Neue Hauptkategorie','Definition')
            sub=klassifikation_speichern(c,'unterkategorien',None,'Neue Unterkategorie','Definition',haupt)
            groesse=klassifikation_speichern(c,'groessen',None,'Manuelle Größe','Definition')
            for art,i in [('rollen',rolle),('hauptkategorien',haupt),('unterkategorien',sub),('groessen',groesse)]:
                klassifikation_speichern(c,art,i,'Geändert '+art,'Neue Definition',haupt if art=='unterkategorien' else None)
            klassifikation_speichern(c,'rollen',1,'OEM neu','Definition geändert')
            self.assertEqual(vorher,{t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in tabellen})
            payload=json.loads(rechercheauftrag('Test',catalog(c),'test')['messages'][1]['content'])['klassifikationen']
            self.assertTrue(any(r['name']=='OEM neu' for r in payload['rollen']))
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_groessen_dynamisch(self):
        with connect(self.db) as c:
            # Originaldatensatz hat keine Beschäftigtenzahlen in dieser Größenklasse.
            klassifikation_speichern(c,'groessen',4,'Großunternehmen','250–999',minimum=250,maximum=999)
            extra=klassifikation_speichern(c,'groessen',None,'Sehr groß','ab 1000',minimum=1000)
            cat=catalog(c)
            self.assertEqual(size_for(999,cat),4);self.assertEqual(size_for(1000,cat),extra)
            d=blank('Test');d['beschaeftigtenzahl']=1000
            self.assertEqual(normalize(d,cat)['groessen_id'],extra)
            result=sanitize_ai(d,cat);self.assertEqual(result['groessen_id'],extra)
            payload=json.loads(rechercheauftrag('Test',cat,'test')['messages'][1]['content'])['klassifikationen']
            self.assertTrue(any(r['groessen_id']==extra and r['beschaeftigte_min']==1000 for r in payload['groessen']))
    def test_schutz_bei_ueberschneidung_und_duplikat(self):
        with connect(self.db) as c:
            for args in [('groessen',None,'Überlappung','D',None,30,70),('rollen',None,'fahrzeughersteller','D'),('unterkategorien',None,'Test','D',999999)]:
                with self.assertRaises(ValueError):klassifikation_speichern(c,*args)
            ident=c.execute('SELECT unterkategorie_id FROM unternehmen_unterkategorie LIMIT 1').fetchone()[0]
            row=c.execute('SELECT * FROM unterkategorie WHERE unterkategorie_id=?',(ident,)).fetchone()
            other=c.execute('SELECT hauptkategorie_id FROM hauptkategorie WHERE hauptkategorie_id<>? LIMIT 1',(row['hauptkategorie_id'],)).fetchone()[0]
            with self.assertRaises(ValueError):klassifikation_speichern(c,'unterkategorien',ident,row['name'],'D',other)
    def test_kompakte_ui(self):
        s=(ROOT/'02_Data_Management'/'app.py').read_text();ast.parse(s)
        self.assertIn("speichern_col.button('Schlüssel speichern'",s);self.assertIn("loeschen_col.button('Schlüssel löschen'",s)
        self.assertIn("speichern_col.button('Token speichern'",s);self.assertIn("loeschen_col.button('Token löschen'",s)
        self.assertNotIn('_delete_confirm',s)
        self.assertIn("st.session_state.setdefault('thki_aktive_auswahl',standardmodell)",s)
        part=s.split('with veroeffentlichung:\n')[1].split('with datensicherung:')[0]
        self.assertEqual(part.count('.button('),2)
        self.assertLess(part.index("'Commit-Nachricht'"),part.index("'Export vorbereiten'"))
        self.assertIn('git.veroeffentlichen(stand,nachricht,vorr[\'info\'])',part)

if __name__=='__main__':unittest.main()
