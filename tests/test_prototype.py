import json,shutil,sys,tempfile,unittest,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'02_Data_Management'),str(ROOT/'03_Data_Export')]
from database import connect,catalog,blank,save,load,set_status,sanitize_ai
from research import research
from export_geojson import export

class Prototype(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.db';shutil.copyfile(ROOT/'01_Database'/'automotive_industry_companies.db',self.path)
    def demo(self):
        d=blank('Fiktiver Testbetrieb')
        d.update(website='https://example.org/',description='Test',employee_count=80,size_id=3,roles=[2],categories=[2,4],subcategories=[202,402])
        d['locations']=[dict(city='Köln',latitude=50.94,longitude=6.96,country_code='DE',employee_count=35),dict(city='Bonn')]
        d['sources']=[dict(url='https://example.org/',title='Test',information_type='company',location_number=None,classification_id=None),dict(url='https://example.org/',title='Test',information_type='location',location_number=1,classification_id=None),dict(url='https://example.org/',title='Test',information_type='subcategory',location_number=None,classification_id=202)]
        return d
    def test_seed_and_preview(self):
        with connect(self.path) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(c.execute('SELECT count(*) FROM company').fetchone()[0],36)
            self.assertEqual(c.execute("SELECT count(*) FROM company WHERE review_status='pending'").fetchone()[0],36)
        self.assertEqual(len(export(self.path,Path(self.tmp.name)/'public.json')),0)
        self.assertEqual(len(export(self.path,Path(self.tmp.name)/'preview.json',True)),36)
    def test_save_review_export_and_reset(self):
        with connect(self.path) as c:
            cid=save(c,self.demo());self.assertEqual(c.execute('SELECT review_status FROM company WHERE company_id=?',(cid,)).fetchone()[0],'pending')
            self.assertEqual(c.execute("SELECT count(*) FROM source WHERE url='https://example.org/'").fetchone()[0],1)
            d=load(c,cid);self.assertEqual(len(d['locations']),2);self.assertEqual(d['subcategories'],[202,402]);self.assertEqual(len(d['sources']),3)
            with self.assertRaises(ValueError):set_status(c,cid,'approved','',None,False)
            set_status(c,cid,'approved','TEST','Nur automatisierter Test',True)
        features=export(self.path,Path(self.tmp.name)/'public.json');self.assertEqual(len(features),1);self.assertEqual(features[0]['geometry']['coordinates'],[6.96,50.94])
        with connect(self.path) as c:
            c.execute('UPDATE location SET city=? WHERE company_id=?',('Aachen',cid));self.assertEqual(c.execute('SELECT review_status FROM company WHERE company_id=?',(cid,)).fetchone()[0],'pending')
            d=load(c,cid);d['description']='Änderung';save(c,d,cid);self.assertEqual(c.execute('SELECT count(*) FROM location WHERE company_id=?',(cid,)).fetchone()[0],2);self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(export(self.path,Path(self.tmp.name)/'public.json'),[])
    def test_validation(self):
        d=self.demo();d['categories']=[4]
        with self.assertRaises(ValueError):
            with connect(self.path) as c:save(c,d)
        d=self.demo();d['locations'][0]['longitude']=None
        with self.assertRaises(ValueError):
            with connect(self.path) as c:save(c,d)
        with connect(self.path) as c:self.assertEqual(c.execute('SELECT count(*) FROM company').fetchone()[0],36)
    def test_mock_api(self):
        d=self.demo();d['roles']=[2,999];d['categories']=[4]
        def mock(payload,key):
            self.assertEqual(payload['tools'],[{'type':'web_search'}]);self.assertEqual(payload['text']['format']['strict'],True);self.assertFalse(payload['store'])
            self.assertIn('catalog',json.loads(payload['input']))
            return {'status':'completed','output':[{'type':'web_search_call','status':'completed','action':{'sources':[{'url':'https://example.org/'}]}},{'type':'message','content':[{'type':'output_text','text':json.dumps(d),'annotations':[]}]}]}
        with connect(self.path) as c:
            cat=catalog(c);got,urls=research('Fiktiver Testbetrieb',cat,'fake-test-key',transport=mock);got=sanitize_ai(got,cat);self.assertEqual(got['roles'],[2]);self.assertIn(2,got['categories']);self.assertIn('https://example.org/',urls);self.assertIn('Inhalt noch prüfen',got['sources'][0]['evidence_note']);save(c,got)
    def test_failed_api_no_write(self):
        with connect(self.path) as c:
            with self.assertRaises(RuntimeError):research('Test',catalog(c),'fake',transport=lambda *_:{'status':'incomplete'})
            self.assertEqual(c.execute('SELECT count(*) FROM company').fetchone()[0],36)

if __name__=='__main__':unittest.main(verbosity=2)
