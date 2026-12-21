"""Étape 1 : inventaire des sous-comptes et des groupes, depuis le compte maître.

Endpoints (lecture seule, définis dans le SDK officiel brevo-python 5.4.0) :
  GET /corporate/subAccount?offset=&limit=  → {count, subAccounts: [{id, companyName, active, createdAt, groups: [{id, name}]}]}
  GET /corporate/groups                     → [{id, groupName}]

Seuls les champs ci-dessus sont conservés ; tout autre champ renvoyé par l'API est ignoré.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from .api import ClientBrevo
from .config import NB_GROUPES_ATTENDU, NB_SOUS_COMPTES_ATTENDU
from .stockage import chemin, ecrire_json, ecrire_parquet, rafraichir_vues

log = logging.getLogger("collecteur.inventaire")

TAILLE_PAGE = 20

SCHEMA_SOUS_COMPTES = {
    "sous_compte_id": "BIGINT",
    "nom": "VARCHAR",
    "actif": "BOOLEAN",
    "cree_le": "DATE",
    "nb_groupes": "INTEGER",
    "groupe_id": "VARCHAR",  # renseigné seulement si le sous-compte a exactement un groupe
    "groupe_nom": "VARCHAR",
    "groupes_ids": "VARCHAR[]",
    "groupes_noms": "VARCHAR[]",
    "date_inventaire": "DATE",
}
SCHEMA_GROUPES = {
    "groupe_id": "VARCHAR",
    "groupe_nom": "VARCHAR",
    "nb_sous_comptes": "INTEGER",
    "nb_actifs": "INTEGER",
    "date_inventaire": "DATE",
}


@dataclass
class SousCompte:
    id: int
    nom: str
    actif: bool
    cree_le: date | None
    groupes: list[tuple[str, str]] = field(default_factory=list)  # (id, nom)

    @property
    def groupe_unique(self) -> tuple[str, str] | None:
        return self.groupes[0] if len(self.groupes) == 1 else None


@dataclass
class Inventaire:
    date_inventaire: date
    sous_comptes: list[SousCompte]
    groupes: dict[str, str]  # id → nom, union de /corporate/groups et des groupes vus sur les sous-comptes
    nb_appels: int = 0

    def membres(self, groupe_id: str) -> list[SousCompte]:
        return [sc for sc in self.sous_comptes if any(g == groupe_id for g, _ in sc.groupes)]

    def controles(self) -> list[tuple[bool, str]]:
        n, g = len(self.sous_comptes), len(self.groupes)
        sans = [sc.nom for sc in self.sous_comptes if not sc.groupes]
        plusieurs = [sc.nom for sc in self.sous_comptes if len(sc.groupes) > 1]
        inactifs = [sc.nom for sc in self.sous_comptes if not sc.actif]
        return [
            (n == NB_SOUS_COMPTES_ATTENDU, f"{n} sous-comptes (attendu : {NB_SOUS_COMPTES_ATTENDU})"),
            (g == NB_GROUPES_ATTENDU, f"{g} groupes (attendu : {NB_GROUPES_ATTENDU})"),
            (not sans, f"{len(sans)} sous-compte(s) sans groupe" + (f" : {', '.join(sans)}" if sans else "")),
            (not plusieurs, f"{len(plusieurs)} sous-compte(s) dans plusieurs groupes"
             + (f" : {', '.join(plusieurs)}" if plusieurs else "")),
            (not inactifs, f"{len(inactifs)} sous-compte(s) inactif(s)" + (f" : {', '.join(inactifs)}" if inactifs else "")),
        ]


# -- lecture ------------------------------------------------------------------
def _date(valeur) -> date | None:
    if valeur in (None, ""):
        return None
    try:
        nombre = float(valeur)
        if nombre > 1e11:  # millisecondes
            nombre /= 1000
        return datetime.fromtimestamp(nombre, tz=timezone.utc).date()
    except (TypeError, ValueError):
        try:
            return date.fromisoformat(str(valeur)[:10])
        except ValueError:
            return None


def lire_sous_comptes(client: ClientBrevo) -> tuple[list[SousCompte], list[dict]]:
    """Renvoie les sous-comptes et leur forme brute filtrée (pour data/brut/)."""
    par_id: dict[int, SousCompte] = {}
    brut: dict[int, dict] = {}
    for sc in client.paginer("corporate/subAccount", "subAccounts", taille_page=TAILLE_PAGE):
        groupes = [(str(g.get("id") or ""), str(g.get("name") or "").strip()) for g in sc.get("groups") or []]
        ident = int(sc["id"])
        par_id[ident] = SousCompte(
            id=ident,
            nom=str(sc.get("companyName") or "").strip(),
            actif=bool(sc.get("active")),
            cree_le=_date(sc.get("createdAt")),
            groupes=sorted(set(groupes)),
        )
        brut[ident] = {
            "id": ident,
            "companyName": sc.get("companyName"),
            "active": sc.get("active"),
            "createdAt": sc.get("createdAt"),
            "groups": [{"id": gid, "name": gnom} for gid, gnom in groupes],
        }
    return sorted(par_id.values(), key=lambda s: s.id), [brut[i] for i in sorted(brut)]


def lire_groupes(client: ClientBrevo) -> list[dict]:
    reponse = client.get("corporate/groups") or []
    if isinstance(reponse, dict):  # par sécurité si l'API enveloppe la liste
        reponse = reponse.get("groups") or []
    return [{"id": str(g.get("id") or ""), "groupName": str(g.get("groupName") or "").strip()} for g in reponse]


# -- étape complète -------------------------------------------------------------
def executer(client: ClientBrevo, *, aujourd_hui: date | None = None) -> Inventaire:
    jour = aujourd_hui or date.today()
    log.info("Lecture de la liste des sous-comptes…")
    sous_comptes, brut_sc = lire_sous_comptes(client)
    log.info("Lecture de la liste des groupes…")
    brut_groupes = lire_groupes(client)

    groupes = {g["id"]: g["groupName"] for g in brut_groupes}
    for sc in sous_comptes:
        for gid, gnom in sc.groupes:
            groupes.setdefault(gid, gnom)
    inv = Inventaire(jour, sous_comptes, dict(sorted(groupes.items(), key=lambda kv: kv[1])), client.nb_appels)

    ecrire_json(chemin("brut", "inventaire", f"{jour:%Y-%m-%d}.json"),
                {"date_inventaire": jour.isoformat(), "sous_comptes": brut_sc, "groupes": brut_groupes})
    ecrire_parquet(chemin("propre", "sous_comptes.parquet"), SCHEMA_SOUS_COMPTES, [
        (sc.id, sc.nom, sc.actif, sc.cree_le, len(sc.groupes),
         sc.groupe_unique[0] if sc.groupe_unique else None,
         sc.groupe_unique[1] if sc.groupe_unique else None,
         [g for g, _ in sc.groupes], [n for _, n in sc.groupes], jour)
        for sc in sous_comptes
    ])
    ecrire_parquet(chemin("propre", "groupes.parquet"), SCHEMA_GROUPES, [
        (gid, gnom, len(m := inv.membres(gid)), sum(sc.actif for sc in m), jour)
        for gid, gnom in inv.groupes.items()
    ])
    rafraichir_vues()
    log.info("Inventaire écrit : %d sous-comptes, %d groupes, %d appels API",
             len(sous_comptes), len(groupes), client.nb_appels)
    return inv


# -- affichage ------------------------------------------------------------------
def tableau(entetes: list[str], lignes: list[list]) -> str:
    cellules = [[("" if v is None else str(v)) for v in ligne] for ligne in [entetes, *lignes]]
    largeurs = [max(len(c) for c in colonne) for colonne in zip(*cellules)]
    rendu = ["  ".join(c.ljust(w) for c, w in zip(ligne, largeurs)).rstrip() for ligne in cellules]
    rendu.insert(1, "  ".join("-" * w for w in largeurs))
    return "\n".join(rendu)


def _libelle_groupe(sc: SousCompte) -> str:
    if not sc.groupes:
        return "(sans groupe)"
    return " + ".join(n for _, n in sc.groupes)


def afficher(inv: Inventaire) -> str:
    lignes = sorted(inv.sous_comptes, key=lambda s: (_libelle_groupe(s).lower(), s.nom.lower()))
    detail = tableau(
        ["Groupe", "Id", "Sous-compte", "Actif", "Créé le"],
        [[_libelle_groupe(s), s.id, s.nom, "oui" if s.actif else "NON", s.cree_le] for s in lignes],
    )
    resume = tableau(
        ["Groupe", "Id groupe", "Sous-comptes", "dont actifs"],
        [[nom, gid, len(m := inv.membres(gid)), sum(s.actif for s in m)] for gid, nom in inv.groupes.items()],
    )
    controles = "\n".join(f"  [{'OK' if ok else '!!'}] {texte}" for ok, texte in inv.controles())
    return (
        f"Inventaire du {inv.date_inventaire:%d/%m/%Y} ({inv.nb_appels} appels API)\n\n"
        f"{detail}\n\nPar groupe\n\n{resume}\n\nContrôles\n{controles}\n"
    )


def charger() -> Inventaire | None:
    """Dernier inventaire enregistré (data/propre/sous_comptes.parquet), ou None."""
    import duckdb

    fichier = chemin("propre", "sous_comptes.parquet")
    if not fichier.exists():
        return None
    con = duckdb.connect()
    try:
        chemin_sql = str(fichier).replace("'", "''")
        lignes = con.execute(f"""SELECT sous_compte_id, nom, actif, cree_le, groupes_ids, groupes_noms, date_inventaire
                                 FROM read_parquet('{chemin_sql}') ORDER BY sous_compte_id""").fetchall()
    finally:
        con.close()
    sous_comptes = [SousCompte(i, n, a, c, list(zip(gi or [], gn or []))) for i, n, a, c, gi, gn, _ in lignes]
    groupes = {gid: gnom for sc in sous_comptes for gid, gnom in sc.groupes}
    jour = lignes[0][6] if lignes else date.today()
    return Inventaire(jour, sous_comptes, dict(sorted(groupes.items(), key=lambda kv: kv[1])))
