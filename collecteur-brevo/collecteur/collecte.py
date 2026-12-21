"""Étape 3 : collecte V1, une ligne d'indicateurs par sous-compte et par exécution.

Avec la clé de chaque sous-compte (lecture seule) :
  a. Base    GET /contacts?limit=1000&offset=&sort=asc
             → Leads / Abonnés / Cessés selon DATEFIN, leads par source selon CODEJEU.
             Chaque page de contacts est comptée puis jetée : rien n'est gardé du contact.
  b. Envois  GET /emailCampaigns?type=classic&status=sent&statistics=globalStats&startDate=&endDate=
             → campagnes et emails envoyés sur 7, 30 et 90 jours.
  c. Santé   mêmes campagnes, statistiques globales cumulées sur 30 jours
             (délivrés, ouvertures uniques, clics uniques, désinscriptions, hard bounces).

Les taux ne sont pas stockés : ils sont recalculés dans les vues à partir des comptages,
ce qui permet de les agréger correctement par groupe et au global.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Callable

import duckdb

from .api import ClientBrevo, ErreurBrevo, ReglageDebit
from .config import cle_sous_compte
from .inventaire import SousCompte
from .segments import SOURCES, attribut, source_codejeu, statut_datefin
from .stockage import chemin, ecrire_parquet

log = logging.getLogger("collecteur.collecte")

FENETRES = (7, 30, 90)

MESURES_BASE = (
    "nb_contacts", "nb_contacts_annonce", "nb_blacklistes",
    "nb_leads", "nb_abonnes", "nb_cesses", "nb_datefin_invalide",
    *(f"leads_{s}" for s in SOURCES),
)
MESURES_ENVOIS = (
    *(f"campagnes_{j}j" for j in FENETRES),
    *(f"envoyes_{j}j" for j in FENETRES),
    "delivres_30j", "ouvertures_uniques_30j", "ouvertures_mpp_30j", "clics_uniques_30j",
    "desinscriptions_30j", "hard_bounces_30j", "plaintes_30j",
)
# globalStats Brevo → nos colonnes (fenêtre de 30 jours)
STATS_SANTE = {
    "delivered": "delivres_30j",
    "uniqueViews": "ouvertures_uniques_30j",
    "appleMppOpens": "ouvertures_mpp_30j",
    "uniqueClicks": "clics_uniques_30j",
    "unsubscriptions": "desinscriptions_30j",
    "hardBounces": "hard_bounces_30j",
    "complaints": "plaintes_30j",
}

SCHEMA_INDICATEURS = {
    "date_collecte": "DATE",
    "sous_compte_id": "BIGINT",
    "nom": "VARCHAR",
    "groupe_nom": "VARCHAR",
    "base_ok": "BOOLEAN",
    "envois_ok": "BOOLEAN",
    **{m: "BIGINT" for m in MESURES_BASE},
    **{m: "BIGINT" for m in MESURES_ENVOIS},
    "derniere_campagne": "DATE",
    "duree_s": "DOUBLE",
    "nb_appels": "INTEGER",
}
SCHEMA_ECHECS = {
    "date_collecte": "DATE",
    "sous_compte_id": "BIGINT",
    "nom": "VARCHAR",
    "groupe_nom": "VARCHAR",
    "etape": "VARCHAR",  # cle, base, envois
    "statut_http": "INTEGER",
    "message": "VARCHAR",
}

SANS_GROUPE, PLUSIEURS_GROUPES = "(sans groupe)", "(plusieurs groupes)"
LIBELLES_ETAPES = {"cle": "clé", "base": "base", "envois": "envois"}


def libelle_groupe(sc: SousCompte) -> str:
    if not sc.groupes:
        return SANS_GROUPE
    if len(sc.groupes) > 1:
        return PLUSIEURS_GROUPES
    return sc.groupes[0][1]


# -- a. base --------------------------------------------------------------------------
def mesurer_base(client: ClientBrevo, aujourd_hui: date, reglages: dict) -> dict:
    nom_datefin = reglages["attributs"]["datefin"]
    nom_codejeu = reglages["attributs"]["codejeu"]
    taille = int(reglages["collecte"]["taille_page_contacts"])
    compteurs: Counter = Counter()
    meta: dict = {}
    for contact in client.paginer("contacts", "contacts", taille_page=taille, params={"sort": "asc"}, meta=meta):
        attributs = contact.get("attributes") or {}
        compteurs["nb_contacts"] += 1
        if contact.get("emailBlacklisted"):
            compteurs["nb_blacklistes"] += 1
        statut = statut_datefin(attribut(attributs, nom_datefin), aujourd_hui)
        compteurs["nb_datefin_invalide" if statut == "datefin_invalide" else f"nb_{statut}s"] += 1
        if statut == "lead":
            compteurs[f"leads_{source_codejeu(attribut(attributs, nom_codejeu))}"] += 1
        del contact, attributs  # rien du contact ne survit à ce tour de boucle

    resultat = {m: int(compteurs.get(m, 0)) for m in MESURES_BASE}
    resultat["nb_contacts_annonce"] = meta.get("count")
    if isinstance(meta.get("count"), int) and meta["count"] != resultat["nb_contacts"]:
        log.warning("%s : %d contacts lus pour %d annoncés (base modifiée pendant la lecture ?)",
                    client.nom, resultat["nb_contacts"], meta["count"])
    return resultat


# -- b. et c. envois et santé ------------------------------------------------------------
def _horodatage(valeur) -> datetime | None:
    if not valeur:
        return None
    try:
        moment = datetime.fromisoformat(str(valeur).replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def mesurer_envois(client: ClientBrevo, maintenant: datetime) -> dict:
    params = {
        "type": "classic",
        "status": "sent",
        "statistics": "globalStats",
        "startDate": _iso(maintenant - timedelta(days=max(FENETRES))),
        "endDate": _iso(maintenant - timedelta(minutes=1)),  # l'API refuse une date future
        "excludeHtmlContent": "true",
    }
    compteurs: Counter = Counter()
    derniere: datetime | None = None
    for campagne in client.paginer("emailCampaigns", "campaigns", taille_page=50, params=params):
        envoi = _horodatage(campagne.get("sentDate"))
        if envoi is None:
            continue
        age = maintenant - envoi
        stats = (campagne.get("statistics") or {}).get("globalStats") or {}
        envoyes = int(stats.get("sent") or 0)
        for jours in FENETRES:
            if age <= timedelta(days=jours):
                compteurs[f"campagnes_{jours}j"] += 1
                compteurs[f"envoyes_{jours}j"] += envoyes
        if age <= timedelta(days=30):
            for source, cible in STATS_SANTE.items():
                compteurs[cible] += int(stats.get(source) or 0)
        derniere = envoi if derniere is None or envoi > derniere else derniere
    resultat = {m: int(compteurs.get(m, 0)) for m in MESURES_ENVOIS}
    resultat["derniere_campagne"] = derniere.date() if derniere else None
    return resultat


# -- un sous-compte ---------------------------------------------------------------------
@dataclass
class Resultat:
    sous_compte: SousCompte
    groupe_nom: str
    ligne: dict | None = None
    echecs: list[tuple[str, int | None, str]] = field(default_factory=list)  # (étape, statut, message)
    duree_s: float = 0.0
    nb_appels: int = 0

    @property
    def complet(self) -> bool:
        return self.ligne is not None and not self.echecs


def collecter_sous_compte(
    sc: SousCompte,
    cle: str | None,
    *,
    aujourd_hui: date,
    maintenant: datetime,
    reglages: dict,
    fabrique_client: Callable[..., ClientBrevo] = ClientBrevo,
) -> Resultat:
    res = Resultat(sc, libelle_groupe(sc))
    if not cle:
        res.echecs.append(("cle", None, "aucune clé dans .env pour ce sous-compte (étape 2)"))
        return res
    debut = time.monotonic()
    rps = float(reglages["collecte"]["requetes_par_seconde"]) or 4
    client = fabrique_client(cle, nom=sc.nom, reglage=ReglageDebit(intervalle_min=1 / rps))
    ligne: dict = {"base_ok": False, "envois_ok": False}
    for etape, mesure in (
        ("base", lambda: mesurer_base(client, aujourd_hui, reglages)),
        ("envois", lambda: mesurer_envois(client, maintenant)),
    ):
        try:
            ligne.update(mesure())
            ligne[f"{etape}_ok"] = True
        except ErreurBrevo as exc:
            res.echecs.append((etape, exc.statut, str(exc)))
        except Exception as exc:  # une erreur imprévue ne doit pas arrêter les autres sous-comptes
            res.echecs.append((etape, None, f"erreur inattendue ({type(exc).__name__})"))
    res.duree_s = time.monotonic() - debut
    res.nb_appels = client.nb_appels
    if ligne["base_ok"] or ligne["envois_ok"]:
        res.ligne = ligne
    return res


# -- tous les sous-comptes ----------------------------------------------------------------
def collecter(
    sous_comptes: list[SousCompte],
    reglages: dict,
    *,
    aujourd_hui: date | None = None,
    maintenant: datetime | None = None,
    fabrique_client: Callable[..., ClientBrevo] = ClientBrevo,
    trouver_cle: Callable[[int], str | None] = cle_sous_compte,
) -> list[Resultat]:
    aujourd_hui = aujourd_hui or date.today()
    maintenant = maintenant or datetime.now(timezone.utc)
    paralleles = max(1, int(reglages["collecte"]["sous_comptes_en_parallele"]))
    total, faits, verrou = len(sous_comptes), 0, threading.Lock()
    resultats: list[Resultat] = []

    def un(sc: SousCompte) -> Resultat:
        return collecter_sous_compte(sc, trouver_cle(sc.id), aujourd_hui=aujourd_hui, maintenant=maintenant,
                                     reglages=reglages, fabrique_client=fabrique_client)

    with ThreadPoolExecutor(max_workers=paralleles) as pool:
        futurs = {pool.submit(un, sc): sc for sc in sous_comptes}
        for futur in as_completed(futurs):
            res = futur.result()
            with verrou:
                faits += 1
                resultats.append(res)
            if res.complet:
                log.info("[%d/%d] %s : OK, %s contacts, %d campagnes sur 30 j (%.0f s, %d appels)",
                         faits, total, res.sous_compte.nom, f"{res.ligne['nb_contacts']:,}".replace(",", " "),
                         res.ligne["campagnes_30j"], res.duree_s, res.nb_appels)
            else:
                log.warning("[%d/%d] %s : %s", faits, total, res.sous_compte.nom,
                            " ; ".join(f"{LIBELLES_ETAPES[e]} en échec ({m})" for e, _, m in res.echecs))
    return sorted(resultats, key=lambda r: r.sous_compte.id)


# -- enregistrement ------------------------------------------------------------------------
def _lire_existant(fichier, colonnes: list[str]) -> list[tuple]:
    if not fichier.exists():
        return []
    con = duckdb.connect()
    try:
        liste = ", ".join(f'"{c}"' for c in colonnes)
        chemin_sql = str(fichier).replace("'", "''")
        return con.execute(f"SELECT {liste} FROM read_parquet('{chemin_sql}')").fetchall()
    finally:
        con.close()


def enregistrer(resultats: list[Resultat], aujourd_hui: date) -> tuple[int, int]:
    """Écrit data/propre/indicateurs/AAAA-MM-JJ.parquet et echecs/AAAA-MM-JJ.parquet.

    Une relance le même jour (par exemple sur les sous-comptes en échec) remplace leurs
    lignes et garde celles des autres sous-comptes.
    """
    nom_fichier = f"{aujourd_hui:%Y-%m-%d}.parquet"
    ids = {r.sous_compte.id for r in resultats}

    f_ind = chemin("propre", "indicateurs", nom_fichier)
    colonnes = list(SCHEMA_INDICATEURS)
    lignes = [l for l in _lire_existant(f_ind, colonnes) if l[1] not in ids]
    for r in resultats:
        if r.ligne is None:
            continue
        valeurs = {
            "date_collecte": aujourd_hui, "sous_compte_id": r.sous_compte.id, "nom": r.sous_compte.nom,
            "groupe_nom": r.groupe_nom, "duree_s": round(r.duree_s, 1), "nb_appels": r.nb_appels, **r.ligne,
        }
        lignes.append(tuple(valeurs.get(c) for c in colonnes))
    n_ind = ecrire_parquet(f_ind, SCHEMA_INDICATEURS, lignes)

    f_ech = chemin("propre", "echecs", nom_fichier)
    echecs = [l for l in _lire_existant(f_ech, list(SCHEMA_ECHECS)) if l[1] not in ids]
    for r in resultats:
        for etape, statut, message in r.echecs:
            echecs.append((aujourd_hui, r.sous_compte.id, r.sous_compte.nom, r.groupe_nom, etape, statut, message))
    n_ech = ecrire_parquet(f_ech, SCHEMA_ECHECS, echecs)
    return n_ind, n_ech
