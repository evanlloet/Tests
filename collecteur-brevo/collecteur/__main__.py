"""Point d'entrée : python -m collecteur <commande>."""
from __future__ import annotations

import argparse
import sys

from . import inventaire, journal
from .api import ClientBrevo, ErreurBrevo
from .config import VARIABLE_CLE_MAITRE, CleManquante, lire_cle, masquer

AIDE_HTTP = {
    401: "clé refusée. Vérifiez BREVO_CLE_MAITRE (clé API v3 du compte maître) ; si les IP autorisées "
         "sont restreintes dans Brevo, l'adresse IP de ce poste doit y figurer.",
    403: "accès refusé. La clé doit être celle du compte maître (Admin), avec accès aux endpoints « corporate ».",
}


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(prog="python -m collecteur", description=__doc__)
    parseur.add_argument("-v", "--verbeux", action="store_true", help="journal détaillé dans la console")
    commandes = parseur.add_subparsers(dest="commande", required=True)
    commandes.add_parser("inventaire", help="étape 1 : sous-comptes et groupes du compte maître (lecture seule)")
    args = parseur.parse_args(argv)

    log = journal.configurer(args.verbeux)
    try:
        cle = lire_cle(VARIABLE_CLE_MAITRE)
        log.info("Compte maître, clé %s", masquer(cle))
        client = ClientBrevo(cle, nom="maître")
        if args.commande == "inventaire":
            print(inventaire.afficher(inventaire.executer(client)))
        return 0
    except CleManquante as exc:
        log.error("%s", exc)
    except ErreurBrevo as exc:
        log.error("%s%s", exc, f"\n  → {AIDE_HTTP[exc.statut]}" if exc.statut in AIDE_HTTP else "")
    return 1


if __name__ == "__main__":
    sys.exit(main())
