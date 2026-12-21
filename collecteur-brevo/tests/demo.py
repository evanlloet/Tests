"""Tableau de bord de démonstration, sur des données SIMULÉES (aucun appel à Brevo).

    python tests/demo.py [dossier]      (par défaut : data_demo/, à côté de data/)

Génère 8 semaines de relevés fictifs pour 71 sous-comptes et un tableau de bord
marqué « données simulées », pour juger de la mise en page avant la vraie collecte.
"""
import os
import sys
from datetime import date, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE), str(Path(__file__).parent)]

dossier = Path(sys.argv[1] if len(sys.argv) > 1 else RACINE / "data_demo").resolve()
os.environ["COLLECTEUR_DATA"] = str(dossier)
os.environ["COLLECTEUR_ENV"] = str(dossier / ".env.demo")

from simulateur import CLE_MAITRE, FauxBrevo, cle_sc  # noqa: E402

from collecteur import journal, routine  # noqa: E402
from collecteur.api import ClientBrevo  # noqa: E402

faux = FauxBrevo(nb=72, contacts=(1500, 9000))  # 72e inactif : 71 sous-comptes collectés
os.environ["BREVO_CLE_MAITRE"] = CLE_MAITRE
for s in faux.sous_comptes:
    os.environ[f"BREVO_CLE_SC_{s['id']}"] = cle_sc(s["id"])
faux.pannes[faux.sous_comptes[20]["id"]] = 503  # un échec, pour voir son affichage
fabrique = lambda cle, **kw: ClientBrevo(cle, session=faux.session(), dormir=lambda s: None, **kw)  # noqa: E731

journal.configurer()
debut = date(2026, 10, 26)
for semaine in range(8):
    faux.aujourd_hui = debut + timedelta(weeks=semaine)
    routine.executer(fabrique_client=fabrique, aujourd_hui=faux.aujourd_hui, maintenant=faux.maintenant(),
                     bandeau="DONNÉES SIMULÉES : tableau de démonstration, aucun chiffre réel")
