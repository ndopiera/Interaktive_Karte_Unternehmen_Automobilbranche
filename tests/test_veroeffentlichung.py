import json, sqlite3, shutil, tempfile, unittest, sys, subprocess
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
from veroeffentlichung import LokalesGit, GitFehler, git_sha, sichere_datenbank, vorbereiten, pruefe_datenbank, git_vorschau, repository_name, DB_PFAD, WORKFLOW, EXPORT
from database import connect, blank, save, set_status

class Veroeffentlichung(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.ordner=Path(self.tmp.name)
        self.db=self.ordner/'test.db'; shutil.copyfile(ROOT/DB_PFAD,self.db)
    def freigeben(self):
        d=blank('Freigegebener Testbetrieb')
        d['standorte']=[dict(ort='Köln',breitengrad=50.94,laengengrad=6.96,laendercode='DE')]
        d['quellen']=[dict(url='https://example.org/',titel='Test',informationsart='unternehmen')]
        with connect(self.db) as c:
            cid=save(c,d);set_status(c,cid,'freigegeben','TEST','Test',True)
        return cid
    def test_sicherung_vollstaendig(self):
        vorher=self.db.read_bytes()
        p=sichere_datenbank(self.db,self.ordner/'backups')
        self.assertEqual(self.db.read_bytes(),vorher)
        self.assertEqual(pruefe_datenbank(p),{'ausstehend':36})
        with closing(sqlite3.connect(p)) as a,closing(sqlite3.connect(self.db)) as b:
            tabellen=[x[0] for x in b.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for t in tabellen:self.assertEqual(a.execute(f'SELECT * FROM {t}').fetchall(),b.execute(f'SELECT * FROM {t}').fetchall())
    def test_standard_sicherung_neben_datenbank(self):
        neuer_ordner=self.ordner/'01_Database';neuer_ordner.mkdir()
        db=neuer_ordner/'test.db';shutil.copyfile(self.db,db)
        p=sichere_datenbank(db)
        self.assertEqual(p.parent,neuer_ordner/'backups')
        self.assertEqual(pruefe_datenbank(p),{'ausstehend':36})
        self.assertFalse((self.ordner/'backups').exists())

    def test_gitignoriert_neue_und_alte_sicherungen(self):
        repo=self.ordner/'repo';repo.mkdir()
        self.git_lokal(repo,'init')
        shutil.copyfile(ROOT/'.gitignore',repo/'.gitignore')
        for pfad in ('01_Database/backups/test.db','backups/test.db'):
            self.assertEqual(self.git_lokal(repo,'check-ignore',pfad),pfad)
        r=subprocess.run(['git','-C',str(repo),'check-ignore',DB_PFAD],capture_output=True)
        self.assertEqual(r.returncode,1)

    def test_sicherung_wal(self):
        with closing(sqlite3.connect(self.db)) as c:
            c.execute('PRAGMA journal_mode=WAL');c.execute("UPDATE unternehmen SET beschreibung='Test WAL' WHERE unternehmen_id=1");c.commit()
            p=sichere_datenbank(self.db,self.ordner/'backups')
            self.assertEqual(list(p.parent.iterdir()),[p])
            with closing(sqlite3.connect(p)) as b:
                self.assertEqual(b.execute('PRAGMA journal_mode').fetchone()[0],'delete')
                self.assertEqual(b.execute('SELECT beschreibung FROM unternehmen WHERE unternehmen_id=1').fetchone()[0],'Test WAL')
    def test_vorschau_nur_freigegeben(self):
        cid=self.freigeben()
        stand=vorbereiten(self.db);f=json.loads(stand['geojson'])['features']
        self.assertEqual(stand['standorte'],1);self.assertEqual(stand['status'],{'ausstehend':36,'freigegeben':1})
        self.assertEqual(f[0]['properties']['unternehmen_id'],cid)
        self.assertEqual(git_sha(stand['daten']),git_sha(vorbereiten(self.db)['daten']))
        with connect(self.db) as c:set_status(c,cid,'gesperrt','TEST','Test',True)
        self.assertEqual(vorbereiten(self.db)['standorte'],0)
        self.assertEqual(len(json.loads(stand['geojson'])['features']),1)

    def test_repository_erkennung(self):
        for url in ('https://github.com/beispiel/karte.git','git@github.com:beispiel/karte.git','ssh://git@ssh.github.com:443/beispiel/karte.git'):
            self.assertEqual(repository_name(url),'beispiel/karte')
        for url in ('https://github.com.evil.example/beispiel/karte','https://github.com/beispiel/karte?x=1','https://github.com/beispiel/..'):
            with self.assertRaises(GitFehler):repository_name(url)

    def git_lokal(self, pfad, *args):
        return subprocess.check_output(['git','-C',str(pfad),*args],stderr=subprocess.STDOUT,text=True).strip()

    def repo(self):
        self.repo_dir=self.ordner/'repo';self.repo_dir.mkdir()
        self.remote_dir=self.ordner/'remote.git';self.remote_dir.mkdir()
        g=self.git_lokal
        g(self.remote_dir,'init','--bare','--initial-branch=main')
        g(self.repo_dir,'init','--initial-branch=main')
        g(self.repo_dir,'config','user.name','Test');g(self.repo_dir,'config','user.email','test@example.org')
        for p in (DB_PFAD,WORKFLOW,EXPORT):
            target=self.repo_dir/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,target)
        (self.repo_dir/'README.md').write_text('alt')
        g(self.repo_dir,'add','.');g(self.repo_dir,'commit','-m','Initial')
        g(self.repo_dir,'remote','add','origin',str(self.remote_dir));g(self.repo_dir,'push','-u','origin','main')
        # Lokaler Testserver statt echtem GitHub; alle Git-Operationen sind echt.
        patcher=patch('veroeffentlichung.repository_name',return_value='beispiel/karte');patcher.start();self.addCleanup(patcher.stop)
        self.db=self.repo_dir/DB_PFAD
        return LokalesGit(self.repo_dir)

    def test_commit_push_nur_datenbank(self):
        git=self.repo(); self.freigeben()
        (self.repo_dir/'README.md').write_text('andere Aenderung');self.git_lokal(self.repo_dir,'add','README.md')
        stand=git_vorschau(self.db)
        r=git.veroeffentlichen(stand,'Test',git.info())
        self.assertFalse(r['kein_commit'])
        self.assertEqual(self.git_lokal(self.remote_dir,'rev-parse','main'),r['commit'])
        self.assertEqual(self.git_lokal(self.repo_dir,'diff-tree','--no-commit-id','--name-only','-r','HEAD'),DB_PFAD)
        self.assertEqual(self.git_lokal(self.repo_dir,'diff','--cached','--name-only'),'README.md')
        self.assertTrue((self.repo_dir/'01_Database'/'backups'/r['sicherung']).is_file())
        self.assertTrue(git.veroeffentlichen(git_vorschau(self.db),'Noch einmal')['kein_commit'])

    def test_leerer_export_gesperrt(self):
        git=self.repo()
        with self.assertRaises(GitFehler):git.veroeffentlichen(git_vorschau(self.db),'Leer')

    def test_veralteter_entwurf(self):
        git=self.repo(); self.freigeben();stand=git_vorschau(self.db)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE unternehmen SET beschreibung='Aenderung' WHERE unternehmen_id=1")
        with self.assertRaisesRegex(GitFehler,'seit der Vorschau'):git.veroeffentlichen(stand,'Test')

    def test_fremder_commit_blockiert(self):
        git=self.repo();self.freigeben()
        (self.repo_dir/'README.md').write_text('fremder Commit');self.git_lokal(self.repo_dir,'commit','-am','Anderer Commit')
        with self.assertRaisesRegex(GitFehler,'Branch unterscheiden'):git.veroeffentlichen(git_vorschau(self.db),'Test')

    def test_remote_voraus_blockiert(self):
        git=self.repo();self.freigeben()
        andere=self.ordner/'andere';subprocess.check_call(['git','clone',str(self.remote_dir),str(andere)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.git_lokal(andere,'config','user.name','Andere');self.git_lokal(andere,'config','user.email','andere@example.org')
        (andere/'README.md').write_text('Remote-Aenderung');self.git_lokal(andere,'commit','-am','Remote');self.git_lokal(andere,'push','origin','main')
        with self.assertRaisesRegex(GitFehler,'Branch unterscheiden'):git.veroeffentlichen(git_vorschau(self.db),'Test')

    def test_push_wiederholung(self):
        git=self.repo();self.freigeben();stand=git_vorschau(self.db);run=git._run
        def fail(*args,**kwargs):
            if args[0]=='push':raise GitFehler('Testfehler')
            return run(*args,**kwargs)
        with patch.object(git,'_run',side_effect=fail):
            with self.assertRaisesRegex(GitFehler,'lokale Commit'):git.veroeffentlichen(stand,'Test')
        head=git.info()['head'];r=git.veroeffentlichen(git_vorschau(self.db),'Test erneut')
        self.assertEqual(r['commit'],head)
        self.assertEqual(self.git_lokal(self.remote_dir,'rev-parse','main'),head)

    def test_nur_push_wiederholung_ohne_neuen_commit(self):
        git=self.repo();self.freigeben();stand=git_vorschau(self.db)
        start=git.info()['head'];run=git._run
        self.assertEqual(git.ausstehende_commits(),{'voraus':0,'hinter':0})
        with self.assertRaisesRegex(GitFehler,'Kein passender'):
            git.veroeffentlichen(stand,'Test',nur_push=True)
        self.assertEqual(git.info()['head'],start)
        def fail(*args,**kwargs):
            if args[0]=='push':raise GitFehler('Testfehler')
            return run(*args,**kwargs)
        with patch.object(git,'_run',side_effect=fail):
            with self.assertRaisesRegex(GitFehler,'lokale Commit'):git.veroeffentlichen(stand,'Test')
        head=git.info()['head']
        self.assertEqual(git.ausstehende_commits(),{'voraus':1,'hinter':0})
        git.verbindung_pruefen()
        self.assertEqual(self.git_lokal(self.remote_dir,'rev-parse','main'),start)
        r=git.veroeffentlichen(git_vorschau(self.db),'Test erneut',nur_push=True)
        self.assertEqual(r['commit'],head)
        self.assertEqual(self.git_lokal(self.remote_dir,'rev-parse','main'),head)
        self.assertEqual(git.ausstehende_commits(),{'voraus':0,'hinter':0})

    def test_workflow_nicht_committet(self):
        git=self.repo();self.freigeben();(self.repo_dir/WORKFLOW).write_text('alt')
        with self.assertRaisesRegex(GitFehler,'noch nicht eingecheckt'):git.veroeffentlichen(git_vorschau(self.db),'Test')

if __name__=='__main__':unittest.main()
