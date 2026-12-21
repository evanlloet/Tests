"""Tests hors ligne des étapes 2 à 7, sur le faux Brevo de simulateur.py."""
from __future__ import annotations

import json
import logging
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from simulateur import CLE_MAITRE, FauxBrevo, cle_sc  # noqa: E402

from collecteur import cles, collecte, inventaire, routine  # noqa: E402
from collecteur.api import ClientBrevo  # noqa: E402
from collecteur.config import charger_reglages  # noqa: E402
from collecteur.segments import source_codejeu, statut_datefin  # noqa: E402

LUNDI = date(2026, 10, 26)


@pytest.fixture(autouse=True)
def environnement(tmp_path, monkeypatch):
    monkeypatch.setenv("COLLECTEUR_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("COLLECTEUR_ENV", str(tmp_path / ".env"))
    monkeypatch.setenv("BREVO_CLE_MAITRE", CLE_MAITRE)
    for h in list(logging.getLogger("collecteur").handlers):
        logging.getLogger("collecteur").removeHandler(h)
    return tmp_path


def brancher(faux: FauxBrevo, monkeypatch, *, avec_cles=True):
    if avec_cles:
        for s in faux.sous_comptes:
            monkeypatch.setenv(f"BREVO_CLE_SC_{s['id']}", cle_sc(s["id"]))
    return lambda cle, **kw: ClientBrevo(cle, session=faux.session(), dormir=lambda s: None, **kw)


def lancer(faux, fabrique, jour, **kw):
    faux.aujourd_hui = jour
    return routine.executer(fabrique_client=fabrique, aujourd_hui=jour, maintenant=faux.maintenant(), **kw)


def lignes(sql, params=None):
    con = duckdb.connect(str(Path(__import__("os").environ["COLLECTEUR_DATA"]) / "collecteur.duckdb"), read_only=True)
    try:
        res = con.execute(sql, params or [])
        cols = [c[0] for c in res.description]
        return [dict(zip(cols, l)) for l in res.fetchall()]
    finally:
        con.close()


def contenu_disque(dossier: Path) -> bytes:
    return b"".join(f.read_bytes() for f in dossier.rglob("*") if f.is_file())


# -- règles métier ------------------------------------------------------------------------
def test_statut_datefin_aux_bornes():
    jour = date(2026, 12, 21)
    assert statut_datefin(None, jour) == statut_datefin("", jour) == statut_datefin("  ", jour) == "lead"
    assert statut_datefin("2026-12-21", jour) == "abonne"          # aujourd'hui : postérieure à hier
    assert statut_datefin("2026-12-20", jour) == "cesse"           # hier : antérieure à aujourd'hui
    assert statut_datefin("21/12/2027", jour) == "abonne"
    assert statut_datefin("2026-12-20T23:00:00+01:00", jour) == "cesse"
    assert statut_datefin("bientôt", jour) == "datefin_invalide"


def test_source_codejeu():
    assert source_codejeu("OP - Mediego") == source_codejeu("op-mediego été") == "newsletter"
    assert source_codejeu("Achats-acte-S37-2026") == source_codejeu("ACHATS-ACTE-S01-2027") == "achat_acte"
    assert source_codejeu("Jeu Noël 2025") == source_codejeu("Borne RVP") == "jeu_partenariat_rvp"
    assert source_codejeu(None) == source_codejeu("") == "origine_inconnue"


# -- étape 3 ------------------------------------------------------------------------------
def test_base_compte_comme_le_simulateur(monkeypatch):
    faux = FauxBrevo(nb=3, contacts=(1800, 2200))
    fabrique = brancher(faux, monkeypatch)
    s = faux.sous_comptes[0]
    attendu = {"lead": 0, "abonne": 0, "cesse": 0}
    sources = {"newsletter": 0, "achat_acte": 0, "jeu_partenariat_rvp": 0, "origine_inconnue": 0}
    for i in range(faux._taille(s)):
        a = faux._contact(s, i)["attributes"]
        st = statut_datefin(a.get("DATEFIN"), faux.aujourd_hui)
        attendu[st] += 1
        if st == "lead":
            sources[source_codejeu(a.get("CODEJEU"))] += 1
    client = fabrique(cle_sc(s["id"]), nom=s["nom"])
    base = collecte.mesurer_base(client, faux.aujourd_hui, charger_reglages())
    assert (base["nb_leads"], base["nb_abonnes"], base["nb_cesses"]) == (attendu["lead"], attendu["abonne"], attendu["cesse"])
    assert {k: base[f"leads_{k}"] for k in sources} == sources
    assert base["nb_contacts"] == base["nb_contacts_annonce"] == faux._taille(s)
    assert client.nb_appels == -(-faux._taille(s) // 1000)  # pages de 1 000, sans page vide en trop


def test_envois_par_fenetre(monkeypatch):
    faux = FauxBrevo(nb=1)
    fabrique = brancher(faux, monkeypatch)
    s = faux.sous_comptes[0]
    env = collecte.mesurer_envois(fabrique(cle_sc(s["id"]), nom="x"), faux.maintenant())
    camp = faux._toutes_campagnes(s)
    for j in (7, 30, 90):
        dans = [c for c in camp if collecte._horodatage(c["sentDate"]) >= faux.maintenant() - timedelta(days=j)]
        assert env[f"campagnes_{j}j"] == len(dans)
        assert env[f"envoyes_{j}j"] == sum(c["statistics"]["globalStats"]["sent"] for c in dans)
    dans30 = [c for c in camp if collecte._horodatage(c["sentDate"]) >= faux.maintenant() - timedelta(days=30)]
    assert env["hard_bounces_30j"] == sum(c["statistics"]["globalStats"]["hardBounces"] for c in dans30)


# -- étapes 3 à 7 de bout en bout -------------------------------------------------------------
def test_routine_complete_isole_les_echecs_et_ne_garde_aucune_donnee_personnelle(monkeypatch, environnement, capsys):
    faux = FauxBrevo(nb=12)
    fabrique = brancher(faux, monkeypatch)
    panne = faux.sous_comptes[2]["id"]
    faux.pannes[panne] = 500
    faux.trop_vite.add(faux.sous_comptes[4]["id"])
    monkeypatch.delenv(f"BREVO_CLE_SC_{faux.sous_comptes[5]['id']}")

    code = lancer(faux, fabrique, LUNDI)
    sortie = capsys.readouterr().out
    assert code == 2
    # 12 sous-comptes dont 1 inactif ; la panne de la base n'empêche pas de lire les envois
    assert "Sous-comptes traités : 10 / 11 (1 inactif(s) ignoré(s))" in sortie
    assert "partiels : 1 · en échec : 0 · sans clé : 1" in sortie
    assert f"--sous-comptes {panne}" in sortie

    ind = lignes("SELECT * FROM indicateurs ORDER BY sous_compte_id")
    assert len(ind) == 10
    ligne_panne = next(l for l in ind if l["sous_compte_id"] == panne)
    assert ligne_panne["base_ok"] is False and ligne_panne["envois_ok"] is True and ligne_panne["nb_leads"] is None
    echecs = lignes("SELECT etape, statut_http FROM echecs ORDER BY etape")
    assert [(e["etape"], e["statut_http"]) for e in echecs] == [("base", 500), ("cle", None)]

    data = environnement / "data"
    for fichier in ("tableau_de_bord.html", "vues/v_global_semaine.parquet", "propre/sous_comptes.parquet"):
        assert (data / fichier).exists()
    disque = contenu_disque(data)
    assert b"exemple.invalid" not in disque and b"contact1." not in disque and b"Pr\xc3\xa9nom fictif" not in disque
    for cle in [CLE_MAITRE, *map(cle_sc, faux.par_id)]:
        assert cle.encode() not in disque and cle not in sortie


def test_historique_evolutions_et_alertes_sur_plusieurs_semaines(monkeypatch, capsys):
    faux = FauxBrevo(nb=17)  # le 17e est inactif ; le 16e porte le scénario « désinscriptions »
    fabrique = brancher(faux, monkeypatch)
    for semaine in range(6):
        lancer(faux, fabrique, LUNDI + timedelta(weeks=semaine))
    capsys.readouterr()

    assert len(lignes("SELECT DISTINCT date_collecte FROM indicateurs")) == 6
    g = lignes("SELECT * FROM v_global_semaine")[0]
    prec = lignes("SELECT sum(nb_leads) AS l FROM indicateurs WHERE date_collecte = ?", [g["date_precedente"]])[0]
    assert g["date_precedente"] == LUNDI + timedelta(weeks=4)
    assert g["prec_nb_leads"] == prec["l"] and g["evol_nb_leads"] == g["nb_leads"] - prec["l"]

    grp = lignes("SELECT * FROM v_groupes_semaine WHERE groupe_nom = 'Groupe A'")[0]
    brut = lignes("""SELECT sum(ouvertures_uniques_30j) AS o, sum(delivres_30j) AS d FROM indicateurs
                     WHERE date_collecte = ? AND groupe_nom = 'Groupe A'""", [g["date_collecte"]])[0]
    assert grp["taux_ouverture_30j"] == pytest.approx(brut["o"] / brut["d"])

    alertes = {(a["nom"], a["type"]) for a in lignes("SELECT nom, type FROM alertes WHERE date_collecte = ?",
                                                     [g["date_collecte"]])}
    assert ("Hebdo simulé 04", "baisse_leads") in alertes
    assert ("Hebdo simulé 08", "aucun_envoi") in alertes
    assert ("Hebdo simulé 12", "hard_bounce") in alertes
    assert ("Hebdo simulé 16", "desinscriptions") in alertes
    assert not any(t == "pression" for _, t in alertes)  # seuil non défini
    autres = {n for n, _ in alertes} - {"Hebdo simulé 04", "Hebdo simulé 08", "Hebdo simulé 12", "Hebdo simulé 16"}
    assert not autres, f"alertes inattendues : {autres}"


def test_relance_partielle_le_meme_jour(monkeypatch, capsys):
    faux = FauxBrevo(nb=6)
    fabrique = brancher(faux, monkeypatch)
    panne = faux.sous_comptes[1]["id"]
    faux.pannes[panne] = 503
    assert lancer(faux, fabrique, LUNDI) == 2
    del faux.pannes[panne]
    assert lancer(faux, fabrique, LUNDI, ids={panne}) == 0
    capsys.readouterr()
    ind = lignes("SELECT sous_compte_id, base_ok FROM indicateurs")
    assert len(ind) == 6 and all(l["base_ok"] for l in ind)
    assert lignes("SELECT count(*) AS n FROM echecs")[0]["n"] == 0


def test_seuil_de_pression_configurable(monkeypatch, tmp_path, capsys):
    (tmp_path / "config.yaml").write_text("alertes:\n  pression_max_30j: 0.5\n", encoding="utf-8")
    monkeypatch.setenv("COLLECTEUR_CONFIG", str(tmp_path / "config.yaml"))
    faux = FauxBrevo(nb=4)
    lancer(faux, brancher(faux, monkeypatch), LUNDI)
    capsys.readouterr()
    assert lignes("SELECT count(*) AS n FROM alertes WHERE type = 'pression'")[0]["n"] > 0


def test_plan_sans_collecte(monkeypatch, capsys):
    faux = FauxBrevo(nb=5)
    assert lancer(faux, brancher(faux, monkeypatch), LUNDI, plan_seul=True) == 0
    sortie = capsys.readouterr().out
    assert "Plan de collecte : 5 sous-comptes, 0 sans clé" in sortie
    assert all(chemin != "emailCampaigns" for _, chemin in faux.appels)
    assert sum(chemin == "contacts" for _, chemin in faux.appels) == 5


# -- étape 6 ------------------------------------------------------------------------------
def test_tableau_de_bord_embarque_des_donnees_sures(monkeypatch, environnement, capsys):
    faux = FauxBrevo(nb=5)
    faux.sous_comptes[0]["nom"] = "Hebdo </script><b>piège</b>"
    lancer(faux, brancher(faux, monkeypatch), LUNDI)
    capsys.readouterr()
    page = (environnement / "data" / "tableau_de_bord.html").read_text(encoding="utf-8")
    assert page.count("</script>") == 2  # le JSON n'a pas fermé sa balise
    brut = re.search(r'<script id="donnees" type="application/json">(.*?)</script>', page, re.S).group(1)
    donnees = json.loads(brut)
    assert len(donnees["sous_comptes"]) == 5 and donnees["date"] == LUNDI.isoformat()
    assert "Hebdo </script><b>piège</b>" in {s["nom"] for s in donnees["sous_comptes"]}
    assert "innerHTML" not in page


# -- étape 2 ------------------------------------------------------------------------------
def test_verification_des_cles(monkeypatch, capsys):
    faux = FauxBrevo(nb=3)
    fabrique = brancher(faux, monkeypatch, avec_cles=False)
    a, b, c = faux.sous_comptes
    faux.cles_brevo[a["id"]] = [{"name": "collecteur-stats", "status": "active", "email": "proprio@exemple.invalid"}]
    faux.cles_brevo[b["id"]] = [{"name": "collecteur-stats", "status": "active", "email": "proprio@exemple.invalid"}]
    monkeypatch.setenv(f"BREVO_CLE_SC_{a['id']}", cle_sc(a["id"]))
    maitre = fabrique(CLE_MAITRE, nom="maître")
    inv = inventaire.executer(maitre)
    etats = {e.sous_compte.id: e.etat for e in cles.verifier(maitre, inv.sous_comptes, "collecteur-stats")}
    assert etats == {a["id"]: cles.PRETE, b["id"]: cles.A_RECUPERER, c["id"]: cles.A_CREER}
    texte = cles.afficher_etats(cles.verifier(maitre, inv.sous_comptes, "collecteur-stats"), "collecteur-stats")
    assert "exemple.invalid" not in texte and "à récupérer" in texte


def test_creation_pilote_range_la_cle_dans_env_sans_l_afficher(monkeypatch, environnement, capsys, caplog):
    faux = FauxBrevo(nb=3)
    fabrique = brancher(faux, monkeypatch, avec_cles=False)
    maitre = fabrique(CLE_MAITRE, nom="maître")
    inv = inventaire.executer(maitre)
    reglages = charger_reglages()
    a_creer = [e for e in cles.verifier(maitre, inv.sous_comptes, "collecteur-stats") if e.etat == cles.A_CREER][:1]
    with caplog.at_level(logging.INFO, logger="collecteur"):
        resultats = cles.creer(maitre, a_creer, reglages, fabrique_client=fabrique)
    assert [r.lecture_ok for r in resultats] == [True]
    assert faux.creations == [{"sous_compte": a_creer[0].sous_compte.id, "name": "collecteur-stats",
                               "access_mode": "restricted", "privileges": reglages["cles"]["privileges"]}]
    env = (environnement / ".env").read_text()
    valeur = next(k for k, sc in faux.cles.items() if sc == a_creer[0].sous_compte.id and "NOUV" in k)
    assert f"BREVO_CLE_SC_{a_creer[0].sous_compte.id}={valeur}" in env
    assert (environnement / ".env").stat().st_mode & 0o077 == 0
    assert valeur not in caplog.text and valeur not in capsys.readouterr().out
    assert valeur not in contenu_disque(environnement / "data").decode("utf-8", "ignore")


def test_lecture_seule_hors_creation_de_cle(monkeypatch, capsys):
    faux = FauxBrevo(nb=4)
    fabrique = brancher(faux, monkeypatch)
    for semaine in range(2):
        lancer(faux, fabrique, LUNDI + timedelta(weeks=semaine))
    capsys.readouterr()
    assert {m for m, _ in faux.appels} == {"GET"}


def test_creation_refusee_sans_terminal(monkeypatch, capsys):
    from collecteur.__main__ import main
    faux = FauxBrevo(nb=2)
    fabrique = brancher(faux, monkeypatch, avec_cles=False)
    monkeypatch.setattr("collecteur.__main__.ClientBrevo", fabrique)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    assert main(["cles", "--creer", "--pilote"]) == 1
    assert faux.creations == [] and all(m == "GET" for m, _ in faux.appels)
