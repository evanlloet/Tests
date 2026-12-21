# L'histoire d'Actu : plan du dispositif

> Une frise qui devient une carte. Au fil du récit, la France s'allume titre après titre, les points se relient en 2017. À la fin, le réseau pulse : 400 journalistes, une centaine de rédactions, un maillage national, un travail en réseau et non centralisé.

Prototype livré : [`index.html`](index.html) (ouvrir dans un navigateur, aucune installation). Données : [`data/chronologie.js`](data/chronologie.js).

---

## 1. Intention

**Message à retenir :** Actu n'est pas un média central entouré de correspondants. C'est un réseau de rédactions locales qui travaillent ensemble. Sa force vient de ce maillage, plus que de sa taille.

**Objectifs**

1. Faire comprendre en deux minutes d'où vient Actu : des journaux de pays, Publihebdos (1999), actu.fr (2017), Groupe actu (2024).
2. Faire sentir la richesse du réseau aujourd'hui : 400 journalistes, plus de 1 200 correspondants, une centaine de rédactions, 95 journaux.
3. Montrer, par contraste, ce qu'est un réseau non centralisé.

**Publics et usages**

| Public | Ce qu'il doit retenir | Où le croiser |
|---|---|---|
| Lecteurs d'actu.fr | « Derrière ma page locale, il y a une vraie rédaction près de chez moi. » | Page « Qui sommes-nous », bas d'articles, campagne « L'info qui vient de près » |
| Annonceurs, partenaires, institutions | Couverture nationale **et** ancrage local | Kit média, salons, rendez-vous commerciaux |
| Candidats, écoles de journalisme | Un réseau où l'on fait du terrain, partout en France | Page carrières, forums écoles |
| Équipes internes | Fierté, sentiment d'appartenance | Intégration des nouveaux, séminaires |

---

## 2. Le concept

Un récit en défilement (*scrollytelling*) en deux colonnes. À gauche, le texte avance chapitre par chapitre. À droite, une carte de France reste fixe et réagit :

- **Avant 2017**, les titres apparaissent comme des points **isolés** : chacun son journal, chacun son site.
- **En 2017**, actu.fr les réunit : des **traits** relient chaque rédaction à ses voisines.
- **Aujourd'hui**, le réseau entier s'affiche et des **impulsions** circulent dans tous les sens, comme des informations qui passent d'une rédaction à l'autre.
- Un bouton **« Modèle centralisé »** redessine la même carte en étoile autour d'un siège fictif à Paris. Le contraste fait passer le message « non centralisé » sans long discours.

Le premier écran montre déjà le réseau final (le « teaser »), puis le récit repart de zéro.

---

## 3. Structure narrative

| # | Frise | Titre du chapitre | Ce qu'on raconte | Ce que fait la carte | Jauge |
|---|---|---|---|---|---|
| 0 | Début | L'histoire d'Actu | Chapeau : des journaux de pays au réseau d'aujourd'hui | Réseau complet en mouvement (teaser) | ≈ 100 rédactions |
| 1 | Avant 1999 | Le temps des journaux de pays | L'hebdo local, l'orbite d'Ouest-France ; 1990, La Presse de la Manche | Zone historique d'Ouest-France hachurée, Cherbourg | — |
| 2 | 1999 | Publihebdos voit le jour | Ouest-France regroupe ses hebdos régionaux | Zone hachurée | — |
| 3 | 2001-07 | L'Ouest se structure | Méaulle (2001), Socpresse Ouest (2005), 14 hebdos Hersant (2007) | Normandie, Yvelines, Val-d'Oise, Vendée s'allument | — |
| 4 | 2009-13 | La vague des indépendants | L'Informateur, 60e hebdo (2009) ; gratuits du Havre et de Caen (2010) ; Le Républicain (2012) | Eu, Le Havre, Caen, Sud-Gironde, Lot-et-Garonne | 60 hebdos |
| 5 | 2014-16 | Cap au sud, cap à l'est | SEPR (2014), Côté Toulouse (2015), La Presse de la Manche (2016) | Toulouse, Jura, Lille | ≈ 80 hebdos |
| 6 | 2017 | actu.fr relie tout le monde | Naissance d'actu.fr ; 6,8 M de visiteurs uniques (août 2018) | **Les points se relient** | 1 plateforme |
| 7 | 2018-22 | Les grandes villes | Rédactions 100 % web : Strasbourg, Bordeaux, Lyon, Marseille, Nice… Montpellier (2019) | 11 métropoles en losanges | 50 M visites/mois |
| 8 | 2023-24 | Publihebdos devient Groupe actu | 100 M de visites ; 847 salariés dont 400 journalistes ; changement de nom et raison d'être | Réseau consolidé | 94 journaux |
| 9 | 2025-26 | Le réseau s'élargit et se raconte | Redon et Ploërmel ; première campagne « L'info qui vient de près » | Deux points bretons | 95 journaux |
| 10 | Aujourd'hui | Un réseau, pas une pyramide | 400 journalistes, 1 200 correspondants, ~100 rédactions qui partagent | Réseau complet + bascule centralisé / réseau + fiches | 400 journalistes |

Après le récit, trois bandes : **Le réseau en chiffres** (5 chiffres sourcés et barres d'audience 2019-2026), **Explorer le réseau** (recherche et tableau des lieux, bouton « Voir sur la carte ») et **Méthode et sources**.

---

## 4. Expérience utilisateur

**Trois façons d'avancer :** défiler, cliquer une période sur la frise, ou lancer la **lecture automatique** (un chapitre toutes les 6,5 s, utile aussi en mode borne sur un salon).

**Ordinateur :** texte à gauche (5/12), carte collante à droite (7/12) avec la période en très grand, la jauge, la légende des formes et la frise en bas.

**Téléphone :** la carte reste collée en haut (58 % de l'écran), le récit défile dessous. Symboles et étiquettes s'adaptent à la taille de la carte. Testé à 390 px de large, sans défilement horizontal.

**Au dernier chapitre :**
- bascule « Réseau Actu / Modèle centralisé » ;
- clic ou touche Entrée sur un point : fiche avec ville, titres, type, date d'arrivée dans le groupe et sources ;
- lien vers la liste complète des lieux.

**Mode relecture :** l'interrupteur « Points à vérifier », en haut du récit, colore chaque information (sourcé, à vérifier, à compléter) et entoure en pointillés les lieux incertains sur la carte. C'est l'outil de travail de la phase de validation.

---

## 5. Design

- **Couleurs :** un bleu franc en aplat pour la carte et la bande de chiffres ; du blanc pour le texte ; un rouge vermillon réservé à ce qui arrive dans le chapitre en cours et aux impulsions du réseau. Thème sombre automatique.
- **Typographie :** Archivo (titres, chiffres, interface), Source Serif 4 (texte de récit), avec polices système en secours.
- **Formes :** les types de titres se distinguent par la forme, pas seulement par la couleur : rond plein (hebdo payant), rond creux (gratuit), carré (quotidien), losange (rédaction web).
- **Mouvement :** apparition en fondu, anneau sur les nouveaux points, impulsions le long des liens. Tout s'arrête si le système demande de réduire les animations.

À l'intégration, la charte d'Actu (logo, bleu exact, polices maison) remplace ces choix.

---

## 6. Architecture technique

```
histoire-actu/
├── index.html              structure de la page
├── style.css               mise en forme (clair / sombre, ordinateur / téléphone)
├── app.js                  moteur : récit, carte, frise, fiches, recherche
├── data/chronologie.js     TOUT le contenu éditorial : chapitres, lieux, chiffres, sources
├── data/carte-france.js    contours des 96 départements, déjà projetés (généré)
└── scripts/build-carte.mjs régénère la carte depuis les contours IGN
```

- **Sans dépendance :** ni framework, ni bibliothèque, ni tuiles de carte. Environ 160 Ko au total, dont 89 Ko pour la carte. Fonctionne hors connexion (seules les polices viennent de Google Fonts, avec repli).
- **Contenu séparé du code :** un journaliste modifie `data/chronologie.js` sans toucher au reste. La console du navigateur signale un lieu rattaché à un chapitre inexistant ou une source inconnue.
- **Carte :** contours IGN Admin Express simplifiés (Douglas-Peucker, ~1 km) et projetés une fois pour toutes en SVG. Les villes sont placées avec la même projection, à partir de leur latitude et longitude.
- **Maillage :** pour les lieux visibles, chaque rédaction est reliée à ses trois plus proches voisines, plus un arbre couvrant minimal qui garantit que tout le réseau est connecté. Le dessin traduit le principe « je travaille avec mes voisins ».
- **Intégration :** la page s'intègre telle quelle dans un `iframe` du CMS ou s'héberge en page statique (`actu.fr/histoire`, par exemple).

---

## 7. Accessibilité et performance

- Tout le contenu est dans le texte : la carte illustre, elle n'est jamais la seule source d'information.
- Frise, bascule et points de la carte accessibles au clavier (Tab, Entrée, flèches, Échap ferme la fiche).
- Libellés ARIA sur la carte, mis à jour à chaque chapitre ; contrastes texte/fond élevés ; cibles tactiles de 44 px.
- Animations coupées avec `prefers-reduced-motion` ; impulsions en pause quand la carte sort de l'écran.
- Le tableau des lieux s'empile proprement sur téléphone.

---

## 8. À vérifier avant publication

Le prototype est construit à partir de sources publiques (presse professionnelle, Wikipédia, communiqués). **La rédaction doit le valider avec ses archives internes.**

**Points divergents ou à source unique (9 événements)**
- [ ] Date de naissance d'actu.fr : 7 février 2017 ou avril 2017 ?
- [ ] Année de l'opération SEPR : 2014 (ou « 2014-2016 » selon une source) ?
- [ ] Rachat Méaulle (2001) : 19 titres ou « une vingtaine » ?
- [ ] Date effective de l'offre payante annoncée en 2018.
- [ ] Changement de nom : 7 ou 11 novembre 2024 ?
- [ ] Date d'intégration des Infos (Redon) et du Ploërmelais.
- [ ] Dates d'ouverture des rédactions web, ville par ville (Strasbourg, Bordeaux, Lyon, Saint-Étienne, Grenoble, Marseille, Nice, Nîmes, Metz, Nancy…).
- [ ] « Plus de 1 200 correspondants » : une seule source, à confirmer en interne.
- [ ] À compléter : le plus ancien titre du réseau et sa date de fondation (belle accroche pour le chapitre 1).

**Lieux (22 sur 57 à confirmer)**
- [ ] Villes de siège à confirmer : Flers, Lisieux (Le Pays d'Auge), Bernay, Lamballe, Château-du-Loir, Marmande, Langon, Cahors.
- [ ] La Croix du Nord (Lille) et La Voix du Jura (Lons-le-Saunier) sont-elles toujours dans le groupe ?
- [ ] Rédactions web à confirmer : Bordeaux, Nîmes, Strasbourg, Metz, Nancy, Lyon, Saint-Étienne, Grenoble, Marseille, Nice.

**Compléter le réseau**
- [ ] Le prototype place 57 lieux sur une centaine de rédactions. Il faut l'export interne complet : nom de la rédaction, ville, département, titres, type, **année d'arrivée dans le groupe**, nombre de journalistes.
- [ ] 31 lieux n'ont pas de date d'arrivée sourcée : ils n'apparaissent qu'au chapitre final. Avec les dates, ils s'allumeront au bon chapitre.

---

## 9. Production

| Étape | Contenu | Qui |
|---|---|---|
| 1. Validation | Relire chaque chapitre en mode relecture, cocher la liste ci-dessus, trancher les divergences | Rédaction en chef, direction de la communication, archives |
| 2. Données | Remplir `data/chronologie.js` avec la liste complète des rédactions et leurs dates | Secrétariat de rédaction, avec un export RH ou CMS |
| 3. Enrichissement | Une ou deux unes historiques par chapitre, photos d'équipes, une citation de journaliste par grande période | Iconographie, rédactions locales |
| 4. Charte | Logo, bleu exact, polices maison, mentions légales | Studio graphique |
| 5. Intégration | Hébergement, `iframe` ou page dédiée, balises de mesure | Équipe web |
| 6. Recette | Test sur téléphones et navigateurs, lecteur d'écran, relecture finale | Équipe web, correcteurs |
| 7. Lancement | Publication et déclinaisons (ci-dessous) | Communication, réseaux sociaux |

---

## 10. Déclinaisons

- **Vidéo verticale de 30 s** pour les réseaux sociaux : capture d'écran de la lecture automatique, de la France vide au réseau qui pulse, avec le chiffre « 400 journalistes » en clôture.
- **Carrousel de 6 visuels** : une période par visuel, la carte en fond.
- **Double page imprimée** dans les 95 journaux : la carte finale avec la liste des titres, « votre journal fait partie de ce réseau ».
- **Borne sur les salons** : mode lecture automatique sur écran tactile.
- **Intégration des nouveaux salariés** : le dispositif sert de présentation du groupe.
- **Page « Qui sommes-nous »** durable, bien référencée sur « histoire actu.fr », « Publihebdos », « Groupe actu ».

---

## 11. Mesure

| Indicateur | Événement à mesurer |
|---|---|
| Taux de complétion | Chapitre « Aujourd'hui » atteint |
| Engagement | Lecture automatique lancée, clics sur la frise |
| Compréhension du message | Bascule vers « Modèle centralisé » |
| Exploration | Fiches ouvertes, recherches dans la liste, « Voir sur la carte » |
| Diffusion | Partages, trafic entrant depuis la campagne et les réseaux sociaux |

---

## 12. Pistes pour une V2

- **Une fiche par rédaction** avec photo d'équipe, nombre de journalistes et lien vers sa page locale actu.fr.
- **« Une info qui voyage » :** suivre sur la carte un vrai article repris d'une rédaction à l'autre puis au niveau national, pour incarner le travail en réseau.
- **Curseur année par année**, une fois toutes les dates d'arrivée connues.
- **Archives sonores ou vidéo :** anciens rédacteurs en chef qui racontent leur journal.

---

## Sources

Les sources sont listées dans `data/chronologie.js` et affichées en bas de la page. Principales :

- [Wikipédia : Groupe actu](https://fr.wikipedia.org/wiki/Groupe_actu) et [Publihebdos (en)](https://en.wikipedia.org/wiki/Publihebdos)
- [CB News : Ouest-France rachète les hebdomadaires de la SEPR](https://www.cbnews.fr/node/35542)
- [Le Journal des Entreprises : Publihebdos rachète L'Informateur d'Eu](https://www.lejournaldesentreprises.com/article/publihebdos-le-groupe-de-presse-locale-rachete-linformateur-deu-64892)
- [CB News : un hebdo gratuit pour la métropole toulousaine](https://www.cbnews.fr/node/10631)
- [CB News : Actu.fr s'installe à Montpellier](https://www.cbnews.fr/digital/actufr-s-installe-montpellier-42945)
- [La Revue des médias (INA) : Actu.fr, le national à l'aune de l'hyperlocal](https://larevuedesmedias.ina.fr/actu-internet-presse-locale-regions-france-publihebdos)
- [The Media Leader : Publihebdos devient Groupe actu](https://fr.themedialeader.com/publihebdos-devient-groupe-actu/)
- [The Media Leader : le Groupe actu intègre les Infos de Redon et de Ploërmel](https://fr.themedialeader.com/bretagne-le-groupe-actu-integre-les-infos-de-redon-et-de-ploermel/)
- [The Media Leader : actu.fr lance sa première campagne de communication](https://fr.themedialeader.com/actu-fr-lance-sa-premiere-campagne-de-communication/)

Contours des départements : IGN Admin Express (Licence Ouverte), via [france-geojson](https://github.com/gregoiredavid/france-geojson).
