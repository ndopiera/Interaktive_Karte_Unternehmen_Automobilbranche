import ast
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'02_Data_Management'))
import thki_auth as auth
import github_auth
TOKEN='synthetischer-testschluessel-123'

class THKIAuth(unittest.TestCase):
    def test_format(self):
        self.assertEqual(auth.pruefe_schluessel(' '+TOKEN+' '),TOKEN)
        for value in ('','abc def','abc\nheader','abc\x00def','äbc'):
            with self.assertRaises(ValueError):auth.pruefe_schluessel(value)

    def test_windows_tresor_getrennt_von_github(self):
        vault=Mock();vault.get_password.return_value=TOKEN
        with patch.object(auth,'_vault',return_value=vault),patch.object(auth.os,'name','nt'):
            auth.speichere_token(TOKEN)
            vault.set_password.assert_called_once_with(auth.SERVICE,auth.ACCOUNT,TOKEN)
            self.assertEqual(auth.lade_token(),TOKEN)
            auth.loesche_token()
            vault.delete_password.assert_called_once_with(auth.SERVICE,auth.ACCOUNT)
        self.assertNotEqual(auth.SERVICE,github_auth.SERVICE)

    def test_windows_vorrang_umgebung(self):
        with patch.dict(os.environ,{'THKI_API_KEY':'umgebungs-test'}),patch.object(auth,'lade_token',return_value=TOKEN):
            self.assertEqual(auth.initialer_token(),{'token':TOKEN,'dauerhaft':True,'quelle':'Windows'})
        with patch.dict(os.environ,{'THKI_API_KEY':'umgebungs-test'}),patch.object(auth,'lade_token',return_value=''):
            self.assertEqual(auth.initialer_token(),{'token':'umgebungs-test','dauerhaft':False,'quelle':'Umgebungsvariable'})

    def test_speichern_sitzung_und_beibehalten(self):
        alt={'token':TOKEN,'dauerhaft':False,'quelle':'Sitzung'}
        with patch.object(auth,'speichere_token') as speichern,patch.object(auth,'loesche_token') as loeschen:
            neu=auth.aktualisiere_token(alt,'',True)
            speichern.assert_called_once_with(TOKEN);loeschen.assert_not_called()
            self.assertTrue(neu['dauerhaft'])
            neu=auth.aktualisiere_token(neu,'neuer-test',False)
            loeschen.assert_called_once();self.assertEqual(neu['token'],'neuer-test');self.assertFalse(neu['dauerhaft'])

    def test_fehler_enthalten_keine_schluessel(self):
        with patch.object(auth,'_vault',side_effect=RuntimeError(TOKEN)),patch.object(auth.os,'name','nt'):
            for call in (auth.lade_token,lambda:auth.speichere_token(TOKEN),auth.loesche_token):
                with self.assertRaises(RuntimeError) as e:call()
                self.assertNotIn(TOKEN,str(e.exception))

    def test_ausserhalb_windows_keine_tresorabfrage(self):
        with patch.object(auth.os,'name','posix'),patch.object(auth,'_vault') as vault:
            self.assertEqual(auth.lade_token(),'');auth.loesche_token();vault.assert_not_called()

    def test_ui_passwortfelder_direkt_sichtbar(self):
        tree=ast.parse((ROOT/'02_Data_Management/app.py').read_text())
        parents={child:node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name) and node.func.value.id=='st' and node.func.attr=='text_input']
        self.assertEqual(len(calls),3)
        for call in calls:
            kw={k.arg:k.value for k in call.keywords}
            if 'type' in kw:
                self.assertEqual(kw['type'].value,'password');self.assertEqual(kw['autocomplete'].value,'new-password')
                node=call; guarded=False
                while node in parents:
                    node=parents[node]
                    if isinstance(node,ast.If) and '_edit' in ast.unparse(node.test):guarded=True
                self.assertFalse(guarded)
            else:self.assertEqual(kw['autocomplete'].value,'off')

    def test_ui_tokenpflicht_und_thki_link(self):
        s=(ROOT/'02_Data_Management/app.py').read_text(encoding='utf-8')
        self.assertNotIn('Lokale Git-Anmeldung verwenden',s)
        self.assertNotIn("auth['modus']",s)
        self.assertIn("git_auth_bereit=bool(token_ziel_ok and auth['token'])",s)
        self.assertIn("disabled=not (token_ziel_ok and auth['token'])",s)
        self.assertIn("st.link_button('THKI-API-Schlüssel erstellen','https://chat.kiconnect.nrw/app')",s)
        self.assertIn('Profil → API-Schlüsselverwaltung',s)
        self.assertEqual(s.count("'Vollständige aktive Systemanweisung'"),1)
