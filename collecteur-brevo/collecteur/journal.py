"""Journal de l'outil, avec un filtre qui masque clés et adresses email.

Le code n'écrit jamais de donnée personnelle dans le journal ; ce filtre est
une seconde barrière, au cas où un message d'erreur de l'API en contiendrait.
"""
from __future__ import annotations

import logging
import re
import sys
from datetime import date

from .config import dossier_data, masquer

MOTIF_CLE = re.compile(r"\b(?:xkeysib|xsmtpsib)-[A-Za-z0-9-]+")
MOTIF_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def nettoyer(texte: str) -> str:
    texte = MOTIF_CLE.sub(lambda m: masquer(m.group()), texte)
    return MOTIF_EMAIL.sub("[email masqué]", texte)


class FiltreConfidentiel(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = nettoyer(record.getMessage())
        record.args = None
        if record.exc_info and record.exc_info[1] is not None:
            # La trace complète pourrait contenir une URL ou un corps de réponse.
            record.msg += f" [{type(record.exc_info[1]).__name__}]"
            record.exc_info = None
        return True


def configurer(verbeux: bool = False) -> logging.Logger:
    journal = logging.getLogger("collecteur")
    if journal.handlers:
        return journal
    journal.setLevel(logging.DEBUG)
    journal.propagate = False

    console = logging.StreamHandler(sys.stderr)
    console.setLevel(logging.DEBUG if verbeux else logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s  %(message)s"))

    dossier = dossier_data() / "journal"
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = logging.FileHandler(dossier / f"{date.today():%Y-%m-%d}.log", encoding="utf-8")
    fichier.setLevel(logging.DEBUG)
    fichier.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))

    for sortie in (console, fichier):
        sortie.addFilter(FiltreConfidentiel())
        journal.addHandler(sortie)
    # requests/urllib3 n'écrivent pas les en-têtes, mais on les garde discrets.
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    return journal
