"""THKI-Schlüssel: Sitzung oder Windows Credential Locker, getrennt von GitHub."""
import os
from github_auth import _vault

SERVICE = 'AutoKarte-THKI-API'
ACCOUNT = 'chat.kiconnect.nrw'


def pruefe_schluessel(token):
    token = token.strip()
    if not token or len(token) > 2500 or any(not 33 <= ord(c) <= 126 for c in token):
        raise ValueError('Bitte einen gültigen THKI-API-Schlüssel ohne Leerzeichen eingeben.')
    return token


def lade_token():
    if os.name != 'nt':
        return ''
    try:
        token = _vault().get_password(SERVICE, ACCOUNT) or ''
        return pruefe_schluessel(token) if token else ''
    except Exception:
        raise RuntimeError('Gespeicherter THKI-Schlüssel konnte nicht aus Windows gelesen werden.') from None


def speichere_token(token):
    token = pruefe_schluessel(token)
    try:
        _vault().set_password(SERVICE, ACCOUNT, token)
    except Exception:
        raise RuntimeError('THKI-Schlüssel konnte nicht im Windows-Anmeldeinformationsspeicher gespeichert werden.') from None


def loesche_token():
    if os.name != 'nt':
        return
    try:
        vault = _vault()
        if vault.get_password(SERVICE, ACCOUNT):
            vault.delete_password(SERVICE, ACCOUNT)
    except Exception:
        raise RuntimeError('Gespeicherter THKI-Schlüssel konnte nicht aus Windows entfernt werden.') from None


def initialer_token():
    """Windows vor Umgebungsvariable; keine Klartext-Dateien."""
    token = lade_token()
    if token:
        return {'token': token, 'dauerhaft': True, 'quelle': 'Windows'}
    token = os.getenv('THKI_API_KEY', '').strip()
    return {'token': pruefe_schluessel(token) if token else '', 'dauerhaft': False,
            'quelle': 'Umgebungsvariable' if token else ''}


def aktualisiere_token(alt, eingabe, dauerhaft):
    token = pruefe_schluessel(eingabe or alt['token'])
    if dauerhaft:
        speichere_token(token)
    else:
        loesche_token()
    return {'token': token, 'dauerhaft': bool(dauerhaft),
            'quelle': 'Windows' if dauerhaft else 'Sitzung'}
