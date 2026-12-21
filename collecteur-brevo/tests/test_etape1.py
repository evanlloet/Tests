"""Tests hors ligne de l'étape 1 : aucune requête ne sort, l'API est simulée."""
from __future__ import annotations

import json
import logging
from datetime import date

import duckdb
import pytest
import requests
from requests.structures import CaseInsensitiveDict

from collecteur import inventaire, journal
from collecteur.api import ClientBrevo, EcritureInterdite, ErreurBrevo, ReglageDebit
from collecteur.config import masquer

CLE = "xkeysib-" + "0123456789abcdef" * 4 + "-ABCDEFGHijklmnop"


class Reponse:
    def __init__(self, statut=200, corps=None, entetes=None):
        self.status_code = statut
        self._corps = corps
        self.headers = CaseInsensitiveDict(entetes or {})
        self.content = b"" if corps is None else json.dumps(corps).encode()
        self.text = self.content.decode()

    def json(self):
        return self._corps


class FausseSession:
    """Rejoue des réponses programmées et note chaque appel (sans l'en-tête de clé)."""

    def __init__(self, routeur):
        self.routeur, self.appels = routeur, []

    def request(self, methode, url, params=None, json=None, headers=None, timeout=None):
        assert headers["api-key"] == CLE
        self.appels.append((methode, url.split("/v3/")[1], dict(params or {})))
        return self.routeur(methode, url.split("/v3/")[1], params or {}, len(self.appels))


def client(routeur, **kw):
    pauses = []
    c = ClientBrevo(CLE, session=FausseSession(routeur), dormir=pauses.append,
                    reglage=ReglageDebit(intervalle_min=0), **kw)
    return c, pauses


def faux_compte_maitre(nb=71, groupes=("Groupe A", "Groupe B", "Groupe C", "Groupe D")):
    sous_comptes = [{
        "id": 1000 + i,
        "companyName": f"Hebdo {i:02d} ",
        "active": i != 5,
        "createdAt": 1_700_000_000_000 + i,
        "groups": [{"id": f"g{i % len(groupes)}", "name": groupes[i % len(groupes)]}],
        "champInconnu": "personne@exemple.fr",  # ne doit jamais être conservé
    } for i in range(nb)]

    def routeur(methode, chemin, params, _n):
        if chemin == "corporate/subAccount":
            o, l = params["offset"], params["limit"]
            return Reponse(corps={"count": nb, "subAccounts": sous_comptes[o:o + l]})
        if chemin == "corporate/groups":
            return Reponse(corps=[{"id": f"g{i}", "groupName": n} for i, n in enumerate(groupes)])
        return Reponse(404, {"code": "not_found", "message": chemin})

    return routeur


@pytest.fixture(autouse=True)
def data_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("COLLECTEUR_DATA", str(tmp_path / "data"))
    return tmp_path / "data"


def test_pagination_suit_le_total_annonce():
    c, _ = client(faux_compte_maitre())
    ids = [sc["id"] for sc in c.paginer("corporate/subAccount", "subAccounts", taille_page=20)]
    assert len(ids) == 71 == len(set(ids))
    assert [p["offset"] for _, _, p in c._session.appels] == [0, 20, 40, 60]


def test_reprise_apres_429_avec_retry_after():
    def routeur(m, chemin, p, n):
        return Reponse(429, {"code": "too_many_requests"}, {"Retry-After": "7"}) if n == 1 else Reponse(corps=[])

    c, pauses = client(routeur)
    assert c.get("corporate/groups") == []
    assert 7.0 in pauses and c.nb_appels == 2


def test_pause_quand_le_quota_annonce_est_epuise():
    def routeur(m, chemin, p, n):
        return Reponse(corps=[], entetes={"x-sib-ratelimit-remaining": "0", "x-sib-ratelimit-reset": "3"})

    c, pauses = client(routeur)
    c.get("corporate/groups")
    c.get("corporate/groups")
    assert pauses == [3.0]


def test_abandon_propre_apres_echecs_repetes():
    c, pauses = client(lambda *a: Reponse(503, {"message": "indisponible"}))
    c._reglage.essais_max = 3
    with pytest.raises(ErreurBrevo) as err:
        c.get("corporate/groups")
    assert err.value.statut == 503 and len(pauses) == 2


def test_erreur_reseau_reprise_puis_succes():
    def routeur(m, chemin, p, n):
        if n == 1:
            raise requests.ConnectionError("coupure")
        return Reponse(corps=[])

    c, pauses = client(routeur)
    assert c.get("corporate/groups") == [] and len(pauses) == 1


def test_lecture_seule_par_construction():
    c, _ = client(faux_compte_maitre())
    for methode in ("POST", "PUT", "DELETE", "PATCH"):
        with pytest.raises(EcritureInterdite):
            c._requete(methode, "corporate/subAccount/1/key", json={"name": "x"})
    assert c._session.appels == []


def test_la_cle_n_apparait_ni_dans_repr_ni_dans_les_erreurs():
    c, _ = client(lambda *a: Reponse(401, {"code": "unauthorized", "message": f"Key not found {CLE}"}))
    assert CLE not in repr(c)
    with pytest.raises(ErreurBrevo) as err:
        c.get("corporate/subAccount")
    assert CLE not in str(err.value) and masquer(CLE) in str(err.value)


def test_masquer():
    assert masquer(CLE) == "xkeysib-…mnop"
    assert masquer("court") == "…" and masquer("") == "(vide)"


def test_filtre_du_journal_masque_cles_et_emails(data_temporaire):
    log = journal.configurer()
    log.warning("échec pour jean.dupont@exemple.fr avec %s", CLE)
    contenu = "".join(f.read_text() for f in (data_temporaire / "journal").glob("*.log"))
    assert "jean.dupont" not in contenu and CLE not in contenu
    assert "[email masqué]" in contenu and masquer(CLE) in contenu
    for h in list(log.handlers):
        log.removeHandler(h)
        h.close()


def test_inventaire_complet(data_temporaire):
    c, _ = client(faux_compte_maitre())
    inv = inventaire.executer(c, aujourd_hui=date(2026, 12, 21))
    assert all(ok for ok, texte in inv.controles() if "inactif" not in texte)

    con = duckdb.connect(str(data_temporaire / "collecteur.duckdb"), read_only=True)
    assert con.execute("select count(*), count(distinct groupe_nom) from sous_comptes").fetchone() == (71, 4)
    assert con.execute("select nom, cree_le from sous_comptes where sous_compte_id = 1000").fetchone() == (
        "Hebdo 00", date(2023, 11, 14))
    assert con.execute("select sum(nb_sous_comptes), sum(nb_actifs) from groupes").fetchone() == (71, 70)
    colonnes = {r[0] for r in con.execute("describe sous_comptes").fetchall()}
    assert colonnes == set(inventaire.SCHEMA_SOUS_COMPTES)
    con.close()

    brut = (data_temporaire / "brut" / "inventaire" / "2026-12-21.json").read_text()
    assert "champInconnu" not in brut and "@" not in brut

    texte = inventaire.afficher(inv)
    assert "[OK] 71 sous-comptes" in texte and "[OK] 4 groupes" in texte
    assert "[!!] 1 sous-compte(s) inactif(s) : Hebdo 05" in texte


def test_inventaire_signale_les_ecarts():
    c, _ = client(faux_compte_maitre(nb=70, groupes=("A", "B", "C")))
    inv = inventaire.executer(c, aujourd_hui=date(2026, 12, 21))
    texte = inventaire.afficher(inv)
    assert "[!!] 70 sous-comptes (attendu : 71)" in texte
    assert "[!!] 3 groupes (attendu : 4)" in texte
