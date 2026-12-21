"""Écriture Parquet (via DuckDB) et vues DuckDB.

Étages de data/ :
  brut/    instantanés datés des réponses utiles, champs filtrés (aucune donnée personnelle)
  propre/  tables normalisées en Parquet, une ligne par sous-compte (et par segment)
  vues/    agrégats exportés en Parquet (global, groupes, sous-comptes), lisibles par Power BI
  collecteur.duckdb  base qui expose propre/ et les vues d'agrégat sous forme de vues SQL
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable

import duckdb

from .config import dossier_data


def chemin(*parties: str) -> Path:
    p = dossier_data().joinpath(*parties)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _litteral(p: Path) -> str:
    return "'" + str(p).replace("'", "''") + "'"


def ecrire_json(fichier: Path, contenu: Any) -> None:
    tmp = fichier.with_name(fichier.name + ".tmp")
    tmp.write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, fichier)


def ecrire_parquet(fichier: Path, schema: dict[str, str], lignes: Iterable[tuple]) -> int:
    """Écrit les lignes dans un Parquet typé, de façon atomique. Renvoie le nombre de lignes."""
    fichier.parent.mkdir(parents=True, exist_ok=True)
    tmp = fichier.with_name(fichier.name + ".tmp")
    lignes = list(lignes)
    con = duckdb.connect()
    try:
        colonnes = ", ".join(f'"{nom}" {type_}' for nom, type_ in schema.items())
        con.execute(f"CREATE TABLE t ({colonnes})")
        if lignes:
            trous = ", ".join("?" for _ in schema)
            con.executemany(f"INSERT INTO t VALUES ({trous})", lignes)
        con.execute(f"COPY t TO {_litteral(tmp)} (FORMAT parquet)")
    finally:
        con.close()
    os.replace(tmp, fichier)
    return len(lignes)


def base() -> Path:
    return chemin("collecteur.duckdb")


def rafraichir_vues(con: duckdb.DuckDBPyConnection | None = None) -> Path:
    """(Re)crée dans collecteur.duckdb une vue SQL par table de propre/.

    Un fichier propre/x.parquet donne la vue « x » ; un dossier propre/x/ (un fichier par
    date de collecte) donne la vue « x » qui réunit toutes les dates.
    """
    db = base()
    proprietaire = con is None
    con = con or duckdb.connect(str(db))
    try:
        propre = dossier_data() / "propre"
        for f in sorted(propre.glob("*.parquet")):
            con.execute(f'CREATE OR REPLACE VIEW "{f.stem}" AS SELECT * FROM read_parquet({_litteral(f)})')
        for d in sorted(x for x in propre.iterdir() if x.is_dir()) if propre.exists() else []:
            if any(d.glob("*.parquet")):
                motif = _litteral(d / "*.parquet")
                con.execute(f'CREATE OR REPLACE VIEW "{d.name}" AS '
                            f"SELECT * FROM read_parquet({motif}, union_by_name = true)")
    finally:
        if proprietaire:
            con.close()
    return db
