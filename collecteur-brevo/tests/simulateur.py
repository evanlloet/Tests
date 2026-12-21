"""Faux Brevo pour les tests : répond aux endpoints utilisés par l'outil, avec des données fictives.

Rien ici n'appelle Brevo. Les « contacts » sont générés à la volée, page par page, avec des
adresses en @exemple.invalid : les tests vérifient qu'aucune n'atterrit sur disque.

Scénarios intégrés (pour déclencher les alertes) :
  sous-compte n°3   leads en baisse d'environ 5 % par semaine
  sous-compte n°7   plus aucune campagne depuis 6 semaines
  sous-compte n°11  hard bounce autour de 3 %
  sous-compte n°15  pic de désinscriptions la dernière semaine
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from requests.structures import CaseInsensitiveDict

CLE_MAITRE = "xkeysib-" + "a1" * 32 + "-MAITREsimule0001"


def cle_sc(sc_id: int) -> str:
    return "xkeysib-" + hashlib.sha256(f"sc{sc_id}".encode()).hexdigest() + f"-SC{sc_id:010d}"


class Reponse:
    def __init__(self, statut=200, corps=None, entetes=None):
        self.status_code = statut
        self._corps = corps
        self.headers = CaseInsensitiveDict(entetes or {})
        self.content = b"" if corps is None else json.dumps(corps).encode()
        self.text = self.content.decode()

    def json(self):
        return self._corps


def _alea(*graine) -> random.Random:
    return random.Random(hashlib.md5(repr(graine).encode()).hexdigest())


class FauxBrevo:
    def __init__(self, nb=71, groupes=("Groupe A", "Groupe B", "Groupe C", "Groupe D"),
                 contacts=(300, 1500), semaine_0=date(2026, 10, 26)):
        self.groupes = [(f"grp{i}", n) for i, n in enumerate(groupes)]
        self.sous_comptes = []
        for i in range(nb):
            r = _alea("sc", i)
            gid, gnom = self.groupes[i % len(self.groupes)]
            self.sous_comptes.append({
                "id": 5000 + i, "rang": i, "nom": f"Hebdo simulé {i + 1:02d}", "groupe": (gid, gnom),
                "actif": i != nb - 1 or nb < 10,  # le dernier est inactif (au-delà de 10 sous-comptes)
                "taille": r.randint(*contacts),
            })
        self.par_id = {s["id"]: s for s in self.sous_comptes}
        self.cles = {cle_sc(s["id"]): s["id"] for s in self.sous_comptes}
        self.cles_brevo: dict[int, list[dict]] = {}
        self.pannes: dict[int, int] = {}       # sous-compte → statut HTTP renvoyé sur /contacts
        self.trop_vite: set[int] = set()       # sous-comptes qui répondent 429 au premier appel /contacts
        self.semaine_0 = semaine_0
        self.aujourd_hui = semaine_0
        self.appels: list[tuple[str, str]] = []
        self.creations: list[dict] = []

    # -- horloge simulée --------------------------------------------------------------
    @property
    def semaine(self) -> int:
        return max(0, (self.aujourd_hui - self.semaine_0).days // 7)

    def maintenant(self) -> datetime:
        return datetime.combine(self.aujourd_hui, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=7)

    # -- transport ----------------------------------------------------------------------
    def session(self):
        faux = self

        class Session:
            def request(self, methode, url, params=None, json=None, headers=None, timeout=None):
                return faux.repondre(methode, urlsplit(url).path.split("/v3/", 1)[1], params or {}, json,
                                     (headers or {}).get("api-key"))
        return Session()

    def repondre(self, methode, chemin, params, corps, cle):
        self.appels.append((methode, chemin))
        if cle == CLE_MAITRE:
            return self._maitre(methode, chemin, params, corps)
        sc_id = self.cles.get(cle)
        if sc_id is None:
            return Reponse(401, {"code": "unauthorized", "message": "Key not found"})
        if chemin == "contacts":
            if sc_id in self.trop_vite:
                self.trop_vite.discard(sc_id)
                return Reponse(429, {"code": "too_many_requests", "message": "Too many requests"}, {"Retry-After": "2"})
            if sc_id in self.pannes:
                return Reponse(self.pannes[sc_id], {"code": "erreur", "message": "panne simulée"})
            return self._contacts(sc_id, params)
        if chemin == "emailCampaigns":
            return self._campagnes(sc_id, params)
        return Reponse(404, {"code": "not_found", "message": chemin})

    # -- compte maître --------------------------------------------------------------------
    def _maitre(self, methode, chemin, params, corps):
        if methode == "GET" and chemin == "corporate/subAccount":
            o, l = int(params["offset"]), int(params["limit"])
            page = [{"id": s["id"], "companyName": s["nom"], "active": s["actif"], "createdAt": 1_600_000_000_000,
                     "groups": [{"id": s["groupe"][0], "name": s["groupe"][1]}]} for s in self.sous_comptes[o:o + l]]
            return Reponse(corps={"count": len(self.sous_comptes), "subAccounts": page})
        if methode == "GET" and chemin == "corporate/groups":
            return Reponse(corps=[{"id": g, "groupName": n} for g, n in self.groupes])
        m = re.fullmatch(r"corporate/subAccount/(\d+)/key", chemin)
        if m and int(m.group(1)) in self.par_id:
            sc_id = int(m.group(1))
            if methode == "GET":
                cles = self.cles_brevo.get(sc_id, [])
                return Reponse(corps={"keys": cles, "count": len(cles)})
            if methode == "POST":
                valeur = "xkeysib-" + hashlib.sha256(f"nouvelle{sc_id}".encode()).hexdigest() + "-NOUV" + str(sc_id)
                self.cles[valeur] = sc_id
                fiche = {"name": corps["name"], "key": "…" + valeur[-6:], "identifier": valeur[-6:],
                         "status": "active", "email": "proprietaire@exemple.invalid",
                         "access_mode": corps.get("access_mode"), "privileges": corps.get("privileges")}
                self.cles_brevo.setdefault(sc_id, []).append(fiche)
                self.creations.append({"sous_compte": sc_id, **corps})
                return Reponse(201, {**fiche, "key": valeur})
        return Reponse(404, {"code": "not_found", "message": chemin})

    # -- contacts -----------------------------------------------------------------------------
    def _taille(self, s) -> int:
        return int(s["taille"] * (1 + 0.01 * self.semaine))

    def _contact(self, s, i: int) -> dict:
        r = _alea(s["id"], i)
        part_leads = 0.5 - (0.05 * self.semaine if s["rang"] == 3 else 0)
        tirage = r.random()
        attributs: dict = {}
        if tirage < part_leads:
            src = r.random()
            if src < 0.4:
                attributs["CODEJEU"] = "OP - Mediego newsletter"
            elif src < 0.6:
                attributs["CODEJEU"] = f"Achats-acte-S{r.randint(30, 50)}-2026"
            elif src < 0.85:
                attributs["CODEJEU"] = r.choice(["Jeu Noël 2025", "Partenariat cinéma", "Borne RVP Lisieux"])
        elif tirage < part_leads + 0.3:
            attributs["DATEFIN"] = (self.aujourd_hui + timedelta(days=r.randint(0, 400))).isoformat()
        else:
            attributs["DATEFIN"] = (self.aujourd_hui - timedelta(days=r.randint(1, 900))).isoformat()
        attributs["PRENOM"] = "Prénom fictif"
        return {"email": f"contact{i}.{s['id']}@exemple.invalid", "id": s["id"] * 100_000 + i,
                "emailBlacklisted": i % 37 == 0, "attributes": attributs}

    def _contacts(self, sc_id: int, params: dict):
        s = self.par_id[sc_id]
        total = self._taille(s)
        o, l = int(params.get("offset", 0)), min(int(params.get("limit", 50)), 1000)
        return Reponse(corps={"count": total, "contacts": [self._contact(s, i) for i in range(o, min(o + l, total))]})

    # -- campagnes ----------------------------------------------------------------------------
    def _toutes_campagnes(self, s) -> list[dict]:
        campagnes = []
        maintenant = self.maintenant()
        for jour in range(1, 120):
            envoi = maintenant - timedelta(days=jour, hours=3)
            if envoi.weekday() not in (1, 4):  # mardi et vendredi
                continue
            if s["rang"] == 7 and jour < 42:  # plus rien depuis 6 semaines
                continue
            r = _alea(s["id"], envoi.date())
            envoyes = int(self._taille(s) * r.uniform(0.45, 0.6))
            hb = 0.03 if s["rang"] == 11 else r.uniform(0.001, 0.006)
            desinscr = r.uniform(0.003, 0.006)
            if s["rang"] == 15 and self.semaine >= 5 and jour <= 7:
                desinscr *= 10
            delivres = int(envoyes * (1 - hb - 0.01))
            campagnes.append({
                "id": len(campagnes) + 1, "name": f"Campagne {envoi:%d/%m}", "type": "classic", "status": "sent",
                "sentDate": envoi.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "statistics": {"globalStats": {
                    "sent": envoyes, "delivered": delivres, "hardBounces": int(envoyes * hb),
                    "softBounces": int(envoyes * 0.01), "uniqueViews": int(delivres * r.uniform(0.25, 0.45)),
                    "appleMppOpens": int(delivres * 0.1), "uniqueClicks": int(delivres * r.uniform(0.02, 0.06)),
                    "unsubscriptions": round(delivres * desinscr), "complaints": int(delivres * 0.0002)}},
            })
        return campagnes

    def _campagnes(self, sc_id: int, params: dict):
        s = self.par_id[sc_id]
        lire = lambda v, defaut: datetime.fromisoformat(v.replace("Z", "+00:00")) if v else defaut  # noqa: E731
        debut = lire(params.get("startDate"), datetime.min.replace(tzinfo=timezone.utc))
        fin = lire(params.get("endDate"), self.maintenant())
        if fin > self.maintenant() + timedelta(seconds=1):
            return Reponse(400, {"code": "invalid_parameter", "message": "endDate must not be in the future"})
        liste = [c for c in self._toutes_campagnes(s)
                 if debut <= datetime.fromisoformat(c["sentDate"].replace("Z", "+00:00")) <= fin]
        o, l = int(params.get("offset", 0)), int(params.get("limit", 50))
        return Reponse(corps={"count": len(liste), "campaigns": liste[o:o + l]})
