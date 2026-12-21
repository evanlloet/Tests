"""Configuration : chemins, constantes et lecture des clés.

Les clés ne sont jamais écrites dans le code : elles viennent du fichier .env
(à côté de ce dossier) ou, à défaut, du trousseau du système via « keyring ».
"""
from __future__ import annotations

import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_ENV = RACINE / ".env"

BREVO_API = "https://api.brevo.com/v3"
SERVICE_TROUSSEAU = "collecteur-brevo"
VARIABLE_CLE_MAITRE = "BREVO_CLE_MAITRE"

# Contrôles attendus par le Pôle Abonnements (affichés après l'inventaire).
NB_SOUS_COMPTES_ATTENDU = 71
NB_GROUPES_ATTENDU = 4


class CleManquante(RuntimeError):
    """La clé demandée n'est ni dans .env, ni dans le trousseau."""


def dossier_data() -> Path:
    """Dossier des données (data/ par défaut, COLLECTEUR_DATA pour le changer)."""
    return Path(os.environ.get("COLLECTEUR_DATA") or RACINE / "data")


def charger_env() -> None:
    from dotenv import load_dotenv

    load_dotenv(FICHIER_ENV, override=False)


def lire_cle(nom_variable: str) -> str:
    charger_env()
    valeur = os.environ.get(nom_variable, "").strip()
    if not valeur:
        valeur = _lire_trousseau(nom_variable)
    if not valeur:
        raise CleManquante(
            f"{nom_variable} est absente : renseignez-la dans {FICHIER_ENV} "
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
