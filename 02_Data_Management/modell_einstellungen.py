"""Lokale, nicht geheime THKI-Modellauswahl; unabhängig von der Modellliste."""
from pathlib import Path
import os
import tempfile

STANDARD_MODELL='openai-gpt-5.6-sol'
MODELL_DATEI=Path(__file__).resolve().with_name('thki_standardmodell_lokal.txt')


def pruefe_modell(modell):
    modell=modell.strip()
    if not modell or len(modell)>250 or any(ch.isspace() or ord(ch)<32 for ch in modell):
        raise ValueError('Bitte eine gültige Modell-ID eingeben.')
    return modell


def lade_standardmodell(pfad=MODELL_DATEI):
    try:
        return pruefe_modell(Path(pfad).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return STANDARD_MODELL


def speichere_standardmodell(modell,pfad=MODELL_DATEI):
    modell=pruefe_modell(modell); pfad=Path(pfad)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=pfad.parent,delete=False) as f:
        tmp=Path(f.name); f.write(modell+'\n')
    try: os.replace(tmp,pfad)
    finally: tmp.unlink(missing_ok=True)
    return modell


def modelloptionen(standard, modelle, auswahl=None):
    # Weder ein neuer Abruf noch eine andere Sortierung wählt das erste Modell automatisch.
    return list(dict.fromkeys([standard]+([auswahl] if auswahl else [])+list(modelle)))
