"""Client HTTP de l'API Brevo v3, en lecture seule par construction.

- Seules les requêtes GET passent ; toute autre méthode exige
  `ecriture_autorisee=True`, réservé à la création des clés (étape 2), après accord.
- Débit : intervalle minimal entre deux appels, attente quand le quota annoncé
  par les en-têtes est épuisé, reprise après 429 / 5xx / coupure réseau.
- La clé n'apparaît dans aucun message : seule sa forme masquée est affichée.
"""
from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterator

import requests

from .config import BREVO_API, masquer
from .journal import nettoyer

log = logging.getLogger("collecteur.api")

# Noms d'en-têtes de quota rencontrés selon les versions de l'API.
ENTETES_RESTANT = ("x-sib-ratelimit-remaining", "x-ratelimit-remaining", "ratelimit-remaining")
ENTETES_REMISE = ("x-sib-ratelimit-reset", "x-ratelimit-reset", "ratelimit-reset")


class ErreurBrevo(RuntimeError):
    def __init__(self, statut: int | None, message: str, chemin: str):
        self.statut, self.chemin = statut, chemin
        prefixe = f"HTTP {statut}" if statut else "échec"
        super().__init__(f"{prefixe} sur {chemin} : {message}")


class EcritureInterdite(RuntimeError):
    """Une écriture a été tentée sans autorisation explicite."""


@dataclass
class ReglageDebit:
    intervalle_min: float = 0.25  # au plus 4 requêtes par seconde et par client
    essais_max: int = 6
    attente_max: float = 120.0
    delai_reseau: float = 30.0


class ClientBrevo:
    def __init__(
        self,
        cle: str,
        *,
        nom: str = "maître",
        session: Any = None,
        reglage: ReglageDebit | None = None,
        dormir: Callable[[float], None] = time.sleep,
        horloge: Callable[[], float] = time.monotonic,
    ):
        if not cle:
            raise ValueError("clé API vide")
        self.nom = nom
        self._cle = cle
        self._session = session or requests.Session()
        self._reglage = reglage or ReglageDebit()
        self._dormir = dormir
        self._horloge = horloge
        self._dernier_appel = float("-inf")
        self._pause_quota = 0.0
        self.nb_appels = 0

    def __repr__(self) -> str:
        return f"ClientBrevo({self.nom}, clé {masquer(self._cle)})"

    # -- lecture ----------------------------------------------------------
    def get(self, chemin: str, params: dict | None = None) -> Any:
        return self._requete("GET", chemin, params=params)

    def paginer(
        self,
        chemin: str,
        cle_liste: str,
        *,
        taille_page: int = 20,
        params: dict | None = None,
        meta: dict | None = None,
    ) -> Iterator[dict]:
        """Parcourt une liste paginée par offset/limit jusqu'au total annoncé.

        Si `meta` est fourni, on y range le total annoncé par l'API (`count`) et le nombre de pages.
        """
        offset = 0
        while True:
            page = self.get(chemin, {**(params or {}), "offset": offset, "limit": taille_page}) or {}
            elements = page.get(cle_liste) or []
            total = page.get("count")
            if meta is not None:
                meta.setdefault("count", total)
                meta["pages"] = meta.get("pages", 0) + 1
            yield from elements
            if not elements:
                return
            offset += len(elements)
            if isinstance(total, int):
                if offset >= total:
                    return
            elif len(elements) < taille_page:
                return

    # -- seule écriture permise ------------------------------------------------
    def creer_cle_sous_compte(self, sous_compte_id: int, corps: dict) -> dict:
        """POST /corporate/subAccount/{id}/key : crée une clé API sur un sous-compte.

        Unique écriture de l'outil, appelée seulement par `cles.creer` après accord explicite.
        Pas de nouvel essai automatique hors 429, pour ne jamais créer deux clés.
        """
        return self._requete(
            "POST", f"corporate/subAccount/{int(sous_compte_id)}/key", json=corps, ecriture_autorisee=True
        ) or {}

    # -- cœur ---------------------------------------------------------------
    def _requete(
        self,
        methode: str,
        chemin: str,
        *,
        params: dict | None = None,
        json: Any = None,
        ecriture_autorisee: bool = False,
    ) -> Any:
        if methode != "GET" and not ecriture_autorisee:
            raise EcritureInterdite(f"{methode} {chemin} refusé : l'outil est en lecture seule.")
        url = f"{BREVO_API}/{chemin.lstrip('/')}"
        r = self._reglage
        for essai in range(1, r.essais_max + 1):
            self._attendre_tour()
            try:
                rep = self._session.request(
                    methode, url, params=params, json=json,
                    headers={"api-key": self._cle, "accept": "application/json"},
                    timeout=r.delai_reseau,
                )
            except requests.RequestException as exc:
                if methode != "GET" or essai == r.essais_max:
                    raise ErreurBrevo(None, f"erreur réseau ({type(exc).__name__})", chemin) from None
                attente = self._attente_progressive(essai)
                log.warning("%s %s : erreur réseau, essai %d/%d dans %.0f s",
                            self.nom, chemin, essai, r.essais_max, attente)
                self._dormir(attente)
                continue
            finally:
                self.nb_appels += 1
                self._dernier_appel = self._horloge()

            self._lire_quota(rep)
            reprendre = rep.status_code == 429 or (rep.status_code >= 500 and methode == "GET")
            if reprendre and essai < r.essais_max:
                attente = self._attente_apres_refus(rep, essai)
                log.warning("%s %s : HTTP %d, essai %d/%d dans %.0f s",
                            self.nom, chemin, rep.status_code, essai, r.essais_max, attente)
                self._dormir(attente)
                continue
            if rep.status_code >= 400:
                raise ErreurBrevo(rep.status_code, _message_erreur(rep), chemin)
            if rep.status_code == 204 or not rep.content:
                return None
            return rep.json()
        raise ErreurBrevo(None, f"abandon après {r.essais_max} essais", chemin)  # pragma: no cover

    # -- débit --------------------------------------------------------------
    def _attendre_tour(self) -> None:
        attente = max(self._reglage.intervalle_min - (self._horloge() - self._dernier_appel), 0.0)
        attente = max(attente, self._pause_quota)
        self._pause_quota = 0.0
        if attente > 0:
            self._dormir(attente)

    def _lire_quota(self, rep: Any) -> None:
        """Si l'API annonce un quota épuisé, attendre sa remise à zéro avant l'appel suivant."""
        restant = _entier(_premier(rep.headers, ENTETES_RESTANT))
        if restant is not None and restant <= 0:
            remise = _secondes_avant(_premier(rep.headers, ENTETES_REMISE))
            self._pause_quota = min(remise if remise is not None else 5.0, self._reglage.attente_max)
            log.info("%s : quota épuisé, pause de %.0f s", self.nom, self._pause_quota)

    def _attente_apres_refus(self, rep: Any, essai: int) -> float:
        for valeur in (rep.headers.get("retry-after"), _premier(rep.headers, ENTETES_REMISE)):
            secondes = _secondes_avant(valeur)
            if secondes is not None:
                return min(max(secondes, 1.0), self._reglage.attente_max)
        return self._attente_progressive(essai)

    def _attente_progressive(self, essai: int) -> float:
        return min(2.0 ** essai + random.uniform(0, 1), self._reglage.attente_max)


def _premier(entetes: Any, noms: tuple[str, ...]) -> str | None:
    for nom in noms:
        valeur = entetes.get(nom)
        if valeur not in (None, ""):
            return valeur
    return None


def _entier(valeur: str | None) -> int | None:
    try:
        return int(float(valeur)) if valeur is not None else None
    except ValueError:
        return None


def _secondes_avant(valeur: str | None) -> float | None:
    """Une durée en secondes, ou un horodatage Unix (secondes ou millisecondes)."""
    if valeur is None:
        return None
    try:
        nombre = float(valeur)
    except ValueError:
        return None
    if nombre > 1e11:  # horodatage en millisecondes
        nombre = nombre / 1000 - time.time()
    elif nombre > 1e9:  # horodatage en secondes
        nombre -= time.time()
    return max(nombre, 0.0)


def _message_erreur(rep: Any) -> str:
    try:
        corps = rep.json()
        texte = " ".join(str(corps.get(k, "")) for k in ("code", "message")).strip() or str(corps)
    except Exception:
        texte = (rep.text or "").strip()
    return nettoyer(texte[:300]) or "(pas de détail)"
