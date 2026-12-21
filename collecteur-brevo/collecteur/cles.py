"""Étape 2 : clés API « collecteur-stats » des sous-comptes.

Vérification (lecture seule) : GET /corporate/subAccount/{id}/key pour chaque sous-compte,
et présence de BREVO_CLE_SC_<id> dans .env. La réponse de Brevo contient l'email du
créateur de chaque clé : ce champ est ignoré, rien n'en est gardé.

Création (la seule écriture de l'outil, après accord) : POST /corporate/subAccount/{id}/key
avec { name, access_mode, privileges }. La valeur complète n'est renvoyée qu'une fois :
elle est écrite aussitôt dans .env, jamais affichée. La clé est ensuite testée en lecture
(GET /contacts?limit=1 et GET /emailCampaigns?limit=1).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

from .api import ClientBrevo, ErreurBrevo
from .config import ajouter_au_env, cle_sous_compte, masquer, variable_cle_sous_compte
from .inventaire import SousCompte, tableau

log = logging.getLogger("collecteur.cles")

PRETE, A_CREER, A_RECUPERER, ERREUR = "prête", "à créer", "à récupérer", "erreur"


@dataclass
class EtatCle:
    sous_compte: SousCompte
    cle_brevo: bool = False
    statut_brevo: str | None = None
    mode_brevo: str | None = None
    cle_env: bool = False
    erreur: str | None = None

    @property
    def etat(self) -> str:
        if self.erreur:
            return ERREUR
        if self.cle_brevo:
            return PRETE if self.cle_env else A_RECUPERER
        return A_CREER


def verifier(maitre: ClientBrevo, sous_comptes: list[SousCompte], nom_cle: str,
             trouver_cle: Callable[[int], str | None] = cle_sous_compte) -> list[EtatCle]:
    etats = []
    for sc in sous_comptes:
        etat = EtatCle(sc, cle_env=bool(trouver_cle(sc.id)))
        try:
            reponse = maitre.get(f"corporate/subAccount/{sc.id}/key") or {}
            for cle in reponse.get("keys") or []:
                if str(cle.get("name") or "").strip() == nom_cle:
                    etat.cle_brevo = True
                    etat.statut_brevo = cle.get("status")
                    etat.mode_brevo = cle.get("access_mode") or "full"
                    break
        except ErreurBrevo as exc:
            etat.erreur = str(exc)
        etats.append(etat)
    return etats


def afficher_etats(etats: list[EtatCle], nom_cle: str) -> str:
    lignes = [[e.sous_compte.id, e.sous_compte.nom, "oui" if e.cle_brevo else "non",
               e.mode_brevo or "", "oui" if e.cle_env else "non", e.etat.upper() if e.etat != PRETE else e.etat]
              for e in sorted(etats, key=lambda e: e.sous_compte.nom.lower())]
    detail = tableau(["Id", "Sous-compte", f"« {nom_cle} » dans Brevo", "Accès", "Dans .env", "État"], lignes)
    compte = {s: sum(e.etat == s for e in etats) for s in (PRETE, A_CREER, A_RECUPERER, ERREUR)}
    resume = "  ".join(f"{s} : {n}" for s, n in compte.items())
    notes = []
    if compte[A_RECUPERER]:
        notes.append("« à récupérer » : la clé existe dans Brevo mais sa valeur n'est pas dans .env. Brevo ne "
                     "la redonne jamais. Si vous l'avez, ajoutez-la dans .env ; sinon il faudra la supprimer "
                     "dans Brevo (l'outil ne supprime rien) puis la recréer.")
    erreurs = [e for e in etats if e.erreur]
    for e in erreurs:
        notes.append(f"{e.sous_compte.nom} : {e.erreur}")
    return f"{detail}\n\n{resume}\n" + "".join(f"\n- {n}" for n in notes)


def corps_creation(reglages: dict) -> dict:
    c = reglages["cles"]
    corps = {"name": c["nom"], "access_mode": c.get("mode") or "restricted"}
    if corps["access_mode"] == "restricted":
        corps["privileges"] = [{"resource": p["resource"], "action": p["action"]} for p in c.get("privileges") or []]
        if not corps["privileges"]:
            raise ValueError("cles.privileges est vide dans config.yaml : impossible en mode restricted")
    return corps


def plan_creation(a_creer: list[EtatCle], reglages: dict) -> str:
    corps = corps_creation(reglages)
    droits = ", ".join(f"{p['resource']} : {p['action']}" for p in corps.get("privileges", [])) or "accès complet"
    lignes = [[e.sous_compte.id, e.sous_compte.nom, variable_cle_sous_compte(e.sous_compte.id)] for e in a_creer]
    return (
        f"Création de {len(a_creer)} clé(s) API, une par sous-compte :\n"
        f"  appel   POST /corporate/subAccount/{{id}}/key (compte maître)\n"
        f"  nom     {corps['name']}\n"
        f"  accès   {corps['access_mode']} ({droits})\n"
        f"  rangée  dans .env, variable BREVO_CLE_SC_<id>, jamais affichée\n"
        f"  test    GET /contacts?limit=1 et GET /emailCampaigns?limit=1 avec la nouvelle clé\n\n"
        + tableau(["Id", "Sous-compte", "Variable .env"], lignes)
    )


@dataclass
class Creation:
    sous_compte: SousCompte
    creee: bool = False
    lecture_ok: bool = False
    message: str = ""


def tester_cle(cle: str, nom: str, fabrique_client=ClientBrevo) -> tuple[bool, str]:
    client = fabrique_client(cle, nom=nom)
    try:
        client.get("contacts", {"limit": 1})
        client.get("emailCampaigns", {"limit": 1, "status": "sent", "excludeHtmlContent": "true"})
        return True, "lecture des contacts et des campagnes OK"
    except ErreurBrevo as exc:
        return False, f"test de lecture refusé : {exc}"


def creer(maitre: ClientBrevo, a_creer: list[EtatCle], reglages: dict, *,
          fabrique_client=ClientBrevo) -> list[Creation]:
    """Crée les clés une à une ; s'arrête à la première dont le test de lecture échoue."""
    corps = corps_creation(reglages)
    resultats = []
    for e in a_creer:
        sc = e.sous_compte
        res = Creation(sc)
        resultats.append(res)
        try:
            reponse = maitre.creer_cle_sous_compte(sc.id, corps)
        except ErreurBrevo as exc:
            res.message = f"création refusée : {exc}"
            log.error("%s : %s", sc.nom, res.message)
            continue
        valeur = str(reponse.get("key") or "")
        if not valeur:
            res.message = "réponse de Brevo sans valeur de clé"
            log.error("%s : %s", sc.nom, res.message)
            continue
        ajouter_au_env(variable_cle_sous_compte(sc.id), valeur)
        res.creee = True
        res.lecture_ok, res.message = tester_cle(valeur, sc.nom, fabrique_client)
        log.info("%s : clé %s créée et rangée dans .env ; %s", sc.nom, masquer(valeur), res.message)
        del valeur, reponse
        if not res.lecture_ok:
            log.error("Arrêt : la clé créée ne permet pas de lire. Ajustez « cles » dans config.yaml "
                      "avant de continuer.")
            break
    return resultats
