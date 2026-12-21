# Collecteur Brevo

Outil local qui parcourt chaque semaine les sous-comptes Brevo d'actu.fr (un par
hebdomadaire) depuis le compte maître, calcule des indicateurs agrégés et produit un
tableau de bord HTML : global, par groupe Brevo et par marque.

## Règles appliquées par le code

- **Aucune donnée personnelle sur disque.** Les contacts sont lus page par page en
  mémoire, comptés, puis oubliés. Seuls des comptages et des taux par sous-compte sont
  enregistrés. Le journal masque en plus toute adresse email ou clé qui apparaîtrait
  dans un message d'erreur de l'API.
- **Secrets.** Les clés vont dans `.env` (ou dans le trousseau du système), jamais dans
  le code. Une clé ne s'affiche que masquée (`xkeysib-…a1b2`). `.env` et `data/` sont
  exclus de git.
- **Lecture seule.** Le client HTTP refuse toute méthode autre que GET. Seule exception :
  la création des clés des sous-comptes (`python -m collecteur cles --creer`), qui exige
  une confirmation tapée au clavier.
- **Débit.** Au plus 4 requêtes par seconde et par clé, 2 sous-comptes en parallèle.
  L'outil fait une pause quand le quota annoncé par l'API est épuisé et réessaie après
  une erreur 429, 5xx ou une coupure réseau (6 essais). Un sous-compte en échec est noté
  au journal sans arrêter les autres.

## Installation

Python 3.10 ou plus récent.

```bash
cd collecteur-brevo
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows : copy .env.example .env
```

## Où mettre les clés

Ouvrez `collecteur-brevo/.env` dans un éditeur de texte.

- `BREVO_CLE_MAITRE=` : collez la clé API v3 du **compte maître** (Admin), sans
  guillemets. Si les IP autorisées sont restreintes dans Brevo, l'adresse IP du poste
  doit y figurer.
- `BREVO_CLE_SC_<id>=` : une ligne par sous-compte. L'outil les écrit lui-même à
  l'étape 2 ; vous n'avez pas à les saisir.

Quand l'outil écrit dans `.env`, il en limite la lecture à votre compte (macOS, Linux).
Alternative : le trousseau du système (`pip install keyring`), service
`collecteur-brevo`, identifiant = nom de la variable.

## Mise en route (une seule fois)

**1. Inventaire** (5 appels, lecture seule)

```bash
python -m collecteur inventaire
```

Affiche les sous-comptes (groupe, id, nom, actif, date de création), le nombre par
groupe et les contrôles attendus : 71 sous-comptes, 4 groupes, aucun sous-compte sans
groupe ou dans plusieurs.

**2. Clés des sous-comptes**

```bash
python -m collecteur cles
```

Vérifie, pour chaque sous-compte, si une clé « collecteur-stats » existe dans Brevo et si
sa valeur est dans `.env`, puis affiche le plan de création. Rien n'est créé.

```bash
python -m collecteur cles --creer --pilote
```

Crée **une seule** clé (premier sous-compte à créer), avec un accès restreint en lecture
aux contacts et aux campagnes (`config.yaml`, section `cles`). La range dans `.env` et la
teste en lecture. Si le test échoue, ajustez les privilèges dans `config.yaml` avant
d'aller plus loin.

```bash
python -m collecteur cles --creer
```

Crée les clés restantes. Brevo ne renvoie la valeur d'une clé qu'à sa création : si une
clé « collecteur-stats » existe déjà sans être dans `.env` (état « à récupérer »),
l'outil ne peut pas la relire. Il faudra la supprimer dans Brevo puis la recréer.

**3. Plan de la première collecte** (1 appel par sous-compte)

```bash
python collecte.py --plan
```

Indique, pour chaque sous-compte, le nombre de contacts et le nombre d'appels prévus,
ainsi qu'une durée minimale estimée.

## Chaque semaine

```bash
python collecte.py
```

Une seule commande fait tout : inventaire, collecte des indicateurs, vues, alertes,
export et tableau de bord. Elle se termine par un résumé :

```
Résumé de la collecte du 21/12/2026
  Sous-comptes traités : 71 / 71
  Complets : 70 · partiels : 1 · en échec : 0 · sans clé : 0
  Détail des échecs :
    - Hebdo X (1234) : base : HTTP 503 sur contacts : …
  Durée : 1 h 04 min · appels API : 9 412
  Alertes : 5 sur 5 marque(s) (aucun envoi : 2, hard bounce élevé : 1, …)
  Tableau de bord : …/collecteur-brevo/data/tableau_de_bord.html
  Relancer les échecs : python collecte.py --sous-comptes 1234
```

- Ouvrez `data/tableau_de_bord.html` dans le navigateur (double-clic). Aucun serveur
  n'est nécessaire.
- `python collecte.py --sous-comptes 1234,5678` relance des sous-comptes le même jour.
  Leurs lignes remplacent celles du relevé du jour ; les autres sont conservées.
- `python -m collecteur tableau` régénère les vues, les alertes et le tableau de bord
  (par exemple après avoir changé un seuil) sans rappeler Brevo.
- Code de sortie : 0 si tout est lu, 2 si un sous-compte est en échec, 1 si la routine
  n'a pas pu tourner (clé maître absente, par exemple).

## Lancer automatiquement chaque lundi

La commande n'a pas besoin d'être lancée depuis le dossier : les chemins sont relatifs
au script. L'ordinateur doit être allumé et la session ouverte à l'heure prévue.

**macOS ou Linux** (cron) : `crontab -e`, puis ajoutez une ligne (lundi, 7 h 30) :

```
30 7 * * 1 /chemin/vers/collecteur-brevo/.venv/bin/python /chemin/vers/collecteur-brevo/collecte.py >> /chemin/vers/collecteur-brevo/data/journal/lundi.log 2>&1
```

Sur macOS, si le dossier est dans Documents ou Bureau, donnez à `cron` l'accès complet
au disque (Réglages Système > Confidentialité et sécurité). Si le Mac dort à 7 h 30,
cron saute la semaine : préférez alors une heure où il est éveillé.

**Windows** (Planificateur de tâches), dans une invite de commandes :

```
schtasks /Create /SC WEEKLY /D MON /ST 07:30 /TN "Collecteur Brevo" /TR "\"C:\chemin\collecteur-brevo\.venv\Scripts\python.exe\" \"C:\chemin\collecteur-brevo\collecte.py\""
```

Puis, dans le Planificateur de tâches, propriétés de la tâche > Paramètres : cochez
« Exécuter la tâche dès que possible si un démarrage planifié est manqué ».

Chaque lancement écrit son journal dans `data/journal/AAAA-MM-JJ.log`.

## Le tableau de bord

1. **Les marques à regarder cette semaine** : une carte par marque en alerte, avec un
   lien vers sa fiche.
2. **Chiffres globaux** : tuiles avec l'évolution sur une semaine, leads par source,
   tableau par groupe Brevo.
3. **Tous les sous-comptes** : tableau triable (clic sur un en-tête), filtrable par groupe,
   par nom et « en alerte seulement ».
4. **Fiche marque** : chiffres de la semaine, leads par source et 4 courbes (base,
   pression, ouverture et clic, désinscription et hard bounce avec le seuil d'alerte).
   Survolez une courbe ou utilisez les flèches du clavier pour lire les valeurs ; le
   détail semaine par semaine est sous « Voir les valeurs ».

Couleurs actu : bleu #2E9FEF pour les données, jaune #FFD600 pour les points
d'attention, toujours accompagné d'un pictogramme et d'un libellé.

## Ce que signifie chaque indicateur

| Indicateur | Définition |
| --- | --- |
| Contacts | Adresses du sous-compte (un contact = une adresse email unique). |
| Leads | Contacts dont DATEFIN est vide. |
| Abonnés | DATEFIN postérieure à hier, c'est-à-dire égale ou postérieure au jour du relevé. |
| Cessés | DATEFIN antérieure au jour du relevé. |
| DATEFIN illisible | DATEFIN remplie mais qui n'est pas une date (AAAA-MM-JJ ou JJ/MM/AAAA) : comptée à part. |
| Leads par source | Selon CODEJEU : contient « OP - Mediego » → newsletter ; contient « Achats-acte » → achat à l'acte ; autre valeur → jeu, partenariat ou borne RVP ; vide → origine inconnue. |
| Contacts bloqués | Contacts en liste noire email (`emailBlacklisted`), comptés dans « Contacts ». |
| Campagnes 7 / 30 / 90 j | Campagnes email envoyées dans la période, selon leur date d'envoi. |
| Emails envoyés 7 / 30 / 90 j | Somme des emails envoyés par ces campagnes (destinataires). |
| Pression 7 / 30 / 90 j | Emails envoyés ÷ contacts : nombre moyen d'emails reçus par contact sur la période. |
| Taux d'ouverture 30 j | Ouvreurs uniques ÷ emails délivrés, campagnes des 30 derniers jours. |
| Taux de clic 30 j | Cliqueurs uniques ÷ emails délivrés. |
| Taux de désinscription 30 j | Désinscriptions ÷ emails délivrés. |
| Taux de hard bounce 30 j | Hard bounces ÷ emails envoyés. |
| Évolution | Différence avec le relevé de la semaine précédente (au moins 4 jours avant). Pour un taux, elle est en points. |

Les taux d'un groupe ou du global sont recalculés à partir des comptages cumulés : ce
n'est pas la moyenne des taux des marques. La pression d'un groupe ne retient que les
sous-comptes dont la base et les envois ont été lus.

## Alertes et seuils

Les seuils sont dans `config.yaml`, modifiable librement.

| Alerte | Règle | Réglage |
| --- | --- | --- |
| Aucun envoi | Aucune campagne depuis 30 jours. | `aucun_envoi_jours` |
| Désinscriptions en hausse | Désinscriptions sur 30 j > 2 × la moyenne des relevés précédents du sous-compte, à partir de 4 relevés. | `desinscriptions_facteur`, `desinscriptions_releves_min` |
| Hard bounce élevé | Taux de hard bounce sur 30 j > 2 %, à partir de 200 emails envoyés. | `hard_bounce_max`, `envois_min_pour_taux` |
| Leads en baisse | Leads en baisse de plus de 10 % par rapport au relevé d'il y a 4 semaines (21 à 35 jours avant). | `baisse_leads_max` |
| Pression élevée | Pression sur 30 j > seuil. **Désactivée tant que le seuil est vide.** | `pression_max_30j` |
| Collecte en échec | Le sous-compte n'a pas pu être lu entièrement cette semaine. | — |

## Fichiers produits

| Emplacement | Contenu |
| --- | --- |
| `data/brut/inventaire/AAAA-MM-JJ.json` | Liste des sous-comptes reçue de l'API, réduite aux champs utiles. |
| `data/propre/sous_comptes.parquet`, `groupes.parquet` | Dernier inventaire. |
| `data/propre/indicateurs/AAAA-MM-JJ.parquet` | Une ligne par sous-compte et par relevé : l'historique, semaine après semaine. |
| `data/propre/echecs/`, `data/propre/alertes/` | Échecs et alertes de chaque relevé. |
| `data/vues/*.parquet` | Agrégats exportés (historique et semaine, par sous-compte, groupe et global), lisibles par Power BI ou Excel. |
| `data/collecteur.duckdb` | Base DuckDB qui expose tout cela en vues SQL. |
| `data/tableau_de_bord.html` | Le tableau de bord. |
| `data/journal/` | Journaux, sans clé ni email. |

Interroger la base, par exemple : `duckdb data/collecteur.duckdb "select * from v_groupes_semaine"`.

## Démonstration sur données simulées

```bash
python tests/demo.py
```

Génère dans `data_demo/` 8 semaines de relevés **fictifs** pour 71 sous-comptes, et un
tableau de bord marqué « données simulées ». Rien n'est envoyé à Brevo.

## Tests

```bash
pip install pytest
python -m pytest
```

Les tests utilisent un faux Brevo (`tests/simulateur.py`) : aucune requête ne part. Ils
vérifient en particulier :

- qu'aucune adresse, aucun prénom et aucune clé n'atterrit sur disque ;
- que seules des lectures sont faites hors création de clé ;
- l'isolement des échecs et la reprise après 429 ;
- les calculs, les évolutions et les alertes.

## Limites connues

- **Ce qui n'est pas dans Brevo n'est pas compté** : par exemple, les créations de compte
  sans achat.
- **Un lead ne garde qu'un CODEJEU**, écrasé à chaque nouvelle opération : la source est
  celle de la dernière opération, pas forcément celle du recrutement d'origine.
- **Pas de dédoublonnage entre marques** : une même personne inscrite à deux hebdos compte
  deux fois dans le global, qui est la somme des sous-comptes.
- **Seules les campagnes email classiques** sont comptées. Les automatisations
  (workflows), les emails transactionnels, les SMS et WhatsApp ne le sont pas : la
  pression réelle peut être plus forte.
- **La pression est une moyenne** sur tous les contacts, ciblés ou non, bloqués compris.
  Elle ne montre pas la pression subie par les contacts les plus sollicités.
- **Les statistiques continuent d'évoluer après l'envoi** : sur 30 jours, les campagnes
  les plus récentes ont encore peu d'ouvertures et de clics. Les ouvertures incluent
  celles déclenchées automatiquement par Apple Mail (le nombre est conservé dans
  `ouvertures_mpp_30j`).
- **Les désinscriptions sont celles attribuées aux campagnes**, pas celles faites par
  d'autres voies.
- **L'historique commence au premier lancement.** L'alerte désinscriptions attend 4
  relevés, l'alerte baisse des leads 4 semaines.
- **Toute la base est relue chaque semaine** (1 appel pour 1 000 contacts) : la durée
  croît avec la taille des bases. Si des contacts sont créés ou supprimés pendant la
  lecture, un léger écart est possible ; il est signalé au journal (lus / annoncés).
- **Le groupe d'une marque est celui du jour du relevé** : un changement de groupe vaut
  pour les relevés suivants.
- **Les sous-comptes inactifs sont ignorés** (`inclure_inactifs` dans `config.yaml`).
- **Points vérifiés dans le SDK officiel `brevo-python` 5.4.0** (généré par Brevo à partir
  de sa définition d'API), mais pas encore sur developers.brevo.com :
  - les noms de ressources des privilèges de clé (`contacts`, `email_campaigns`) : la clé
    pilote le dira ;
  - la taille maximale des pages de sous-comptes : l'outil en lit 20 par page, par
    prudence ;
  - les noms des en-têtes de quota : plusieurs variantes sont reconnues.

## Propositions pour la V2

1. **Pression par segment** (leads, abonnés, cessés, et par source). Chaque campagne
   indique ses listes destinataires ; avec la taille de chaque liste (`GET
   /contacts/lists`), on obtient une pression par liste, toujours en lecture seule. Une
   pression par contact demanderait l'export des destinataires, qui crée un export dans
   Brevo : cela demanderait votre accord.
2. **Cohortes Achats-acte par semaine**. Comptage, à chaque relevé, des contacts par
   valeur `Achats-acte-Sxx-AAAA` et par statut (lead, abonné, cessé) : taille de chaque
   cohorte et part passée en abonnement, semaine après semaine.
3. **Liens avec Piano et Power BI**. Power BI lit directement les fichiers de
   `data/vues/` (connecteur Parquet). Une table de correspondance « sous-compte ↔ code
   titre » permettrait de joindre les exports Piano : abonnements vendus face aux leads
   recrutés, par marque.
4. **Export vers Notion**. Une page hebdomadaire générée après la collecte : résumé,
   alertes, lien vers le tableau de bord. Elle passerait par l'API Notion, avec une clé
   rangée elle aussi dans `.env`.
5. **Accélérer la collecte**. Ne relire que les contacts modifiés depuis le dernier
   relevé (`modifiedSince`), en gardant un état agrégé par sous-compte.
6. **Compter les automatisations** dans les envois et la pression.
