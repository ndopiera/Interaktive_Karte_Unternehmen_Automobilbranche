import os, sys, tempfile, subprocess, unittest
from pathlib import Path
from unittest.mock import patch, Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
from github_auth import TOKEN_CONFIG, TOKEN_ENV, pruefe_token, bereinige_fehler, speichere_token, lade_token, loesche_token, SERVICE
from veroeffentlichung import LokalesGit, GitFehler

# Ausschließlich synthetischer Testwert; nie gegen GitHub eingesetzt.
TOKEN='github_pat_'+'A'*40

class GitHubAuth(unittest.TestCase):
    def test_token_format(self):
        self.assertEqual(pruefe_token(' '+TOKEN+' '),TOKEN)
        for t in ('', 'passwort','ghp_abc','github_pat_'+'A'*20+'\nargument'):
            with self.assertRaises(ValueError): pruefe_token(t)

    def test_echter_git_credential_helper(self):
        env=dict(os.environ, GIT_TERMINAL_PROMPT='0', **{TOKEN_ENV:TOKEN})
        with tempfile.TemporaryDirectory() as d:
            # Git selbst ruft die Shell-Funktion auf, ohne HTTP-Verbindung.
            args=['git','-C',d,*TOKEN_CONFIG,'credential','fill']
            self.assertNotIn(TOKEN,' '.join(args))
            r=subprocess.run(args,input='protocol=https\nhost=github.com\npath=beispiel/karte.git\n\n',text=True,capture_output=True,env=env)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn('password='+TOKEN,r.stdout)
            r=subprocess.run(args,input='protocol=https\nhost=example.org\n\n',text=True,capture_output=True,env=env)
            self.assertNotIn(TOKEN,r.stdout+r.stderr)
            self.assertNotEqual(r.returncode,0)

    def test_token_nur_https_passendes_repo(self):
        git=LokalesGit(token=TOKEN,token_repository='beispiel/karte')
        for url in ('https://github.com/beispiel/karte.git','git@github.com:beispiel/karte.git','https://github.com/andere/karte.git','https://user:pass@github.com/beispiel/karte.git','https://github.com.evil.example/beispiel/karte.git'):
            with patch.object(git,'text',return_value=url):
                if url=='https://github.com/beispiel/karte.git':git._token_ziel()
                else:
                    with self.assertRaises(GitFehler):git._token_ziel()

    def test_token_nur_netzwerkprozess(self):
        git=LokalesGit(token=TOKEN,token_repository='beispiel/karte')
        with patch.object(git,'_token_ziel'),patch('veroeffentlichung.subprocess.run',return_value=subprocess.CompletedProcess([],0,'','')) as run:
            git._run('push','origin','main')
            args,kw=run.call_args
            self.assertNotIn(TOKEN,' '.join(args[0]))
            self.assertEqual(kw['env'][TOKEN_ENV],TOKEN)
            self.assertIn('credential.helper=',args[0])
            git._run('status')
            self.assertNotIn(TOKEN_ENV,run.call_args.kwargs['env'])
        git=LokalesGit()
        with patch('veroeffentlichung.subprocess.run',return_value=subprocess.CompletedProcess([],0,'','')) as run:
            git._run('push','origin','main')
            self.assertNotIn(TOKEN_ENV,run.call_args.kwargs['env'])
            self.assertNotIn('credential.helper=',run.call_args.args[0])

    def test_fehler_ohne_geheimnisse(self):
        git=LokalesGit(token=TOKEN,token_repository='beispiel/karte')
        msg='remote: Permission denied\nfatal: https://user:'+TOKEN+'@github.com/beispiel/karte\nAuthorization: Basic SECRET'
        with patch.object(git,'_token_ziel'),patch('veroeffentlichung.subprocess.run',return_value=subprocess.CompletedProcess([],1,'',msg)):
            with self.assertRaises(GitFehler) as e:git._run('push','origin','main')
        self.assertIn('Permission denied',str(e.exception))
        self.assertNotIn(TOKEN,str(e.exception));self.assertNotIn('SECRET',str(e.exception));self.assertNotIn('user:',str(e.exception))

    def test_windows_tresor_pro_repository(self):
        vault=Mock();vault.get_password.return_value=TOKEN
        with patch('github_auth._vault',return_value=vault),patch('github_auth.os.name','nt'):
            speichere_token('Beispiel/Karte',TOKEN)
            vault.set_password.assert_called_once_with(SERVICE,'beispiel/karte',TOKEN)
            self.assertEqual(lade_token('Beispiel/Karte'),TOKEN)
            loesche_token('Beispiel/Karte')
            vault.delete_password.assert_called_once_with(SERVICE,'beispiel/karte')
        with patch('github_auth._vault',side_effect=RuntimeError(TOKEN)):
            with self.assertRaises(RuntimeError) as e:speichere_token('Beispiel/Karte',TOKEN)
            self.assertNotIn(TOKEN,str(e.exception))
