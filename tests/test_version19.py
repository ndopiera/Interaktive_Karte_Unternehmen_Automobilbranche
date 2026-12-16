import json, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
from database import connect, catalog
from rollen_migration import migriere_lieferkettenrollen, UMBENENNEN, ENTFALLEN
from research import rechercheauftrag

class RollenMigration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'01_Database'/'test.db';self.path.parent.mkdir()
        shutil.copyfile(ROOT/'01_Database'/'unternehmen_automobilbranche.db',self.path)
        with connect(self.path) as c:
            c.execute('PRAGMA user_version=0')
            for i,(alt,neu) in enumerate(list(UMBENENNEN.items())[:4],1):
                c.execute('UPDATE lieferkettenrolle SET name=? WHERE rollen_id=?',(alt,i))
            for i,alt in enumerate(ENTFALLEN,5):
                c.execute('INSERT INTO lieferkettenrolle VALUES(?,?,?)',(i,alt,'Alt'))
            c.execute("INSERT INTO lieferkettenrolle VALUES(99,'Eigene Rolle','Eigen')")
            for cid in (101,102,103,104):
                c.execute('INSERT INTO unternehmen(unternehmen_id,name) VALUES(?,?)',(cid,f'Test {cid}'))
            c.executemany('INSERT INTO unternehmen_lieferkettenrolle VALUES(?,?)',[(101,7),(102,2),(102,5),(103,1),(104,99)])
            c.execute("INSERT INTO quellenverknuepfung(quellen_id,informationsart,unternehmen_id,rollen_id,datenfeld,belegnotiz) VALUES(1,'rolle',101,7,'rollen_id','Altbeleg')")
            c.execute("INSERT INTO quellenverknuepfung(quellen_id,informationsart,rollen_id,belegnotiz) VALUES(1,'rolle',6,'Rollen-Definition')")
            c.execute("UPDATE unternehmen SET freigabestatus='freigegeben',geprueft_von='Test',geprueft_am='2026-12-16' WHERE unternehmen_id IN (101,102,103,104)")

    def test_umstellung_und_sicherung(self):
        with connect(self.path) as c:
            unchanged={t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in ('quelle','standort','unternehmen_hauptkategorie','unternehmen_unterkategorie')}
        backup=migriere_lieferkettenrollen(self.path)
        self.assertEqual(backup.parent,self.path.parent/'backups')
        with connect(backup) as c:
            self.assertEqual(c.execute('SELECT name FROM lieferkettenrolle WHERE rollen_id=7').fetchone()[0],'Indirekter Zulieferer')
            self.assertEqual(c.execute('SELECT count(*) FROM quellenverknuepfung WHERE rollen_id IN (6,7)').fetchone()[0],2)
        with connect(self.path) as c:
            names=dict(c.execute('SELECT rollen_id,name FROM lieferkettenrolle'))
            self.assertEqual(names,{1:'OEM',2:'Tier 1',3:'Tier 2',4:'Tier 3 bis Tier n',8:'Nicht zutreffend',9:'Unbekannt',99:'Eigene Rolle'})
            self.assertEqual([tuple(r) for r in c.execute('SELECT * FROM unternehmen_lieferkettenrolle WHERE unternehmen_id>=101 ORDER BY unternehmen_id')],[(101,9),(102,2),(103,1),(104,99)])
            self.assertEqual(dict(c.execute('SELECT unternehmen_id,freigabestatus FROM unternehmen WHERE unternehmen_id>=101')),{101:'ausstehend',102:'ausstehend',103:'freigegeben',104:'freigegeben'})
            ref=c.execute('SELECT * FROM quellenverknuepfung WHERE unternehmen_id=101').fetchone();self.assertEqual(ref['informationsart'],'unternehmen');self.assertIsNone(ref['rollen_id']);self.assertIn('Altbeleg',ref['belegnotiz']);self.assertIn('Indirekter Zulieferer',ref['belegnotiz'])
            self.assertEqual(unchanged,{t:[tuple(r) for r in c.execute('SELECT * FROM '+t)] for t in unchanged})
            self.assertFalse(c.execute('PRAGMA foreign_key_check').fetchall())
            payload=json.loads(rechercheauftrag('Test',catalog(c),'test')['messages'][1]['content'])['klassifikationen']['rollen']
            self.assertEqual({r['name'] for r in payload},set(names.values()))
        self.assertIsNone(migriere_lieferkettenrollen(self.path))
        with connect(self.path) as c:
            c.execute("UPDATE lieferkettenrolle SET name='Eigener OEM-Name' WHERE rollen_id=1")
        self.assertIsNone(migriere_lieferkettenrollen(self.path))
        with connect(self.path) as c:self.assertEqual(c.execute('SELECT name FROM lieferkettenrolle WHERE rollen_id=1').fetchone()[0],'Eigener OEM-Name')

    def test_backup_fehler_keine_aenderung(self):
        with patch('rollen_migration.sichere_datenbank',side_effect=OSError('Test')):
            with self.assertRaises(OSError):migriere_lieferkettenrollen(self.path)
        with connect(self.path) as c:
            self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],0)
            self.assertEqual(c.execute('SELECT name FROM lieferkettenrolle WHERE rollen_id=1').fetchone()[0],'Fahrzeughersteller')

    def test_bereits_vorhandener_neuer_name(self):
        with connect(self.path) as c:
            c.execute("INSERT INTO lieferkettenrolle VALUES(100,'OEM','Eigene OEM-Definition')")
            c.execute('INSERT INTO unternehmen_lieferkettenrolle VALUES(103,100)')
        migriere_lieferkettenrollen(self.path)
        with connect(self.path) as c:
            self.assertEqual(c.execute("SELECT definition FROM lieferkettenrolle WHERE rollen_id=100").fetchone()[0],'Eigene OEM-Definition')
            self.assertEqual([r[0] for r in c.execute('SELECT rollen_id FROM unternehmen_lieferkettenrolle WHERE unternehmen_id=103')],[100])
            self.assertFalse(c.execute('PRAGMA foreign_key_check').fetchall())
