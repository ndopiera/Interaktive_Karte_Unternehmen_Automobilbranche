"""Optionaler GitHub-PAT: nur Sitzung oder Windows Credential Locker, nie Git-Dateien."""
import os
import re
import base64

SERVICE = 'AutoKarte-GitHub-PAT'
TOKEN_ENV = 'AUTOKARTE_GITHUB_TOKEN'
# Git wertet credential.helper mit ! als Shell-Funktion aus. Das Geheimnis
# steht ausschließlich in der Umgebung des Netzwerkprozesses, nicht in argv.
HELPER = '''!f() { if test "$1" = get; then proto=; host=; while IFS= read -r line && test -n "$line"; do case "$line" in protocol=*) proto=${line#protocol=};; host=*) host=${line#host=};; esac; done; if test "$proto" = https && test "$host" = github.com; then printf '%s\\n' 'username=x-access-token' "password=$AUTOKARTE_GITHUB_TOKEN"; fi; fi; }; f'''
TOKEN_CONFIG = ('-c', 'credential.helper=', '-c', 'credential.helper='+HELPER,
                '-c', 'credential.useHttpPath=true', '-c', 'http.followRedirects=false',
                '-c', 'http.extraHeader=', '-c', 'http.sslVerify=true', '-c', 'core.askPass=')


def pruefe_token(token):
    token = token.strip()
    if not re.fullmatch(r'(?:github_pat_|ghp_)[A-Za-z0-9_]{10,500}', token):
        raise ValueError('Bitte einen gültigen GitHub Personal Access Token (github_pat_… oder ghp_…) eingeben.')
    return token


def _vault():
    if os.name != 'nt':
        raise RuntimeError('Dauerhafte Token-Speicherung ist in dieser Anwendung nur unter Windows verfügbar.')
    try:
        from keyring.backends.Windows import WinVaultKeyring
        return WinVaultKeyring()
    except Exception:
        raise RuntimeError('Windows-Anmeldeinformationsspeicher nicht verfügbar. Start_Windows.bat ausführen oder nur die Sitzung verwenden.') from None


def lade_token(repo):
    if os.name != 'nt':
        return ''
    try:
        return _vault().get_password(SERVICE, repo.lower()) or ''
    except Exception:
        raise RuntimeError('Gespeicherter GitHub-Token konnte nicht aus Windows gelesen werden.') from None


def speichere_token(repo, token):
    token = pruefe_token(token)
    try:
        _vault().set_password(SERVICE, repo.lower(), token)
    except Exception:
        raise RuntimeError('GitHub-Token konnte nicht im Windows-Anmeldeinformationsspeicher gespeichert werden.') from None


def loesche_token(repo):
    if os.name != 'nt':
        return
    try:
        vault = _vault()
        if vault.get_password(SERVICE, repo.lower()):
            vault.delete_password(SERVICE, repo.lower())
    except Exception:
        raise RuntimeError('Gespeicherter GitHub-Token konnte nicht aus Windows entfernt werden.') from None


def bereinige_fehler(text, token=''):
    # Keine Rohdaten von HTTP-Traces oder Zugangsdaten in der Oberfläche.
    if token:
        for geheim in (token, base64.b64encode(('x-access-token:'+token).encode()).decode()):
            text = text.replace(geheim, '[entfernt]')
    text = re.sub(r'(?i)(?:github_pat_|gh[pousr]_)[A-Za-z0-9_]+', '[entfernt]', text)
    text = re.sub(r'(?i)(https?://)[^\s/@]+@', r'\1[entfernt]@', text)
    text = re.sub(r'(?im)^.*(?:authorization:|password=|proxy-authorization:).*$','[Zugangsdaten entfernt]',text)
    text = re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', text)
    return text.strip()[-1800:]
