"""Routine hebdomadaire du collecteur Brevo.

    python collecte.py                     tout : inventaire, collecte, vues, alertes, tableau de bord
    python collecte.py --plan              ce que la collecte va faire, sans collecter
    python collecte.py --sous-comptes 1,2  ne collecter que ces sous-comptes

Voir README.md.
"""
import sys

from collecteur.routine import main

if __name__ == "__main__":
    sys.exit(main())
