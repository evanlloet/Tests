# Collecteur Brevo

Outil local qui parcourt chaque semaine les sous-comptes Brevo d'actu.fr depuis le
compte maître, calcule des indicateurs agrégés et produit un tableau de bord
(global, par groupe, par marque).

## Règles appliquées par le code

- **Aucune donnée personnelle sur disque** : les contacts sont lus en mémoire,
  agrégés puis jetés. Seuls des comptages et des taux sont enregistrés. Le
  journal masque en plus toute adresse email ou clé qui apparaîtrait dans un
  message d'erreur de l'API.
- **Secrets** : clés dans `.env` (ou dans le trousseau du système), jamais dans le
  code. Une clé ne s'affiche que masquée (`xkeysib-…a1b2`). `.env` et `data/`
  sont exclus de git (voir `.gitignore`).
- **Lecture seule** : le client HTTP refuse toute méthode autre que GET. Seule la
  création des clés des sous-comptes (étape 2) passera outre, après accord.
- **Débit** : 4 requêtes/s au plus par clé, pause quand le quota annoncé par
  l'API est épuisé, reprise après 429, 5xx ou coupure réseau (6 essais).

## Installation

```bash
cd collecteur-brevo
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # puis renseigner BREVO_CLE_MAITRE dans .env
```

La clé est une clé API v3 du **compte maître** (Admin). Si les IP autorisées sont
restreintes dans Brevo, l'adresse IP du poste doit y figurer.

## Étape 1 : inventaire

```bash
python -m collecteur inventaire
```

Appels : `GET /corporate/subAccount` (paginé par 20) et `GET /corporate/groups`,
soit 5 appels pour 71 sous-comptes. Affiche le tableau des sous-comptes (groupe,
id, nom, actif, date de création), le résumé par groupe et les contrôles :
71 sous-comptes, 4 groupes, aucun sous-compte sans groupe ou dans plusieurs.

Fichiers écrits :

| Fichier | Contenu |
| --- | --- |
| `data/brut/inventaire/AAAA-MM-JJ.json` | réponse de l'API, réduite aux champs id, companyName, active, createdAt, groups |
| `data/propre/sous_comptes.parquet` | une ligne par sous-compte : `sous_compte_id`, `nom`, `actif`, `cree_le`, `nb_groupes`, `groupe_id`, `groupe_nom`, `groupes_ids`, `groupes_noms`, `date_inventaire` |
| `data/propre/groupes.parquet` | une ligne par groupe : `groupe_id`, `groupe_nom`, `nb_sous_comptes`, `nb_actifs`, `date_inventaire` |
| `data/collecteur.duckdb` | vues SQL `sous_comptes` et `groupes` sur les fichiers Parquet |
| `data/journal/AAAA-MM-JJ.log` | journal de la commande (sans clé ni email) |

`groupe_id` et `groupe_nom` ne sont renseignés que si le sous-compte appartient
à exactement un groupe ; la liste complète est dans `groupes_ids` / `groupes_noms`.

Pour interroger la base : `duckdb data/collecteur.duckdb "select * from groupes"`.

## Tests

```bash
pip install pytest
python -m pytest
```

Les tests simulent l'API : aucune requête ne part vers Brevo.

## Avancement

1. Inventaire des sous-comptes et des groupes : **fait, à valider**
2. Clés « collecteur-stats » des sous-comptes : création après accord
3. Collecte V1 (base, envois, santé), une ligne datée par sous-compte et par exécution
4. Vues : global, par groupe, par sous-compte, évolution sur une semaine
5. Alertes, seuils dans `config.yaml`
6. Tableau de bord HTML statique
7. Routine hebdomadaire : `python collecte.py`
