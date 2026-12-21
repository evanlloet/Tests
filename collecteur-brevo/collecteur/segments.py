"""Règles métier : statut d'un contact selon DATEFIN, source d'un lead selon CODEJEU.

Ces fonctions reçoivent une seule valeur d'attribut et renvoient une catégorie :
elles ne voient jamais l'adresse ni l'identifiant du contact.
"""
from __future__ import annotations

import re
from datetime import date, datetime

STATUTS = ("lead", "abonne", "cesse", "datefin_invalide")
SOURCES = ("newsletter", "achat_acte", "jeu_partenariat_rvp", "origine_inconnue")

MOTIF_NEWSLETTER = re.compile(r"op\s*-\s*mediego", re.IGNORECASE)
MOTIF_ACHAT_ACTE = re.compile(r"achats?\s*-\s*acte", re.IGNORECASE)
FORMATS_DATE = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d")


def lire_date(valeur) -> date | None:
    """Date d'un attribut Brevo : AAAA-MM-JJ (avec ou sans heure) ou JJ/MM/AAAA."""
    if valeur is None:
        return None
    if isinstance(valeur, datetime):
        return valeur.date()
    if isinstance(valeur, date):
        return valeur
    texte = str(valeur).strip()
    if not texte:
        return None
    for fmt in FORMATS_DATE:
        try:
            return datetime.strptime(texte[:10], fmt).date()
        except ValueError:
            continue
    return None


def vide(valeur) -> bool:
    return valeur is None or (isinstance(valeur, str) and not valeur.strip())


def statut_datefin(valeur, aujourd_hui: date) -> str:
    """Lead : DATEFIN vide. Abonné : DATEFIN postérieure à hier (donc ≥ aujourd'hui).
    Cessé : DATEFIN antérieure à aujourd'hui. Valeur illisible : datefin_invalide."""
    if vide(valeur):
        return "lead"
    fin = lire_date(valeur)
    if fin is None:
        return "datefin_invalide"
    return "abonne" if fin >= aujourd_hui else "cesse"


def source_codejeu(valeur) -> str:
    """« OP - Mediego » → newsletter ; « Achats-acte » → achat à l'acte ;
    autre valeur → jeu, partenariat ou borne de RVP ; vide → origine inconnue."""
    if vide(valeur):
        return "origine_inconnue"
    texte = str(valeur)
    if MOTIF_NEWSLETTER.search(texte):
        return "newsletter"
    if MOTIF_ACHAT_ACTE.search(texte):
        return "achat_acte"
    return "jeu_partenariat_rvp"


def attribut(attributs: dict, nom: str):
    """Valeur d'un attribut, sans tenir compte de la casse de son nom."""
    if nom in attributs:
        return attributs[nom]
    nom_min = nom.lower()
    for cle, valeur in attributs.items():
        if cle.lower() == nom_min:
            return valeur
    return None
