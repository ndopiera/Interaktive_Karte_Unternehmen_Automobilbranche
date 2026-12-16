import json, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
from database import connect,catalog,size_for,blank,normalize
from klassifikationen import klassifikation_speichern,klassifikation_loeschen,klassifikation_verwendungen,groessen_migration,entferne_entwurfsreferenzen
from research import rechercheauftrag

class Version18(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/'test.db';shutil.copyfile(ROOT/'01_Database'/'unternehmen_automobilbranche.db',self.db)
    def test_loeschen_alle_arten_mit_backup(self):
        with connect(self.db) as c:
            r=klassifikation_speichern(c,'rollen',None,'Testrolle','D')
            h=klassifikation_speichern(c,'hauptkategorien',None,'Testhaupt','D')
            u=klassifikation_speichern(c,'unterkategorien',None,'Testunter','D',h)
            g=klassifikation_speichern(c,'groessen',None,'Testgroesse','D')
            tables=['unternehmen','standort','quelle','quellenverknuepfung','unternehmen_lieferkettenrolle','unternehmen_hauptkategorie','unternehmen_unterkategorie']
            vorher={t:[tuple(x) for x in c.execute('SELECT * FROM '+t)] for t in tables}
        for art,ident in [('rollen',r),('unterkategorien',u),('hauptkategorien',h),('groessen',g)]:
            with connect(self.db) as c: self.assertFalse(any(klassifikation_verwendungen(c,art,ident).values()))
            b=klassifikation_loeschen(art,ident,self.db);self.assertEqual(b.parent,self.db.parent/'backups')
            with connect(b) as c: self.assertTrue(any(x['name'].startswith('Test') for x in catalog(c)[art]))
        with connect(self.db) as c:
            self.assertEqual(vorher,{t:[tuple(x) for x in c.execute('SELECT * FROM '+t)] for t in tables})
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            data=json.loads(rechercheauftrag('Test',catalog(c),'test')['messages'][1]['content'])['klassifikationen']
            self.assertFalse(any(x['name'].startswith('Test') for rows in data.values() for x in rows))
    def test_verwendete_werte_gesperrt(self):
        with connect(self.db) as c:
            for art,t,col in [('rollen','unternehmen_lieferkettenrolle','rollen_id'),('hauptkategorien','unternehmen_hauptkategorie','hauptkategorie_id'),('unterkategorien','unternehmen_unterkategorie','unterkategorie_id'),('groessen','unternehmen','groessen_id')]:
                ident=c.execute(f'SELECT {col} FROM {t} WHERE {col} IS NOT NULL LIMIT 1').fetchone()[0]
                self.assertTrue(klassifikation_verwendungen(c,art,ident)['Unternehmen'])
                with self.assertRaisesRegex(ValueError,'Löschen nicht möglich'): klassifikation_loeschen(art,ident,self.db)
        self.assertFalse((self.db.parent/'backups').exists())
    def test_unterkategorie_und_stammdatenquelle_schuetzen(self):
        with connect(self.db) as c:
            h=klassifikation_speichern(c,'hauptkategorien',None,'Testhaupt','D')
            u=klassifikation_speichern(c,'unterkategorien',None,'Testunter','D',h)
            q=c.execute('SELECT quellen_id FROM quelle LIMIT 1').fetchone()[0]
            c.execute("INSERT INTO quellenverknuepfung(quellen_id,informationsart,unterkategorie_id) VALUES (?,'unterkategorie',?)",(q,u))
        with connect(self.db) as c:
            self.assertEqual(len(klassifikation_verwendungen(c,'hauptkategorien',h)['Unterkategorien']),1)
            self.assertEqual(len(klassifikation_verwendungen(c,'unterkategorien',u)['Quellenverknüpfungen']),1)
        for art,i in [('hauptkategorien',h),('unterkategorien',u)]:
            with self.assertRaisesRegex(ValueError,'Löschen nicht möglich'):klassifikation_loeschen(art,i,self.db)
    def test_backup_fehler_und_veralteter_eintrag(self):
        with connect(self.db) as c:
            r=klassifikation_speichern(c,'rollen',None,'Testrolle','D')
            alt=dict(c.execute('SELECT * FROM lieferkettenrolle WHERE rollen_id=?',(r,)).fetchone())
            klassifikation_speichern(c,'rollen',r,'Testrolle neu','D')
        with self.assertRaisesRegex(ValueError,'zwischenzeitlich'):klassifikation_loeschen('rollen',r,self.db,erwartet=alt)
        with patch('veroeffentlichung.sichere_datenbank',side_effect=OSError('Kein Speicherplatz')):
            with self.assertRaises(OSError):klassifikation_loeschen('rollen',r,self.db)
        with connect(self.db) as c: self.assertTrue(klassifikation_verwendungen(c,'rollen',r)=={'Unternehmen':[],'Quellenverknüpfungen':[],'Unterkategorien':[]})
    def test_recycling_bleibt_geloescht(self):
        klassifikation_loeschen('hauptkategorien',10,self.db)
        self.assertIsNone(groessen_migration(self.db))
        with connect(self.db) as c: self.assertFalse(any(r['name']=='Recycling' for r in catalog(c)['hauptkategorien']))
    def test_leere_groessen(self):
        self.assertIsNone(size_for(500,{'groessen':[]}))
        d=blank('Test');d['beschaeftigtenzahl']=500
        self.assertIsNone(normalize(d,{'groessen':[],'rollen':[],'hauptkategorien':[],'unterkategorien':[]})['groessen_id'])
    def test_entwurf_bereinigen(self):
        d=blank('Test');d['rollen']=[1,2];d['quellenvorschlaege']=[{'informationsart':'rolle','klassifikation_id':1},{'informationsart':'rolle','klassifikation_id':2}]
        state={'draft':d,'draft_0_rollen':[1,2],'review_1_0_rollen':[1,3],'draft_0_beleg_rolle_rollen_id_None_1_anzahl':1,'draft_0_beleg_rolle_rollen_id_None_2_anzahl':2,'draft_0_name':'Test'}
        entferne_entwurfsreferenzen(state,'rollen',1,widgets=True)
        self.assertEqual(state['draft']['rollen'],[2]);self.assertEqual(state['draft_0_rollen'],[2]);self.assertEqual(state['review_1_0_rollen'],[3]);self.assertEqual(len(state['draft']['quellenvorschlaege']),1)
        self.assertNotIn('draft_0_beleg_rolle_rollen_id_None_1_anzahl',state);self.assertEqual(state['draft_0_name'],'Test');self.assertEqual(state['draft_0_beleg_rolle_rollen_id_None_2_anzahl'],2)
