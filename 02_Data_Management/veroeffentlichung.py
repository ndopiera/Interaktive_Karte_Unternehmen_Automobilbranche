"""Lokale SQLite-Sicherung und Veröffentlichung über das bestehende Git-Repository."""
from pathlib import Path
from datetime import datetime
from contextlib import closing
import hashlib
import re
import sqlite3
import tempfile
import uuid
import os
import shutil
import subprocess
from urllib.parse import urlsplit
import sys

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / '01_Database' / 'unternehmen_automobilbranche.db'
DB_PFAD = '01_Database/unternehmen_automobilbranche.db'
WORKFLOW = '.github/workflows/deploy.yml'
EXPORT = '03_Data_Export/export_geojson.py'
BRANCH = 'main'
sys.path.insert(0, str(ROOT / '03_Data_Export'))
from export_geojson import export
from database import backup_ordner
from github_auth import TOKEN_CONFIG, TOKEN_ENV, pruefe_token, bereinige_fehler


def pruefe_datenbank(pfad):
    with closing(sqlite3.connect(Path(pfad).resolve().as_uri()+'?mode=ro', uri=True)) as c:
        if c.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise ValueError('Die Datenbank hat Integritätsfehler.')
        if c.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise ValueError('Die Datenbank enthält ungültige Fremdschlüssel.')
        return dict(c.execute('SELECT freigabestatus,count(*) FROM unternehmen GROUP BY freigabestatus'))


def sichere_datenbank(db=DB, ordner=None):
    """Konsistente Kopie auch bei WAL; nie die Originaldatenbank überschreiben."""
    db = Path(db).resolve()
    ordner = Path(ordner if ordner is not None else backup_ordner(db)).resolve()
    ordner.mkdir(parents=True, exist_ok=True)
    name = f'unternehmen_{datetime.now():%Y-%m-%d_%H-%M-%S}_{uuid.uuid4().hex[:6]}.db'
    ziel = ordner/name
    tmp = ziel.with_suffix('.tmp')
    try:
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro', uri=True, timeout=5)) as quelle, closing(sqlite3.connect(tmp)) as kopie:
            quelle.backup(kopie)
            # Die Sicherung muss als einzelne Datei ohne WAL/SHM nutzbar sein.
            if kopie.execute('PRAGMA journal_mode=DELETE').fetchone()[0].lower()!='delete':
                raise ValueError('Die Sicherung konnte nicht als Einzeldatei abgeschlossen werden.')
        pruefe_datenbank(tmp)
        tmp.replace(ziel)
        return ziel
    finally:
        tmp.unlink(missing_ok=True)
        for suffix in ('-wal','-shm','-journal'):
            Path(str(tmp)+suffix).unlink(missing_ok=True)


def git_sha(daten):
    return hashlib.sha1(f'blob {len(daten)}\0'.encode()+daten).hexdigest()


def vorbereiten(db=DB):
    """Unveränderlicher Veröffentlichungsstand und Vorschau aus derselben Kopie."""
    with tempfile.TemporaryDirectory() as d:
        stand = sichere_datenbank(db, d)
        stats = pruefe_datenbank(stand)
        ausgabe = Path(d)/'unternehmen.geojson'
        features = export(stand, ausgabe, preview=False)
        return {'daten': stand.read_bytes(), 'status': stats, 'standorte': len(features),
                'kartierte_unternehmen': len({x['properties']['unternehmen_id'] for x in features}),
                'geojson': ausgabe.read_bytes(), 'zeit': datetime.now().strftime('%d.%m.%Y %H:%M:%S')}


class GitFehler(RuntimeError):
    pass


def finde_git():
    direkt = shutil.which('git')
    if direkt:
        return direkt
    if os.name == 'nt':
        for basis in (os.getenv('ProgramFiles'), os.getenv('ProgramFiles(x86)'), os.getenv('LOCALAPPDATA')):
            if not basis:
                continue
            for relativ in ('Git/cmd/git.exe', 'Programs/Git/cmd/git.exe'):
                kandidat = Path(basis)/relativ
                if kandidat.is_file():
                    return str(kandidat)
        lokal = os.getenv('LOCALAPPDATA')
        if lokal:
            desktop = Path(lokal)/'GitHubDesktop'
            for app in sorted(desktop.glob('app-*'), reverse=True):
                kandidat = app/'resources/app/git/cmd/git.exe'
                if kandidat.is_file():
                    return str(kandidat)
    raise GitFehler('Git wurde nicht gefunden. Git für Windows installieren und die Anwendung neu starten.')


def repository_name(url):
    """Nur echte GitHub-Remotes; keine Zugangsdaten übernehmen oder anzeigen."""
    url = url.strip()
    if url.startswith('git@github.com:'):
        pfad = url[len('git@github.com:'):]
    else:
        u = urlsplit(url)
        if u.scheme not in ('https', 'ssh') or u.hostname not in ('github.com','ssh.github.com') or u.query or u.fragment:
            raise GitFehler('origin verweist nicht auf ein unterstütztes GitHub-Repository.')
        pfad = u.path.lstrip('/')
    pfad = pfad.removesuffix('/').removesuffix('.git')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+', pfad) or pfad.split('/')[1] in ('.','..'):
        raise GitFehler('GitHub-Repository konnte nicht aus origin ermittelt werden.')
    return pfad


def datei_sha(pfad):
    pfad=Path(pfad)
    # Ein Git-Commit der Hauptdatei allein darf keine offenen WAL-Daten verlieren.
    for suffix in ('-wal','-journal'):
        p=Path(str(pfad)+suffix)
        if p.exists() and p.stat().st_size:
            raise GitFehler('Offenes SQLite-Journal vorhanden. DB Browser bzw. andere Datenbankanwendungen schließen und Export erneut vorbereiten.')
    return git_sha(pfad.read_bytes())


def git_vorschau(db=DB):
    vorher=datei_sha(db)
    stand=vorbereiten(db)
    if datei_sha(db)!=vorher:
        raise GitFehler('Datenbank während der Vorbereitung geändert. Bitte erneut vorbereiten.')
    stand['datei_sha']=vorher
    return stand


class LokalesGit:
    def __init__(self, root=ROOT, git=None, token="", token_repository=""):
        self.root=Path(root).resolve()
        self.db=self.root/DB_PFAD
        self.git=git or finde_git()
        self.token=pruefe_token(token) if token else ""
        self.token_repository=token_repository.lower()

    def _token_ziel(self):
        # Die tatsächlichen, von Git aufgelösten URLs prüfen (inkl. insteadOf).
        abruf=self.text('remote','get-url','--all','origin').splitlines()
        push=self.text('remote','get-url','--push','--all','origin').splitlines()
        if len(abruf)!=1 or len(push)!=1 or not self.token_repository:
            raise GitFehler('Token-Anmeldung benötigt ein eindeutig erkanntes HTTPS-Repository.')
        for url in abruf+push:
            u=urlsplit(url)
            if u.scheme!='https' or u.netloc.lower()!='github.com' or repository_name(url).lower()!=self.token_repository:
                raise GitFehler('Token-Anmeldung benötigt HTTPS-origin ohne Zugangsdaten für das ausgewählte GitHub-Repository. Bitte origin auf die HTTPS-Adresse des Repositorys umstellen.')

    def _run(self,*args, timeout=30, check=True):
        env=os.environ.copy()
        env.pop(TOKEN_ENV,None)
        for k in list(env):
            if k.startswith(('GIT_TRACE','GCM_TRACE')) or k in ('GIT_CURL_VERBOSE','GIT_SSL_NO_VERIFY'):
                env.pop(k,None)
        config=()
        if self.token and args[0] in ('fetch','push','ls-remote'):
            self._token_ziel()
            config=TOKEN_CONFIG
            env[TOKEN_ENV]=self.token
            env.pop('GIT_ASKPASS',None)
            env.pop('SSH_ASKPASS',None)

        env['GIT_TERMINAL_PROMPT']='0'
        env['GCM_INTERACTIVE']='Never'
        # Verhindert, dass eine fremde GIT_DIR/INDEX_FILE-Umgebung den Zielordner umleitet.
        for key in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES'):
            env.pop(key,None)
        try:
            r=subprocess.run([self.git,'-C',str(self.root),*config,*args],capture_output=True,encoding='utf-8',errors='replace',env=env,timeout=timeout)
        except subprocess.TimeoutExpired:
            raise GitFehler('Git-Zeitlimit erreicht. Vor einer Wiederholung den Stand in GitHub Desktop prüfen.') from None
        except OSError:
            raise GitFehler('Git konnte nicht gestartet werden.') from None
        if check and r.returncode:
            if args[0] in ('fetch','push','ls-remote'):
                detail=bereinige_fehler(r.stderr or r.stdout,self.token)
                raise GitFehler(f'Git {args[0]} fehlgeschlagen. Kein erzwungener Push. '+(detail or 'Verbindung, Anmeldung und Berechtigungen prüfen.'))
            raise GitFehler(f'Git-Befehl {args[0]} fehlgeschlagen. Repository, Git-Konfiguration und GitHub Desktop prüfen.')
        return r

    def text(self,*args):
        return self._run(*args).stdout.strip()

    def info(self):
        if Path(self.text('rev-parse','--show-toplevel')).resolve()!=self.root:
            raise GitFehler('Anwendung direkt im Hauptordner des geklonten Repositorys ablegen (nicht in einem zusätzlichen ZIP-Unterordner).')
        repo=repository_name(self.text('remote','get-url','origin'))
        push_urls=self.text('remote','get-url','--push','--all','origin').splitlines()
        if len(push_urls)!=1 or repository_name(push_urls[0]).lower()!=repo.lower():
            raise GitFehler('Abruf- und Push-Ziel von origin stimmen nicht eindeutig überein.')
        branch=self.text('branch','--show-current')
        return {'repository':repo,'branch':branch,'head':self.text('rev-parse','HEAD')}

    def ausstehende_commits(self):
        """Nur lokal bekannter Stand, ohne Netzwerkzugriff."""
        r=self._run('rev-list','--left-right','--count','refs/remotes/origin/main...HEAD',check=False)
        if r.returncode: return None
        hinter,voraus=map(int,r.stdout.split())
        return {'voraus':voraus,'hinter':hinter}

    def verbindung_pruefen(self):
        """Trockenlauf prüft den Push-Weg ohne Änderung am Remote."""
        info=self.info()
        if info['branch']!=BRANCH:
            raise GitFehler('Für die Push-Prüfung bitte auf main wechseln.')
        self._run('push','--dry-run','--no-follow-tags','origin',info['head']+':refs/heads/main',timeout=90)
        return info

    def _sicher(self):
        info=self.info()
        if info['branch']!=BRANCH:
            raise GitFehler('Bitte in GitHub Desktop auf main wechseln. Andere Branches werden nicht veröffentlicht.')
        for marker in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','BISECT_LOG','sequencer'):
            p=Path(self.text('rev-parse','--git-path',marker))
            if (self.root/p).exists():
                raise GitFehler('Ein anderer Git-Vorgang läuft. Bitte zuerst in GitHub Desktop abschließen.')
        for pfad in (WORKFLOW,EXPORT,DB_PFAD):
            self.text('ls-files','--error-unmatch','--',pfad)
        if self.text('status','--porcelain','--',WORKFLOW,EXPORT):
            raise GitFehler('Workflow oder Exportskript noch nicht eingecheckt. Bitte zuerst die Programmdateien über GitHub Desktop committen und pushen.')
        # Unaufgelöste Konflikte auch außerhalb der Datenbank nicht ignorieren.
        if self.text('ls-files','--unmerged'):
            raise GitFehler('Ungeloeste Git-Konflikte. Bitte zuerst in GitHub Desktop beheben.')
        return info

    def veroeffentlichen(self, stand, nachricht, erwartet=None, nur_push=False):
        """Nur DB committen; keine anderen lokalen Änderungen oder fremden Commits pushen."""
        if not stand['standorte']:
            raise GitFehler('Keine kartierbaren freigegebenen Standorte. Keine Veröffentlichung. Eine bewusst leere Karte kann manuell unter Actions veröffentlicht werden.')
        nachricht=nachricht.strip()
        if not nachricht or len(nachricht)>200 or '\n' in nachricht or '\r' in nachricht:
            raise GitFehler('Eine einzeilige Commit-Nachricht (maximal 200 Zeichen) eingeben.')
        info=self._sicher()
        if erwartet and (info['repository']!=erwartet['repository'] or info['branch']!=erwartet['branch']):
            raise GitFehler('Repository oder Branch hat sich geändert. Bitte neu vorbereiten.')
        if datei_sha(self.db)!=stand['datei_sha']:
            raise GitFehler('Datenbank seit der Vorschau geändert. Bitte erneut vorbereiten.')
        self._run('fetch','--no-tags','origin','+refs/heads/main:refs/remotes/origin/main',timeout=90)
        info=self._sicher()
        if erwartet and (info['repository']!=erwartet['repository'] or info['branch']!=erwartet['branch']):
            raise GitFehler('Repository oder Branch hat sich geändert. Bitte neu vorbereiten.')
        remote=self.text('rev-parse','refs/remotes/origin/main')
        head=info['head']
        # Wiederholung nach fehlgeschlagenem Push: nur ein eigener reiner DB-Commit.
        wiederholung=False
        if head!=remote:
            eltern=self.text('rev-list','--parents','-n','1',head).split()
            dateien=self.text('diff','--name-only',remote,head).splitlines()
            titel=self.text('log','-1','--format=%s',head)
            if eltern==[head,remote] and dateien==[DB_PFAD] and titel.startswith('Unternehmensdaten: ') and self.text('rev-parse',head+':'+DB_PFAD)==stand['datei_sha']:
                wiederholung=True
            else:
                raise GitFehler('Lokaler und gemeinsamer Branch unterscheiden sich. Bitte zuerst Fetch/Pull/Push in GitHub Desktop durchführen und SQLite-Konflikte manuell klären. Keine Daten überschrieben.')
        if nur_push and not wiederholung:
            raise GitFehler('Kein passender ausstehender Datenbank-Commit gefunden. Für neue Änderungen Export vorbereiten und Commit & Push wählen.')
        if not wiederholung and self.text('rev-parse',head+':'+DB_PFAD)==stand['datei_sha']:
            return {'commit':head,'repository':info['repository'],'kein_commit':True}
        sicherung=sichere_datenbank(self.db)
        # Kurze Schreibsperre: während des Commits keine Änderung durch eine andere SQLite-Verbindung.
        with closing(sqlite3.connect(self.db,timeout=5)) as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                if datei_sha(self.db)!=stand['datei_sha'] or self.text('rev-parse','HEAD')!=head:
                    raise GitFehler('Datenbank oder Git-Stand hat sich geändert. Bitte erneut vorbereiten.')
                if not wiederholung:
                    self._run('commit','--only','-m','Unternehmensdaten: '+nachricht,'--',DB_PFAD,timeout=90)
                commit=self.text('rev-parse','HEAD')
                if self.text('rev-parse',commit+':'+DB_PFAD)!=stand['datei_sha'] or self.text('diff','--name-only',remote,commit).splitlines()!=[DB_PFAD] or self.text('rev-list','--parents','-n','1',commit).split()!=[commit,remote]:
                    raise GitFehler('Commit entspricht nicht dem geprüften Datenbankstand. Kein Push; bitte GitHub Desktop prüfen.')
            finally:
                c.rollback()
        try:
            if self.info()['repository']!=info['repository']:
                raise GitFehler('Push-Ziel hat sich geändert.')
            self._run('push','--no-follow-tags','origin',commit+':refs/heads/main',timeout=120)
        except GitFehler as e:
            raise GitFehler('Der lokale Commit '+commit[:12]+' bleibt erhalten. '+str(e)+' GitHub-Token und Berechtigungen prüfen und den vorhandenen Commit hier erneut pushen.') from None
        return {'commit':commit,'repository':info['repository'],'sicherung':sicherung.name,'kein_commit':False}
