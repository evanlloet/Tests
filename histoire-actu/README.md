# L'histoire d'Actu

Frise et carte interactives qui retracent l'histoire du groupe, des journaux de pays au réseau d'aujourd'hui.
Le plan éditorial, UX et de production est dans [PLAN.md](PLAN.md).

## Ouvrir

Double-cliquer sur `index.html` : la page fonctionne sans serveur ni installation.

## Modifier le contenu

Tout le texte, les dates, les lieux, les chiffres et les sources sont dans `data/chronologie.js`.

- Ajouter un lieu : une ligne dans `lieux` (ville, département, latitude, longitude, type, titres,
  année d'arrivée, chapitre où il apparaît, statut de vérification, sources).
- Ajouter un événement : une ligne dans `evenements` du chapitre concerné.
- Statuts : `source`, `a_verifier`, `a_completer`. Le bouton « Afficher les points à vérifier » de la page les montre.

La console du navigateur signale une source ou un chapitre inconnu.

## Régénérer la carte

```bash
curl -sSLo /tmp/departements.geojson https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson
```

```bash
node scripts/build-carte.mjs /tmp/departements.geojson
```
