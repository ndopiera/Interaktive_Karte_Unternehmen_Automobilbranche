import json, shutil, sqlite3, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
from database import connect,catalog
from klassifikationen import aktualisiere_klassifikationen, DEFINITIONEN
from research import rechercheauftrag

class Klassifikationen(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'01_Database'/'test.db';self.path.parent.mkdir()
        shutil.copyfile(ROOT/'01_Database'/'unternehmen_automobilbranche.db',self.path)

    def test_vollstaendig(self):
        with connect(self.path) as c:
            for t,n in [('lieferkettenrolle',9),('hauptkategorie',10),('unterkategorie',17),('unternehmensgroesse',4)]:
                self.assertEqual(c.execute(f"SELECT count(*) FROM {t} WHERE length(trim(definition))>0").fetchone()[0],n)
            self.assertEqual(c.execute("SELECT hauptkategorie_id FROM hauptkategorie WHERE name='Recycling'").fetchone()[0],10)
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertIsNone(aktualisiere_klassifikationen(self.path))

    def test_eigene_daten_und_id_erhalten(self):
        with connect(self.path) as c:
            c.execute("DELETE FROM hauptkategorie WHERE name='Recycling'")
            c.execute("INSERT INTO hauptkategorie(hauptkategorie_id,name,definition) VALUES(10,'Eigene Kategorie','Eigene Definition')")
            c.execute("UPDATE lieferkettenrolle SET definition=NULL WHERE rollen_id=1")
            c.execute("UPDATE lieferkettenrolle SET definition='Eigene Definition' WHERE rollen_id=2")
            tables=['unternehmen','standort','quelle','quellenverknuepfung','unternehmen_lieferkettenrolle','unternehmen_hauptkategorie','unternehmen_unterkategorie']
            vorher={t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in tables}
        backup=aktualisiere_klassifikationen(self.path); self.assertTrue(backup.is_file())
        self.assertEqual(backup.parent,self.path.parent/'backups')
        with connect(backup) as c:
            self.assertIsNone(c.execute('SELECT definition FROM lieferkettenrolle WHERE rollen_id=1').fetchone()[0])
        with connect(self.path) as c:
            self.assertEqual(c.execute("SELECT hauptkategorie_id FROM hauptkategorie WHERE name='Recycling'").fetchone()[0],11)
            self.assertEqual(c.execute('SELECT definition FROM lieferkettenrolle WHERE rollen_id=2').fetchone()[0],'Eigene Definition')
            self.assertEqual(c.execute('SELECT definition FROM lieferkettenrolle WHERE rollen_id=1').fetchone()[0],DEFINITIONEN['lieferkettenrolle']['Fahrzeughersteller'])
            self.assertEqual(vorher,{t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in tables})
        self.assertIsNone(aktualisiere_klassifikationen(self.path))

    def test_ki_und_sql(self):
        with connect(self.path) as c:
            data=json.loads(rechercheauftrag('Test',catalog(c),'test')['messages'][1]['content'])['klassifikationen']
            self.assertTrue(all(r['definition'] for rows in data.values() for r in rows))
            self.assertTrue(any(r['name']=='Recycling' for r in data['hauptkategorien']))
            c.execute("DELETE FROM hauptkategorie WHERE name='Recycling'")
            c.execute('UPDATE lieferkettenrolle SET definition=NULL WHERE rollen_id=1')
        with sqlite3.connect(self.path) as c:
            sql=(ROOT/'01_Database'/'klassifikationen_aktualisieren.sql').read_text(encoding='utf-8')
            c.executescript(sql);c.executescript(sql)
            self.assertEqual(c.execute("SELECT count(*) FROM hauptkategorie WHERE name='Recycling'").fetchone()[0],1)
            self.assertTrue(c.execute('SELECT definition FROM lieferkettenrolle WHERE rollen_id=1').fetchone()[0])

if __name__=='__main__':unittest.main()
