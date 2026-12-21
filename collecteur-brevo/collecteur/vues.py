"""Étape 4 : vues d'agrégat (global, par groupe Brevo, par sous-compte) et évolution sur une semaine.

Vues SQL créées dans data/collecteur.duckdb :
  v_releves               une ligne par date de collecte, avec le relevé de la semaine
                          précédente (au moins 4 jours avant) et celui d'il y a 4 semaines (21 à 35 jours)
  v_hist_sous_compte      tous les relevés, un par sous-compte et par date, taux calculés
  v_hist_groupe           idem, cumulé par groupe Brevo
  v_hist_global           idem, cumulé sur tous les sous-comptes
  v_sous_comptes_semaine  dernier relevé par sous-compte + valeurs de la semaine précédente
  v_groupes_semaine       (colonnes prec_* et evol_* = différence avec la semaine précédente)
  v_global_semaine

Les taux d'un groupe sont recalculés à partir des comptages cumulés (et non en faisant
la moyenne des taux des sous-comptes). La pression ne retient que les sous-comptes
dont la base et les envois ont tous deux été lus.
"""
from __future__ import annotations

import duckdb

from .collecte import MESURES_BASE, MESURES_ENVOIS
from .stockage import _litteral, chemin

# nom du taux → (numérateur, dénominateur, besoin des deux blocs)
TAUX = {
    "pression_7j": ("envoyes_7j", "nb_contacts", True),
    "pression_30j": ("envoyes_30j", "nb_contacts", True),
    "pression_90j": ("envoyes_90j", "nb_contacts", True),
    "taux_ouverture_30j": ("ouvertures_uniques_30j", "delivres_30j", False),
    "taux_clic_30j": ("clics_uniques_30j", "delivres_30j", False),
    "taux_desinscription_30j": ("desinscriptions_30j", "delivres_30j", False),
    "taux_hard_bounce_30j": ("hard_bounces_30j", "envoyes_30j", False),
}
MESURES = (*MESURES_BASE, *MESURES_ENVOIS)

# Indicateurs dont on calcule l'évolution d'une semaine sur l'autre.
SUIVIS = (
    "nb_contacts", "nb_leads", "nb_abonnes", "nb_cesses",
    "leads_newsletter", "leads_achat_acte", "leads_jeu_partenariat_rvp", "leads_origine_inconnue",
    "campagnes_7j", "campagnes_30j", "envoyes_30j", *TAUX,
)

VUES_EXPORTEES = (
    "v_hist_sous_compte", "v_hist_groupe", "v_hist_global",
    "v_sous_comptes_semaine", "v_groupes_semaine", "v_global_semaine",
)


def _taux_ligne() -> str:
    return ",\n  ".join(f"CAST({n} AS DOUBLE) / NULLIF({d}, 0) AS {t}" for t, (n, d, _) in TAUX.items())


def _agregats() -> str:
    morceaux = [
        "count(*) AS nb_sous_comptes",
        "count(*) FILTER (WHERE base_ok AND envois_ok) AS nb_sous_comptes_complets",
        *(f"sum({m}) AS {m}" for m in MESURES),
        "max(derniere_campagne) AS derniere_campagne",
    ]
    for t, (n, d, deux_blocs) in TAUX.items():
        filtre = " FILTER (WHERE base_ok AND envois_ok)" if deux_blocs else ""
        morceaux.append(f"CAST(sum({n}){filtre} AS DOUBLE) / NULLIF(sum({d}){filtre}, 0) AS {t}")
    return ",\n  ".join(morceaux)


def _vue_semaine(nom: str, source: str, cles: tuple[str, ...]) -> str:
    jointure = " AND ".join(f"p.{k} IS NOT DISTINCT FROM c.{k}" for k in cles) or "TRUE"
    evolutions = ",\n  ".join(f"p.{m} AS prec_{m}, c.{m} - p.{m} AS evol_{m}" for m in SUIVIS)
    return f"""
CREATE OR REPLACE VIEW {nom} AS
WITH r AS (SELECT * FROM v_releves WHERE date_collecte = (SELECT max(date_collecte) FROM v_releves))
SELECT c.*, r.date_precedente,
  {evolutions}
FROM {source} c
JOIN r ON c.date_collecte = r.date_collecte
LEFT JOIN {source} p ON p.date_collecte = r.date_precedente AND {jointure}"""


def construire(con: duckdb.DuckDBPyConnection) -> None:
    """Crée les vues ; la vue « indicateurs » (propre/indicateurs/) doit exister."""
    con.execute("""
CREATE OR REPLACE VIEW v_releves AS
WITH d AS (SELECT DISTINCT date_collecte FROM indicateurs)
SELECT d.date_collecte,
  (SELECT max(x.date_collecte) FROM d x WHERE x.date_collecte <= d.date_collecte - 4) AS date_precedente,
  (SELECT max(x.date_collecte) FROM d x
     WHERE x.date_collecte BETWEEN d.date_collecte - 35 AND d.date_collecte - 21) AS date_il_y_a_4_semaines
FROM d""")
    con.execute(f"CREATE OR REPLACE VIEW v_hist_sous_compte AS SELECT *,\n  {_taux_ligne()}\nFROM indicateurs")
    con.execute(f"""
CREATE OR REPLACE VIEW v_hist_groupe AS
SELECT date_collecte, groupe_nom,
  {_agregats()}
FROM indicateurs GROUP BY date_collecte, groupe_nom""")
    con.execute(f"""
CREATE OR REPLACE VIEW v_hist_global AS
SELECT date_collecte,
  {_agregats()}
FROM indicateurs GROUP BY date_collecte""")
    con.execute(_vue_semaine("v_sous_comptes_semaine", "v_hist_sous_compte", ("sous_compte_id",)))
    con.execute(_vue_semaine("v_groupes_semaine", "v_hist_groupe", ("groupe_nom",)))
    con.execute(_vue_semaine("v_global_semaine", "v_hist_global", ()))


def exporter(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Copie chaque vue d'agrégat dans data/vues/<vue>.parquet (pour Power BI, Excel…)."""
    noms = []
    for vue in VUES_EXPORTEES:
        fichier = chemin("vues", f"{vue}.parquet")
        tmp = fichier.with_name(fichier.name + ".tmp")
        con.execute(f"COPY (SELECT * FROM {vue}) TO {_litteral(tmp)} (FORMAT parquet)")
        tmp.replace(fichier)
        noms.append(fichier.name)
    return noms
