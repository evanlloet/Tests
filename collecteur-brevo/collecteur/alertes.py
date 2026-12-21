"""Étape 5 : alertes de la semaine, seuils lus dans config.yaml (section « alertes »).

  aucun_envoi            aucune campagne envoyée depuis 30 jours
  desinscriptions        désinscriptions sur 30 j > facteur × moyenne des relevés précédents du sous-compte
  hard_bounce            taux de hard bounce sur 30 j > seuil
  baisse_leads           leads en baisse de plus de X % par rapport au relevé d'il y a 4 semaines
  pression               emails envoyés sur 30 j par contact > seuil (désactivée tant que le seuil est vide)
  collecte_en_echec      le sous-compte n'a pas pu être lu entièrement cette semaine
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import duckdb

from .stockage import chemin, ecrire_parquet

SCHEMA_ALERTES = {
    "date_collecte": "DATE",
    "sous_compte_id": "BIGINT",
    "nom": "VARCHAR",
    "groupe_nom": "VARCHAR",
    "type": "VARCHAR",
    "valeur": "DOUBLE",
    "seuil": "DOUBLE",
    "message": "VARCHAR",
}

LIBELLES = {
    "collecte_en_echec": "Collecte en échec",
    "aucun_envoi": "Aucun envoi",
    "desinscriptions": "Désinscriptions en hausse",
    "hard_bounce": "Hard bounce élevé",
    "baisse_leads": "Leads en baisse",
    "pression": "Pression élevée",
}


@dataclass
class Alerte:
    date_collecte: date
    sous_compte_id: int
    nom: str
    groupe_nom: str
    type: str
    valeur: float | None
    seuil: float | None
    message: str

    def ligne(self) -> tuple:
        return (self.date_collecte, self.sous_compte_id, self.nom, self.groupe_nom,
                self.type, self.valeur, self.seuil, self.message)


def _nombre(n: float) -> str:
    return f"{n:,.0f}".replace(",", "\u202f")


def _pct(x: float) -> str:
    return f"{x * 100:.1f}\u00a0%".replace(".", ",")


def _lignes(con, sql: str, params: list | None = None) -> list[dict]:
    resultat = con.execute(sql, params or [])
    colonnes = [c[0] for c in resultat.description]
    return [dict(zip(colonnes, ligne)) for ligne in resultat.fetchall()]


def _table_existe(con, nom: str) -> bool:
    return bool(con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [nom]).fetchone()[0])


def calculer(con: duckdb.DuckDBPyConnection, reglages: dict) -> list[Alerte]:
    """Alertes du dernier relevé. Les vues de l'étape 4 doivent exister."""
    s = reglages["alertes"]
    jour = con.execute("SELECT max(date_collecte) FROM indicateurs").fetchone()[0]
    if jour is None:
        return []
    releve = _lignes(con, "SELECT * FROM v_releves WHERE date_collecte = ?", [jour])[0]
    date_4s = releve["date_il_y_a_4_semaines"]

    moyennes = {r["sous_compte_id"]: r for r in _lignes(con, """
        SELECT sous_compte_id, avg(desinscriptions_30j) AS moyenne, count(*) AS n
        FROM indicateurs WHERE date_collecte < ? AND desinscriptions_30j IS NOT NULL
        GROUP BY sous_compte_id""", [jour])}
    leads_4s = {r["sous_compte_id"]: r["nb_leads"] for r in _lignes(con, """
        SELECT sous_compte_id, nb_leads FROM indicateurs WHERE date_collecte = ? AND base_ok""", [date_4s])
    } if date_4s else {}

    alertes: list[Alerte] = []
    for r in _lignes(con, "SELECT * FROM v_sous_comptes_semaine ORDER BY nom"):
        def ajouter(type_: str, valeur, seuil, message: str) -> None:
            alertes.append(Alerte(jour, r["sous_compte_id"], r["nom"], r["groupe_nom"], type_,
                                  None if valeur is None else float(valeur),
                                  None if seuil is None else float(seuil), message))

        if r["envois_ok"]:
            if r["campagnes_30j"] == 0 and s.get("aucun_envoi_jours"):
                derniere = r["derniere_campagne"]
                depuis = (f"dernière campagne le {derniere:%d/%m/%Y}" if derniere
                          else "aucune campagne sur 90 jours")
                ajouter("aucun_envoi", 0, s["aucun_envoi_jours"],
                        f"Aucune campagne envoyée depuis {s['aucun_envoi_jours']} jours ({depuis}).")

            volume_suffisant = (r["envoyes_30j"] or 0) >= (s.get("envois_min_pour_taux") or 0)
            taux_hb = r["taux_hard_bounce_30j"]
            if s.get("hard_bounce_max") is not None and taux_hb is not None and volume_suffisant \
                    and taux_hb > s["hard_bounce_max"]:
                ajouter("hard_bounce", taux_hb, s["hard_bounce_max"],
                        f"Hard bounce à {_pct(taux_hb)} sur 30 jours (seuil {_pct(s['hard_bounce_max'])}, "
                        f"{_nombre(r['hard_bounces_30j'])} adresses).")

            m = moyennes.get(r["sous_compte_id"])
            facteur = s.get("desinscriptions_facteur")
            if facteur and m and m["n"] >= int(s.get("desinscriptions_releves_min") or 1) \
                    and (m["moyenne"] or 0) > 0 and r["desinscriptions_30j"] > facteur * m["moyenne"]:
                ajouter("desinscriptions", r["desinscriptions_30j"], facteur * m["moyenne"],
                        f"{_nombre(r['desinscriptions_30j'])} désinscriptions sur 30 jours, "
                        f"contre {_nombre(m['moyenne'])} en moyenne sur {m['n']} relevés.")

        if r["base_ok"] and r["envois_ok"] and s.get("pression_max_30j") is not None \
                and r["pression_30j"] is not None and r["pression_30j"] > s["pression_max_30j"]:
            pression = f"{r['pression_30j']:.1f}".replace(".", ",")
            seuil = str(s["pression_max_30j"]).replace(".", ",")
            ajouter("pression", r["pression_30j"], s["pression_max_30j"],
                    f"{pression} emails par contact sur 30 jours (seuil {seuil}).")

        avant = leads_4s.get(r["sous_compte_id"])
        if r["base_ok"] and avant and s.get("baisse_leads_max") is not None:
            variation = (r["nb_leads"] - avant) / avant
            if variation < -s["baisse_leads_max"]:
                ajouter("baisse_leads", variation, -s["baisse_leads_max"],
                        f"Leads en baisse de {_pct(-variation)} en 4 semaines "
                        f"({_nombre(avant)} le {date_4s:%d/%m} → {_nombre(r['nb_leads'])}).")

    if _table_existe(con, "echecs"):
        for e in _lignes(con, """
            SELECT sous_compte_id, any_value(nom) AS nom, any_value(groupe_nom) AS groupe_nom,
                   string_agg(etape || ' : ' || message, ' ; ') AS detail
            FROM echecs WHERE date_collecte = ? GROUP BY sous_compte_id ORDER BY nom""", [jour]):
            alertes.append(Alerte(jour, e["sous_compte_id"], e["nom"], e["groupe_nom"], "collecte_en_echec",
                                  None, None, f"Collecte incomplète : {e['detail']}"))
    return alertes


def enregistrer(alertes: list[Alerte], jour: date) -> int:
    return ecrire_parquet(chemin("propre", "alertes", f"{jour:%Y-%m-%d}.parquet"), SCHEMA_ALERTES,
                          [a.ligne() for a in alertes])
