"""Configuration : chemins, constantes et lecture des clés.

Les clés ne sont jamais écrites dans le code : elles viennent du fichier .env
(à côté de ce dossier) ou, à défaut, du trousseau du système via « keyring ».
"""
from __future__ import annotations

import copy
import os
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_CONFIG = RACINE / "config.yaml"

BREVO_API = "https://api.brevo.com/v3"
SERVICE_TROUSSEAU = "collecteur-brevo"
VARIABLE_CLE_MAITRE = "BREVO_CLE_MAITRE"
PREFIXE_CLE_SOUS_COMPTE = "BREVO_CLE_SC_"

# Contrôles attendus par le Pôle Abonnements (affichés après l'inventaire).
NB_SOUS_COMPTES_ATTENDU = 71
NB_GROUPES_ATTENDU = 4


class CleManquante(RuntimeError):
    """La clé demandée n'est ni dans .env, ni dans le trousseau."""


def dossier_data() -> Path:
    """Dossier des données (data/ par défaut, COLLECTEUR_DATA pour le changer)."""
    return Path(os.environ.get("COLLECTEUR_DATA") or RACINE / "data")


def fichier_env() -> Path:
    """Fichier .env à côté du dossier collecteur/ (COLLECTEUR_ENV pour le changer)."""
    return Path(os.environ.get("COLLECTEUR_ENV") or RACINE / ".env")


def charger_env() -> None:
    from dotenv import load_dotenv

    load_dotenv(fichier_env(), override=False)


def variable_cle_sous_compte(sous_compte_id: int) -> str:
    return f"{PREFIXE_CLE_SOUS_COMPTE}{int(sous_compte_id)}"


def cle_sous_compte(sous_compte_id: int) -> str | None:
    """Clé du sous-compte, ou None si elle n'est ni dans .env ni dans le trousseau."""
    try:
        return lire_cle(variable_cle_sous_compte(sous_compte_id))
    except CleManquante:
        return None


def lire_cle(nom_variable: str) -> str:
    charger_env()
    valeur = os.environ.get(nom_variable, "").strip()
    if not valeur:
        valeur = _lire_trousseau(nom_variable)
    if not valeur:
        raise CleManquante(
            f"{nom_variable} est absente : renseignez-la dans {fichier_env()} "
            f"(modèle : .env.example) ou dans le trousseau, service « {SERVICE_TROUSSEAU} »."
        )
    return valeur


def _lire_trousseau(nom_variable: str) -> str:
    try:
        import keyring  # facultatif
    except ImportError:
        return ""
    try:
        return (keyring.get_password(SERVICE_TROUSSEAU, nom_variable) or "").strip()
    except Exception:  # pas de trousseau disponible sur cette machine
        return ""


def masquer(cle: str) -> str:
    """Forme affichable d'une clé : préfixe et 4 derniers caractères seulement."""
    if not cle:
        return "(vide)"
    prefixe = next((p for p in ("xkeysib-", "xsmtpsib-") if cle.startswith(p)), "")
    fin = cle[-4:] if len(cle) >= 16 else ""
    return f"{prefixe}…{fin}"


def ajouter_au_env(nom_variable: str, valeur: str) -> Path:
    """Écrit (ou remplace) une variable dans .env, de façon atomique, fichier lisible par vous seul.

    La valeur n'est jamais journalisée ni affichée.
    """
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", nom_variable) or not valeur or "\n" in valeur:
        raise ValueError("nom de variable ou valeur invalide")
    fichier = fichier_env()
    lignes = fichier.read_text(encoding="utf-8").splitlines() if fichier.exists() else []
    lignes = [l for l in lignes if not l.split("=", 1)[0].strip() == nom_variable]
    lignes.append(f"{nom_variable}={valeur}")
    tmp = fichier.with_name(fichier.name + ".tmp")
    tmp.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:  # Windows : droits gérés autrement
        pass
    os.replace(tmp, fichier)
    os.environ[nom_variable] = valeur
    return fichier


# -- réglages (config.yaml) ---------------------------------------------------------
REGLAGES_PAR_DEFAUT: dict = {
    "alertes": {
        "aucun_envoi_jours": 30,
        "desinscriptions_facteur": 2.0,
        "desinscriptions_releves_min": 4,
        "hard_bounce_max": 0.02,
        "envois_min_pour_taux": 200,
        "baisse_leads_max": 0.10,
        "pression_max_30j": None,
    },
    "collecte": {
        "sous_comptes_en_parallele": 2,
        "requetes_par_seconde": 4,
        "taille_page_contacts": 1000,
        "inclure_inactifs": False,
    },
    "attributs": {"datefin": "DATEFIN", "codejeu": "CODEJEU"},
    "cles": {
        "nom": "collecteur-stats",
        "mode": "restricted",
        "privileges": [
            {"resource": "contacts", "action": "read"},
            {"resource": "email_campaigns", "action": "read"},
        ],
    },
    "tableau_de_bord": {"semaines_historique": 26},
}


def _fusion(base: dict, ajout: dict) -> dict:
    resultat = copy.deepcopy(base)
    for cle, valeur in (ajout or {}).items():
        if isinstance(valeur, dict) and isinstance(resultat.get(cle), dict):
            resultat[cle] = _fusion(resultat[cle], valeur)
        else:
            resultat[cle] = valeur
    return resultat


def charger_reglages(fichier: Path | None = None) -> dict:
    """config.yaml fusionné avec les valeurs par défaut (une clé absente garde son défaut)."""
    import yaml

    fichier = fichier or Path(os.environ.get("COLLECTEUR_CONFIG") or FICHIER_CONFIG)
    contenu = yaml.safe_load(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}
    return _fusion(REGLAGES_PAR_DEFAUT, contenu or {})
