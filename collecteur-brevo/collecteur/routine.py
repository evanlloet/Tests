"""Étape 7 : la routine complète, lancée par « python collecte.py ».

  1. inventaire des sous-comptes (compte maître) ; en cas d'échec, reprise du dernier inventaire enregistré
  2. collecte des indicateurs, sous-compte par sous-compte (clés BREVO_CLE_SC_<id> de .env)
  3. vues d'agrégat, alertes, export Parquet, tableau de bord HTML
  4. résumé : sous-comptes traités, en échec, durée, alertes

Code de sortie : 0 si tout est lu, 2 si au moins un sous-compte est en échec, 1 si la routine n'a pas pu tourner.
"""
from __future__ import annotations

import argparse
import logging
import math
import time
from collections import Counter
from datetime import date, datetime

import duckdb

from . import alertes as alertes_mod
from . import collecte, inventaire, journal, tableau_de_bord, vues
from .api import ClientBrevo, ErreurBrevo, ReglageDebit
from .config import VARIABLE_CLE_MAITRE, CleManquante, charger_reglages, cle_sous_compte, lire_cle, masquer
from .inventaire import SousCompte, tableau
from .stockage import base, rafraichir_vues

log = logging.getLogger("collecteur.routine")


def _duree(secondes: float) -> str:
    secondes = int(round(secondes))
    h, reste = divmod(secondes, 3600)
    m, s = divmod(reste, 60)
    return f"{h} h {m:02d} min" if h else f"{m} min {s:02d} s" if m else f"{s} s"


def _nombre(n: float) -> str:
    return f"{n:,.0f}".replace(",", " ")


def choisir_cibles(inv: inventaire.Inventaire, reglages: dict, ids: set[int] | None):
    inclure_inactifs = bool(reglages["collecte"]["inclure_inactifs"])
    cibles = [sc for sc in inv.sous_comptes if sc.actif or inclure_inactifs]
    ignores = [sc for sc in inv.sous_comptes if not (sc.actif or inclure_inactifs)]
    if ids:
        inconnus = ids - {sc.id for sc in inv.sous_comptes}
        if inconnus:
            log.warning("Sous-comptes inconnus ignorés : %s", ", ".join(map(str, sorted(inconnus))))
        cibles = [sc for sc in cibles if sc.id in ids]
    return cibles, ignores


def plan(cibles: list[SousCompte], reglages: dict, fabrique_client=ClientBrevo) -> str:
    """Estimation de la collecte : un appel par sous-compte (GET /contacts?limit=1) pour compter les contacts."""
    taille = int(reglages["collecte"]["taille_page_contacts"])
    rps = float(reglages["collecte"]["requetes_par_seconde"]) or 4
    paralleles = max(1, int(reglages["collecte"]["sous_comptes_en_parallele"]))
    lignes, total_appels, total_contacts, sans_cle = [], 0, 0, 0
    for sc in cibles:
        cle = cle_sous_compte(sc.id)
        if not cle:
            sans_cle += 1
            lignes.append([sc.id, sc.nom, "absente", "", ""])
            continue
        try:
            n = int((fabrique_client(cle, nom=sc.nom, reglage=ReglageDebit(intervalle_min=1 / rps))
                     .get("contacts", {"limit": 1}) or {}).get("count") or 0)
        except ErreurBrevo as exc:
            lignes.append([sc.id, sc.nom, masquer(cle), "erreur", str(exc)[:60]])
            continue
        appels = math.ceil(n / taille) + 2
        total_appels += appels
        total_contacts += n
        lignes.append([sc.id, sc.nom, masquer(cle), _nombre(n), appels])
    duree = total_appels / rps / paralleles
    return (
        f"Plan de collecte : {len(cibles)} sous-comptes, {sans_cle} sans clé\n\n"
        + tableau(["Id", "Sous-compte", "Clé", "Contacts", "Appels"], lignes)
        + f"\n\nTotal : {_nombre(total_contacts)} contacts, environ {_nombre(total_appels)} appels API "
          f"({paralleles} sous-comptes en parallèle, {rps:g} requêtes/s par clé) : au moins {_duree(duree)}, "
          f"sans compter le temps de réponse de Brevo.\n"
          f"Les contacts sont lus page par page (1 000 au plus), comptés puis oubliés.\n"
    )


def resume(jour: date, resultats: list[collecte.Resultat], ignores: list[SousCompte],
           liste_alertes: list, duree_s: float, appels_maitre: int, page) -> str:
    complets = [r for r in resultats if r.complet]
    partiels = [r for r in resultats if r.ligne is not None and r.echecs]
    sans_cle = [r for r in resultats if r.ligne is None and any(e == "cle" for e, _, _ in r.echecs)]
    echecs = [r for r in resultats if r.ligne is None and r not in sans_cle]
    appels = appels_maitre + sum(r.nb_appels for r in resultats)
    lignes = [
        f"Résumé de la collecte du {jour:%d/%m/%Y}",
        f"  Sous-comptes traités : {len(complets) + len(partiels)} / {len(resultats)}"
        + (f" ({len(ignores)} inactif(s) ignoré(s))" if ignores else ""),
        f"  Complets : {len(complets)} · partiels : {len(partiels)} · en échec : {len(echecs)} · sans clé : {len(sans_cle)}",
    ]
    problemes = partiels + echecs + sans_cle
    if problemes:
        lignes.append("  Détail des échecs :")
        for r in sorted(problemes, key=lambda r: r.sous_compte.nom.lower()):
            detail = " ; ".join(f"{collecte.LIBELLES_ETAPES[e]} : {m}" for e, _, m in r.echecs)
            lignes.append(f"    - {r.sous_compte.nom} ({r.sous_compte.id}) : {detail}")
    lignes.append(f"  Durée : {_duree(duree_s)} · appels API : {_nombre(appels)}")
    if liste_alertes:
        par_type = Counter(alertes_mod.LIBELLES.get(a.type, a.type) for a in liste_alertes)
        marques = len({a.sous_compte_id for a in liste_alertes})
        lignes.append(f"  Alertes : {len(liste_alertes)} sur {marques} marque(s) ("
                      + ", ".join(f"{t.lower()} : {n}" for t, n in par_type.most_common()) + ")")
    else:
        lignes.append("  Alertes : aucune")
    lignes.append(f"  Tableau de bord : {page}")
    a_relancer = sorted({r.sous_compte.id for r in partiels + echecs})
    if a_relancer:
        lignes.append(f"  Relancer les échecs : python collecte.py --sous-comptes {','.join(map(str, a_relancer))}")
    return "\n".join(lignes) + "\n"


def produire_sorties(reglages: dict, *, bandeau: str | None = None):
    """Vues, alertes, exports et tableau de bord à partir des Parquet déjà écrits."""
    con = duckdb.connect(str(base()))
    try:
        rafraichir_vues(con)
        jour = con.execute("SELECT max(date_collecte) FROM indicateurs").fetchone()[0] \
            if "indicateurs" in {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()} \
            else None
        if jour is None:
            return [], None
        vues.construire(con)
        liste = alertes_mod.calculer(con, reglages)
        alertes_mod.enregistrer(liste, jour)
        rafraichir_vues(con)
        vues.exporter(con)
        page = tableau_de_bord.generer(con, reglages, bandeau=bandeau)
    finally:
        con.close()
    return liste, page


def executer(*, ids: set[int] | None = None, plan_seul: bool = False, fabrique_client=ClientBrevo,
             aujourd_hui: date | None = None, maintenant: datetime | None = None, bandeau: str | None = None) -> int:
    debut = time.monotonic()
    reglages = charger_reglages()
    jour = aujourd_hui or date.today()
    cle = lire_cle(VARIABLE_CLE_MAITRE)
    log.info("Compte maître, clé %s", masquer(cle))
    maitre = fabrique_client(cle, nom="maître")
    try:
        inv = inventaire.executer(maitre, aujourd_hui=jour)
    except ErreurBrevo as exc:
        inv = inventaire.charger()
        if inv is None:
            raise
        log.warning("Inventaire impossible (%s) : reprise de celui du %s", exc, f"{inv.date_inventaire:%d/%m/%Y}")
    cibles, ignores = choisir_cibles(inv, reglages, ids)

    if plan_seul:
        print(plan(cibles, reglages, fabrique_client))
        return 0

    log.info("Collecte de %d sous-comptes…", len(cibles))
    resultats = collecte.collecter(cibles, reglages, aujourd_hui=jour, maintenant=maintenant,
                                   fabrique_client=fabrique_client)
    collecte.enregistrer(resultats, jour)
    liste, page = produire_sorties(reglages, bandeau=bandeau)
    if page is None:
        log.error("Aucun sous-compte n'a pu être lu : pas de tableau de bord.")
    print(resume(jour, resultats, ignores, liste, time.monotonic() - debut, maitre.nb_appels, page))
    return 2 if any(r.echecs for r in resultats) else 0


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(
        prog="python collecte.py",
        description="Collecte hebdomadaire Brevo : inventaire, indicateurs, vues, alertes, tableau de bord.")
    parseur.add_argument("--plan", action="store_true",
                         help="montrer ce que la collecte va faire (1 appel par sous-compte), sans collecter")
    parseur.add_argument("--sous-comptes", metavar="ID,ID",
                         help="ne collecter que ces sous-comptes (par exemple pour relancer des échecs)")
    parseur.add_argument("-v", "--verbeux", action="store_true", help="journal détaillé dans la console")
    args = parseur.parse_args(argv)
    journal.configurer(args.verbeux)
    ids = {int(x) for x in args.sous_comptes.split(",") if x.strip()} if args.sous_comptes else None
    try:
        return executer(ids=ids, plan_seul=args.plan)
    except CleManquante as exc:
        log.error("%s", exc)
    except ErreurBrevo as exc:
        log.error("%s", exc)
    except KeyboardInterrupt:
        log.error("Interrompu : les sous-comptes déjà lus ne sont pas enregistrés, relancez la commande.")
    return 1
