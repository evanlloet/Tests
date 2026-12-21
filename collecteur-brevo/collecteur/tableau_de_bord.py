"""Étape 6 : tableau de bord HTML statique, généré à partir de DuckDB.

Un seul fichier (data/tableau_de_bord.html), sans serveur ni ressource externe :
les chiffres agrégés y sont embarqués en JSON, les graphiques sont dessinés en SVG.
Aucune donnée de contact n'y figure, seulement des comptages et des taux par sous-compte.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import duckdb

from .alertes import LIBELLES
from .stockage import chemin
from .vues import SUIVIS, TAUX

GABARIT = Path(__file__).with_name("tableau_de_bord.html")

COURBES = (
    "nb_leads", "nb_abonnes", "nb_cesses", "envoyes_30j", "campagnes_30j", "pression_30j",
    "taux_ouverture_30j", "taux_clic_30j", "taux_desinscription_30j", "taux_hard_bounce_30j",
)


def _json(valeur):
    if isinstance(valeur, (date, datetime)):
        return valeur.isoformat()
    if isinstance(valeur, float) and valeur != valeur:  # NaN
        return None
    return valeur


def _lignes(con, sql: str, params: list | None = None) -> list[dict]:
    res = con.execute(sql, params or [])
    colonnes = [c[0] for c in res.description]
    return [{c: _json(v) for c, v in zip(colonnes, ligne)} for ligne in res.fetchall()]


def _table_existe(con, nom: str) -> bool:
    return bool(con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [nom]).fetchone()[0])


def donnees(con: duckdb.DuckDBPyConnection, reglages: dict, bandeau: str | None = None) -> dict:
    jour = con.execute("SELECT max(date_collecte) FROM indicateurs").fetchone()[0]
    releve = _lignes(con, "SELECT * FROM v_releves WHERE date_collecte = ?", [jour])[0]
    semaines = int(reglages["tableau_de_bord"]["semaines_historique"])
    depuis = jour.toordinal() - 7 * semaines

    alertes = []
    if _table_existe(con, "alertes"):
        alertes = _lignes(con, """SELECT sous_compte_id, nom, groupe_nom, type, valeur, seuil, message
                                  FROM alertes WHERE date_collecte = ? ORDER BY nom, type""", [jour])
        for a in alertes:
            a["libelle"] = LIBELLES.get(a["type"], a["type"])
    nb_alertes: dict[int, int] = {}
    for a in alertes:
        nb_alertes[a["sous_compte_id"]] = nb_alertes.get(a["sous_compte_id"], 0) + 1

    colonnes = ["sous_compte_id", "nom", "groupe_nom", "date_precedente", "base_ok", "envois_ok", "derniere_campagne",
                "nb_contacts", "nb_blacklistes", "nb_datefin_invalide", "campagnes_90j", "envoyes_7j", "envoyes_90j",
                "delivres_30j", "hard_bounces_30j", "desinscriptions_30j",
                *SUIVIS, *(f"evol_{m}" for m in SUIVIS), *(f"prec_{m}" for m in SUIVIS)]
    sous_comptes = _lignes(con, f"SELECT {', '.join(dict.fromkeys(colonnes))} FROM v_sous_comptes_semaine ORDER BY nom")
    for sc in sous_comptes:
        sc["nb_alertes"] = nb_alertes.get(sc["sous_compte_id"], 0)

    historique: dict[str, dict] = {}
    for ligne in _lignes(con, f"""SELECT sous_compte_id, date_collecte, {', '.join(COURBES)}
                                  FROM v_hist_sous_compte WHERE date_collecte >= ?
                                  ORDER BY sous_compte_id, date_collecte""", [date.fromordinal(depuis)]):
        h = historique.setdefault(str(ligne["sous_compte_id"]), {"dates": [], **{c: [] for c in COURBES}})
        h["dates"].append(ligne["date_collecte"])
        for c in COURBES:
            h[c].append(ligne[c])

    global_ = _lignes(con, "SELECT * FROM v_global_semaine")
    return {
        "date": _json(jour),
        "date_precedente": _json(releve["date_precedente"]),
        "bandeau": bandeau,
        "genere_le": datetime.now().strftime("%d/%m/%Y à %H:%M"),
        "seuils": reglages["alertes"],
        "global": global_[0] if global_ else {},
        "groupes": _lignes(con, "SELECT * FROM v_groupes_semaine ORDER BY groupe_nom"),
        "sous_comptes": sous_comptes,
        "alertes": alertes,
        "historique": historique,
        "taux": list(TAUX),
    }


def generer(con: duckdb.DuckDBPyConnection, reglages: dict, *, bandeau: str | None = None,
            sortie: Path | None = None) -> Path:
    contenu = json.dumps(donnees(con, reglages, bandeau), ensure_ascii=False, separators=(",", ":"))
    contenu = contenu.replace("</", "<\\/")  # le JSON ne peut pas fermer la balise <script>
    page = GABARIT.read_text(encoding="utf-8").replace("/*__DONNEES__*/{}", contenu)
    sortie = sortie or chemin("tableau_de_bord.html")
    tmp = sortie.with_name(sortie.name + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    tmp.replace(sortie)
    return sortie
