"""Point d'entrée : python -m collecteur <commande>.

  inventaire                     étape 1 : sous-comptes et groupes (lecture seule)
  cles                           étape 2 : état des clés « collecteur-stats » et plan de création (lecture seule)
  cles --creer --pilote          crée la clé d'un seul sous-compte et la teste (confirmation demandée)
  cles --creer                   crée toutes les clés manquantes (confirmation demandée)
  collecte [--plan]              étapes 3 à 6, identique à « python collecte.py »
  tableau                        régénère vues, alertes et tableau de bord sans appeler Brevo
"""
from __future__ import annotations

import argparse
import sys

from . import cles, inventaire, journal, routine
from .api import ClientBrevo, ErreurBrevo
from .config import VARIABLE_CLE_MAITRE, CleManquante, charger_reglages, lire_cle, masquer

AIDE_HTTP = {
    401: "clé refusée. Vérifiez BREVO_CLE_MAITRE (clé API v3 du compte maître) ; si les IP autorisées "
         "sont restreintes dans Brevo, l'adresse IP de ce poste doit y figurer.",
    403: "accès refusé. La clé doit être celle du compte maître (Admin), avec accès aux endpoints « corporate ».",
}


def commande_cles(args, log) -> int:
    reglages = charger_reglages()
    nom_cle = reglages["cles"]["nom"]
    maitre = ClientBrevo(lire_cle(VARIABLE_CLE_MAITRE), nom="maître")
    inv = inventaire.charger() or inventaire.executer(maitre)
    sous_comptes = [sc for sc in inv.sous_comptes if sc.actif or reglages["collecte"]["inclure_inactifs"]]
    log.info("Vérification des clés « %s » sur %d sous-comptes…", nom_cle, len(sous_comptes))
    etats = cles.verifier(maitre, sous_comptes, nom_cle)
    print(cles.afficher_etats(etats, nom_cle))

    a_creer = [e for e in etats if e.etat == cles.A_CREER]
    if args.sous_compte:
        a_creer = [e for e in a_creer if e.sous_compte.id == args.sous_compte]
    if args.pilote:
        a_creer = a_creer[:1]
    if not a_creer:
        print("Aucune clé à créer.")
        return 0
    print()
    print(cles.plan_creation(a_creer, reglages))
    if not args.creer:
        print("\nRien n'a été créé. Pour créer : python -m collecteur cles --creer --pilote (un seul sous-compte "
              "d'abord), puis python -m collecteur cles --creer.")
        return 0
    if not sys.stdin.isatty():
        log.error("La création demande une confirmation tapée au clavier : lancez la commande dans un terminal.")
        return 1
    attendu = f"créer {len(a_creer)}"
    if input(f"\nTapez « {attendu} » pour confirmer : ").strip() != attendu:
        print("Confirmation différente : rien n'a été créé.")
        return 1
    resultats = cles.creer(maitre, a_creer, reglages)
    creees = sum(r.creee for r in resultats)
    ok = sum(r.lecture_ok for r in resultats)
    print(f"\n{creees} clé(s) créée(s) et rangée(s) dans .env, {ok} testée(s) avec succès en lecture.")
    for r in resultats:
        if not r.lecture_ok:
            print(f"  - {r.sous_compte.nom} ({r.sous_compte.id}) : {r.message}")
    return 0 if ok == len(a_creer) else 2


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(prog="python -m collecteur", description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    parseur.add_argument("-v", "--verbeux", action="store_true", help="journal détaillé dans la console")
    commandes = parseur.add_subparsers(dest="commande", required=True)
    commandes.add_parser("inventaire", help="étape 1 : sous-comptes et groupes du compte maître (lecture seule)")
    c = commandes.add_parser("cles", help="étape 2 : clés API des sous-comptes")
    c.add_argument("--creer", action="store_true", help="créer les clés manquantes (confirmation demandée)")
    c.add_argument("--pilote", action="store_true", help="ne traiter qu'un seul sous-compte")
    c.add_argument("--sous-compte", type=int, metavar="ID", help="ne traiter que ce sous-compte")
    co = commandes.add_parser("collecte", help="étapes 3 à 6 (identique à python collecte.py)")
    co.add_argument("--plan", action="store_true")
    co.add_argument("--sous-comptes", metavar="ID,ID")
    commandes.add_parser("tableau", help="régénère vues, alertes et tableau de bord sans appeler Brevo")
    args = parseur.parse_args(argv)

    log = journal.configurer(args.verbeux)
    try:
        if args.commande == "collecte":
            ids = {int(x) for x in args.sous_comptes.split(",") if x.strip()} if args.sous_comptes else None
            return routine.executer(ids=ids, plan_seul=args.plan)
        if args.commande == "tableau":
            liste, page = routine.produire_sorties(charger_reglages())
            print(f"{len(liste)} alerte(s). Tableau de bord : {page}" if page else "Aucun relevé à afficher.")
            return 0
        if args.commande == "cles":
            return commande_cles(args, log)
        cle = lire_cle(VARIABLE_CLE_MAITRE)
        log.info("Compte maître, clé %s", masquer(cle))
        print(inventaire.afficher(inventaire.executer(ClientBrevo(cle, nom="maître"))))
        return 0
    except CleManquante as exc:
        log.error("%s", exc)
    except ErreurBrevo as exc:
        log.error("%s%s", exc, f"\n  → {AIDE_HTTP[exc.statut]}" if exc.statut in AIDE_HTTP else "")
    return 1


if __name__ == "__main__":
    sys.exit(main())
