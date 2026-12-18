/*
 * L'histoire d'Actu : toutes les données éditoriales du dispositif.
 * La page (app.js) ne contient aucun texte d'histoire : tout se modifie ici.
 *
 * verif : "source" (au moins une source citée), "a_verifier" (source unique,
 * contradictoire ou ville déduite), "a_completer" (manque une donnée).
 * Le bouton « Relecture » de la page affiche ces statuts.
 */
window.ACTU_DATA = {
  sources: {
    wikiFr: { titre: "Wikipédia : Groupe actu", url: "https://fr.wikipedia.org/wiki/Groupe_actu" },
    wikiEn: { titre: "Wikipedia (en) : Publihebdos", url: "https://en.wikipedia.org/wiki/Publihebdos" },
    wikiPdm: { titre: "Wikipedia (en) : La Presse de la Manche", url: "https://en.wikipedia.org/wiki/La_Presse_de_la_Manche" },
    cairn: { titre: "Le Temps des médias (2005) : la presse régionale en Île-de-France", url: "https://cairn.info/revue-le-temps-des-medias-2005-2-page-177.htm" },
    everybody: { titre: "EverybodyWiki : Groupe actu", url: "https://en.everybodywiki.com/Publihebdos" },
    jdeEu: { titre: "Le Journal des Entreprises : Publihebdos rachète L'Informateur d'Eu", url: "https://www.lejournaldesentreprises.com/article/publihebdos-le-groupe-de-presse-locale-rachete-linformateur-deu-64892" },
    fusacq: { titre: "Fusacq : Le Républicain rejoint Publihebdos", url: "https://www.fusacq.com/buzz/le-republicain-rejoint-le-groupe-publihebdos-a88187_fr_" },
    cbSepr: { titre: "CB News : Ouest-France rachète les hebdomadaires de la SEPR", url: "https://www.cbnews.fr/node/35542" },
    graphiline: { titre: "Graphiline : Ouest-France s'étend au sud", url: "https://www.graphiline.com/article/19014/Ouest-France-rachete-les-hebdos-de-la-SEPR" },
    cbToulouse: { titre: "CB News : un hebdo gratuit pour la métropole toulousaine", url: "https://www.cbnews.fr/node/10631" },
    ladnToulouse: { titre: "L'ADN : Publihebdos lance Côté Toulouse", url: "https://www.ladn.eu/media-mutants/reseaux-sociaux/publihebdos-lance-cote-toulouse/" },
    ladnHavre: { titre: "L'ADN : Sipa Ouest-France lance Le Havre Infos", url: "https://www.ladn.eu/media-mutants/reseaux-sociaux/sipa-ouest-france-lance-le-havre-infos/" },
    muckrack: { titre: "Présentation d'actu.fr (Muck Rack)", url: "https://muckrack.com/media-outlet/actu-1" },
    jdn: { titre: "JDN : Francis Gaunand, « un paywall pour du premium sur Actu.fr »", url: "https://www.journaldunet.com/publishers/1417348-francis-gaunand-publihebdos-invite-de-media-mercredi-a-12h30/" },
    cbMontpellier: { titre: "CB News : Actu.fr s'installe à Montpellier", url: "https://www.cbnews.fr/digital/actufr-s-installe-montpellier-42945" },
    ina: { titre: "La Revue des médias (INA) : Actu.fr, le national à l'aune de l'hyperlocal", url: "https://larevuedesmedias.ina.fr/actu-internet-presse-locale-regions-france-publihebdos" },
    rue89: { titre: "Rue89 Strasbourg : un nouveau média local se lance à Strasbourg", url: "https://www.rue89strasbourg.com/debut-actu-fr-strasbourg-160326" },
    nimes: { titre: "Club de la presse du Gard : Actu.fr lance un site dédié à Nîmes", url: "https://www.clubdelapresse30.fr/actu-fr-lance-un-site-dedie-a-nimes/" },
    lyon: { titre: "Club de la presse de Lyon : ils ont installé actu.fr à Lyon", url: "https://nouveau.clubpresse.com/articles/105884-talents-d-adherents-ils-ont-installe-actu-fr-a-lyon" },
    strategies: { titre: "Stratégies : comment Actu.fr est devenu la sixième audience du Web en France", url: "https://www.strategies.fr/actualites/medias/LQ5819848C/comment-actufr-est-devenu-la-sixieme-audience-du-web-en-france.html" },
    tml2024: { titre: "The Media Leader : Publihebdos devient Groupe actu", url: "https://fr.themedialeader.com/publihebdos-devient-groupe-actu/" },
    cb2024: { titre: "CB News : le groupe Publihebdos devient Groupe Actu", url: "https://www.cbnews.fr/node/88480" },
    tmlRedon: { titre: "The Media Leader : le Groupe actu intègre les Infos de Redon et de Ploërmel", url: "https://fr.themedialeader.com/bretagne-le-groupe-actu-integre-les-infos-de-redon-et-de-ploermel/" },
    tmlCampagne: { titre: "The Media Leader : actu.fr lance sa première campagne de communication", url: "https://fr.themedialeader.com/actu-fr-lance-sa-premiere-campagne-de-communication/" },
    cbCampagne: { titre: "CB News : une première campagne de notoriété pour Actu.fr", url: "https://www.cbnews.fr/medias/premiere-campagne-notoriete-actufr" },
    hebdoscom: { titre: "Hebdos Communication : hebdomadaires régionaux payants", url: "https://www.hebdoscom.com/nos-medias/hebdomadaires-regionaux-payants/" },
    groupe: { titre: "Groupe actu : le groupe", url: "https://www.groupe-actu.fr/groupe/" },
  },

  /* Zone de diffusion historique du quotidien Ouest-France (Bretagne, Normandie, Pays de la Loire). */
  zoneOuest: ["14", "22", "29", "35", "44", "49", "50", "53", "56", "61", "72", "85"],

  chapitres: [
    {
      id: "intro",
      rail: "Début",
      periode: "1999 → 2026",
      titre: "L'histoire d'Actu",
      chapeau:
        "Des journaux de pays, presque un par canton. Un groupe né en 1999 au sein d'Ouest-France. Un site commun en 2017. Aujourd'hui, une centaine de rédactions qui travaillent ensemble. Voici comment le réseau s'est tissé.",
      textes: [],
      evenements: [],
      jauge: { valeur: "≈ 100", texte: "rédactions aujourd'hui" },
      carte: "teaser",
    },
    {
      id: "avant",
      rail: "Avant 1999",
      periode: "Avant 1999",
      titre: "Le temps des journaux de pays",
      textes: [
        "Avant d'être un réseau, Actu, ce sont des hebdomadaires locaux. Ils racontent le conseil municipal, la foire, le club de foot et les naissances, sur un territoire que leurs lecteurs connaissent rue par rue.",
        "Dans l'Ouest, beaucoup de ces titres gravitent autour d'Ouest-France, dont la zone de diffusion couvre la Bretagne, la Normandie et les Pays de la Loire.",
      ],
      evenements: [
        { date: "1990", texte: "Ouest-France rachète La Presse de la Manche, quotidien de Cherbourg.", sources: ["wikiPdm"], verif: "source" },
        { date: "À compléter", texte: "Le plus ancien titre du réseau et son année de fondation.", sources: [], verif: "a_completer" },
      ],
      lieux: ["cherbourg"],
      departements: ["50"],
      zone: true,
      jauge: null,
    },
    {
      id: "1999",
      rail: "1999",
      periode: "1999",
      titre: "Publihebdos voit le jour",
      textes: [
        "Ouest-France crée Publihebdos pour regrouper ses hebdomadaires régionaux. Les journaux gardent leur nom et leur ville ; le groupe leur apporte une structure commune.",
      ],
      evenements: [
        { date: "1999", texte: "Création de Publihebdos, filiale du groupe Ouest-France (aujourd'hui SIPA Ouest-France), pour réunir ses titres de presse hebdomadaire régionale.", sources: ["wikiFr", "wikiEn"], verif: "source" },
      ],
      lieux: [],
      departements: [],
      zone: true,
      jauge: null,
    },
    {
      id: "2001",
      rail: "2001-07",
      periode: "2001 – 2007",
      titre: "L'Ouest se structure",
      textes: [
        "En six ans, trois opérations font de Publihebdos un acteur de premier plan de la presse locale, de la Normandie à la Vendée et jusqu'aux portes de Paris.",
      ],
      evenements: [
        { date: "2001", texte: "Rachat du groupe Méaulle : une vingtaine d'hebdomadaires normands (dix-neuf selon une autre source) et son imprimerie.", sources: ["wikiFr", "cairn"], verif: "a_verifier", note: "Nombre de titres : 19 ou « une vingtaine » selon la source." },
        { date: "2005", texte: "Toutes les nouvelles (Versailles) et La Gazette du Val-d'Oise (Pontoise) rejoignent le groupe, dans le cadre de l'opération Socpresse Ouest.", sources: ["wikiFr"], verif: "source" },
        { date: "2007", texte: "Reprise de quatorze hebdomadaires du groupe Hersant en Normandie et en Pays de la Loire, dont Les Nouvelles de Falaise et Le Courrier vendéen (Challans).", sources: ["wikiFr"], verif: "source" },
      ],
      lieux: ["versailles", "pontoise", "falaise", "challans"],
      departements: ["14", "27", "50", "61", "76", "78", "95", "85"],
      jauge: null,
    },
    {
      id: "2009",
      rail: "2009-13",
      periode: "2009 – 2013",
      titre: "La vague des indépendants",
      textes: [
        "Des familles d'éditeurs passent la main. Plutôt que de voir disparaître leur journal, elles le confient au groupe, qui multiplie les reprises d'hebdomadaires indépendants et lance ses premiers gratuits urbains.",
      ],
      evenements: [
        { date: "2009", texte: "L'Informateur, à Eu, cédé par la famille Royer, devient le 60e hebdomadaire du groupe. La même année, L'Écho-Le Régional (Val-d'Oise) le rejoint.", sources: ["jdeEu", "everybody"], verif: "source" },
        { date: "2010", texte: "Lancement de deux gratuits urbains : Le Havre infos et Côté Caen.", sources: ["wikiFr", "ladnHavre"], verif: "source" },
        { date: "Déc. 2012", texte: "Le Républicain (Lot-et-Garonne et Sud-Gironde) rejoint Publihebdos.", sources: ["fusacq", "wikiFr"], verif: "source" },
      ],
      lieux: ["eu", "lehavre", "caen", "marmande", "langon"],
      ajouts: { pontoise: "L'Écho-Le Régional" },
      departements: ["76", "95", "14", "47", "33"],
      jauge: { valeur: "60", texte: "hebdomadaires en 2009" },
    },
    {
      id: "2014",
      rail: "2014-16",
      periode: "2014 – 2016",
      titre: "Cap au sud, cap à l'est",
      textes: [
        "Le groupe sort du Grand Ouest. Une seule opération lui ouvre Toulouse, le Jura et le Nord ; il approche alors des 80 hebdomadaires, sur environ 250 en France.",
      ],
      evenements: [
        { date: "2014", texte: "Publihebdos prend 70 % de la SEPR (Société d'édition de presse régionale) : une douzaine d'hebdomadaires, dont La Voix du Midi, La Voix du Jura et La Croix du Nord.", sources: ["cbSepr", "graphiline", "wikiFr"], verif: "a_verifier", note: "Année donnée par une seule source ; une autre parle de « 2014-2016 »." },
        { date: "19 mars 2015", texte: "Côté Toulouse, gratuit pour la métropole toulousaine (45 000 exemplaires), précédé de quinze jours par son site.", sources: ["cbToulouse", "ladnToulouse"], verif: "source" },
        { date: "2016", texte: "La Presse de la Manche, quotidien de Cherbourg, est intégrée à Publihebdos.", sources: ["wikiPdm"], verif: "source" },
      ],
      lieux: ["toulouse", "lons", "lille"],
      departements: ["31", "39", "59", "50"],
      jauge: { valeur: "≈ 80", texte: "hebdomadaires en 2014" },
    },
    {
      id: "2017",
      rail: "2017",
      periode: "2017",
      titre: "actu.fr relie tout le monde",
      textes: [
        "Jusqu'ici, chaque titre avait son propre site. Le groupe les réunit sur une plateforme unique : actu.fr. Chaque rédaction garde sa page locale, mais tout le monde publie au même endroit.",
        "Sur la carte, les points cessent d'être isolés : une information publiée à Falaise peut désormais être lue à Toulouse.",
      ],
      evenements: [
        { date: "7 févr. 2017", texte: "Naissance d'actu.fr, qui rassemble un quotidien, des hebdomadaires, des gratuits et des sites d'information locaux.", sources: ["muckrack", "wikiEn"], verif: "a_verifier", note: "Une autre source parle d'un lancement en avril 2017." },
        { date: "2018", texte: "6,8 millions de visiteurs uniques en août. Le groupe annonce une offre premium payante pour la fin de l'année.", sources: ["jdn"], verif: "a_verifier", note: "Date effective de l'offre payante à confirmer." },
      ],
      lieux: [],
      departements: [],
      liens: true,
      jauge: { valeur: "1", texte: "plateforme commune" },
    },
    {
      id: "villes",
      rail: "2018-22",
      periode: "2018 – 2022",
      titre: "Les grandes villes",
      textes: [
        "actu.fr ne se contente plus des villes moyennes. Le site ouvre des rédactions 100 % web dans les métropoles, souvent là où le groupe n'avait aucun journal papier.",
      ],
      evenements: [
        { date: "Vers 2018", texte: "Premières rédactions web à Strasbourg et à Bordeaux, puis à Lyon, Saint-Étienne, Grenoble, Marseille et Nice.", sources: ["ina", "rue89", "lyon"], verif: "a_verifier", note: "Dates d'ouverture ville par ville à collecter en interne." },
        { date: "29 avril 2019", texte: "actu.fr s'installe à Montpellier en s'associant au site Métropolitain.", sources: ["cbMontpellier"], verif: "source" },
        { date: "2019", texte: "50 millions de visites par mois.", sources: ["wikiEn"], verif: "source" },
        { date: "Ensuite", texte: "Nîmes, Metz, Nancy… des rédactions dans une trentaine de grandes villes au total.", sources: ["nimes", "strategies"], verif: "a_verifier" },
      ],
      lieux: ["strasbourg", "bordeaux", "lyon", "saintetienne", "grenoble", "marseille", "nice", "montpellier", "nimes", "metz", "nancy"],
      departements: ["67", "33", "69", "42", "38", "13", "06", "34", "30", "57", "54"],
      liens: true,
      jauge: { valeur: "50 M", texte: "visites par mois en 2019" },
    },
    {
      id: "2023",
      rail: "2023-24",
      periode: "2023 – 2024",
      titre: "Publihebdos devient Groupe actu",
      textes: [
        "Le site a dépassé les journaux qui l'ont fait naître : en 2024, le groupe prend le nom de sa marque numérique et se dote d'une raison d'être.",
      ],
      citation: { texte: "Être à vos côtés pour vous informer et participer à la vie de nos territoires.", auteur: "Raison d'être du Groupe actu (2024)" },
      evenements: [
        { date: "2023", texte: "100 millions de visites par mois. 847 collaborateurs, dont 400 journalistes ; 92 millions d'euros de chiffre d'affaires.", sources: ["wikiEn", "tml2024"], verif: "source" },
        { date: "7 nov. 2024", texte: "Publihebdos devient Groupe actu : 94 journaux (78 hebdomadaires payants, 15 gratuits, 1 quotidien), 2 imprimeries, 1 régie publicitaire et 1 agence de presse.", sources: ["cb2024", "tml2024", "wikiEn"], verif: "a_verifier", note: "Wikipédia donne le 7 novembre, l'article de The Media Leader est daté du 11." },
      ],
      lieux: [],
      departements: [],
      liens: true,
      jauge: { valeur: "94", texte: "journaux en 2024" },
    },
    {
      id: "2025",
      rail: "2025-26",
      periode: "2025 – 2026",
      titre: "Le réseau s'élargit et se raconte",
      textes: [
        "Le maillage continue de se resserrer en Bretagne. Et, près de dix ans après sa création, actu.fr s'adresse pour la première fois au grand public dans une campagne.",
      ],
      evenements: [
        { date: "2025", texte: "Les Infos (pays de Redon) et Le Ploërmelais rejoignent le groupe, qui compte alors 95 journaux : 79 hebdomadaires payants, 15 gratuits et 1 quotidien.", sources: ["tmlRedon"], verif: "a_verifier", note: "Date exacte de l'intégration à confirmer." },
        { date: "14 sept. 2026", texte: "Première campagne de notoriété d'actu.fr, « L'info qui vient de près » : 120 millions de visites par mois, une centaine de rédactions, 400 journalistes et plus de 1 200 correspondants.", sources: ["tmlCampagne", "cbCampagne"], verif: "source" },
      ],
      lieux: ["redon", "ploermel"],
      departements: ["35", "56"],
      liens: true,
      jauge: { valeur: "95", texte: "journaux en 2025" },
    },
    {
      id: "aujourdhui",
      rail: "Aujourd'hui",
      periode: "Aujourd'hui",
      titre: "Un réseau, pas une pyramide",
      textes: [
        "400 journalistes, plus de 1 200 correspondants, une centaine de rédactions de Cherbourg à Nice. Aucune ne se contente de relayer un siège : chacune couvre son territoire, publie sur actu.fr et partage avec ses voisines.",
        "C'est ce maillage, plus que la taille, qui fait la force du réseau. Comparez avec un modèle centralisé, puis touchez un point pour découvrir la rédaction.",
      ],
      evenements: [],
      lieux: "*",
      departements: [],
      liens: true,
      final: true,
      jauge: { valeur: "400", texte: "journalistes" },
    },
  ],

  /*
   * Lieux affichés sur la carte. type : payant | gratuit | quotidien | web.
   * chapitre : id du chapitre où le point apparaît ; « aujourdhui » quand la date
   * d'arrivée dans le groupe n'est pas sourcée (le point n'apparaît qu'à la fin).
   * Ce prototype positionne une partie seulement des ~100 rédactions : à compléter.
   */
  lieux: [
    // Normandie
    { id: "cherbourg", ville: "Cherbourg-en-Cotentin", dep: "50", lat: 49.634, lon: -1.622, type: "quotidien", titres: ["La Presse de la Manche"], arrivee: "1990 (Ouest-France), 2016 (Publihebdos)", chapitre: "avant", verif: "source", sources: ["wikiPdm"] },
    { id: "falaise", ville: "Falaise", dep: "14", lat: 48.896, lon: -0.196, type: "payant", titres: ["Les Nouvelles de Falaise"], arrivee: "2007", chapitre: "2001", verif: "source", sources: ["wikiFr"] },
    { id: "eu", ville: "Eu", dep: "76", lat: 50.048, lon: 1.42, type: "payant", titres: ["L'Informateur"], arrivee: "2009", chapitre: "2009", verif: "source", sources: ["jdeEu", "everybody"] },
    { id: "lehavre", ville: "Le Havre", dep: "76", lat: 49.494, lon: 0.108, type: "gratuit", titres: ["Le Havre infos"], arrivee: "2010 (création)", chapitre: "2009", verif: "source", sources: ["wikiFr", "ladnHavre"] },
    { id: "caen", ville: "Caen", dep: "14", lat: 49.183, lon: -0.371, type: "gratuit", titres: ["Côté Caen"], arrivee: "2010 (création)", chapitre: "2009", verif: "source", sources: ["wikiFr"] },
    { id: "alencon", ville: "Alençon", dep: "61", lat: 48.431, lon: 0.093, type: "payant", titres: ["L'Orne hebdo"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "argentan", ville: "Argentan", dep: "61", lat: 48.745, lon: -0.02, type: "payant", titres: ["Le Journal de l'Orne"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "mortagne", ville: "Mortagne-au-Perche", dep: "61", lat: 48.52, lon: 0.547, type: "payant", titres: ["Le Perche"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "laigle", ville: "L'Aigle", dep: "61", lat: 48.765, lon: 0.628, type: "payant", titres: ["Le Réveil normand"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "flers", ville: "Flers", dep: "61", lat: 48.75, lon: -0.57, type: "payant", titres: ["L'Orne combattante"], arrivee: null, chapitre: "aujourdhui", verif: "a_verifier", sources: ["hebdoscom"], note: "Titre sourcé, ville à confirmer." },
    { id: "lisieux", ville: "Lisieux", dep: "14", lat: 49.147, lon: 0.227, type: "payant", titres: ["L'Éveil de Lisieux", "Le Pays d'Auge"], arrivee: null, chapitre: "aujourdhui", verif: "a_verifier", sources: ["hebdoscom"], note: "Titres sourcés, ville du Pays d'Auge à confirmer." },
    { id: "pontaudemer", ville: "Pont-Audemer", dep: "27", lat: 49.355, lon: 0.514, type: "payant", titres: ["L'Éveil de Pont-Audemer"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["hebdoscom"] },
    { id: "bernay", ville: "Bernay", dep: "27", lat: 49.089, lon: 0.598, type: "payant", titres: ["L'Éveil normand"], arrivee: null, chapitre: "aujourdhui", verif: "a_verifier", sources: ["hebdoscom"], note: "Titre sourcé, ville à confirmer." },
    { id: "evreux", ville: "Évreux", dep: "27", lat: 49.024, lon: 1.151, type: "payant", titres: ["La Dépêche d'Évreux"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["hebdoscom"] },
    { id: "vernon", ville: "Vernon", dep: "27", lat: 49.093, lon: 1.485, type: "payant", titres: ["Le Démocrate vernonnais"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["hebdoscom"] },
    { id: "elbeuf", ville: "Elbeuf", dep: "76", lat: 49.287, lon: 1.009, type: "payant", titres: ["Le Journal d'Elbeuf"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["hebdoscom"] },
    { id: "neufchatel", ville: "Neufchâtel-en-Bray", dep: "76", lat: 49.734, lon: 1.441, type: "payant", titres: ["Le Réveil de Neufchâtel"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["hebdoscom"] },
    // Hauts-de-France
    { id: "gamaches", ville: "Gamaches", dep: "80", lat: 49.986, lon: 1.556, type: "payant", titres: ["L'Éclaireur"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiEn"] },
    { id: "abbeville", ville: "Abbeville", dep: "80", lat: 50.105, lon: 1.833, type: "payant", titres: ["Le Journal d'Abbeville"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiEn"] },
    { id: "lille", ville: "Lille", dep: "59", lat: 50.629, lon: 3.057, type: "payant", titres: ["La Croix du Nord"], arrivee: "2014 (SEPR)", chapitre: "2014", verif: "a_verifier", sources: ["graphiline"], note: "Appartenance actuelle au groupe à confirmer." },
    // Île-de-France
    { id: "versailles", ville: "Versailles", dep: "78", lat: 48.805, lon: 2.12, type: "payant", titres: ["Toutes les nouvelles"], arrivee: "2005", chapitre: "2001", verif: "source", sources: ["wikiFr"] },
    { id: "pontoise", ville: "Pontoise", dep: "95", lat: 49.051, lon: 2.101, type: "payant", titres: ["La Gazette du Val-d'Oise", "L'Écho-Le Régional"], arrivee: "2005 et 2009", chapitre: "2001", verif: "source", sources: ["wikiFr", "everybody"] },
    { id: "mantes", ville: "Mantes-la-Jolie", dep: "78", lat: 48.991, lon: 1.717, type: "payant", titres: ["Le Courrier de Mantes"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "stgermain", ville: "Saint-Germain-en-Laye", dep: "78", lat: 48.899, lon: 2.094, type: "payant", titres: ["Le Courrier des Yvelines"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "melun", ville: "Melun", dep: "77", lat: 48.542, lon: 2.655, type: "payant", titres: ["La République de Seine-et-Marne"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "meaux", ville: "Meaux", dep: "77", lat: 48.96, lon: 2.879, type: "payant", titres: ["La Marne"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    // Bretagne
    { id: "fougeres", ville: "Fougères", dep: "35", lat: 48.352, lon: -1.199, type: "payant", titres: ["La Chronique républicaine"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "stmalo", ville: "Saint-Malo", dep: "35", lat: 48.649, lon: -2.026, type: "payant", titres: ["Le Pays malouin"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "loudeac", ville: "Loudéac", dep: "22", lat: 48.178, lon: -2.754, type: "payant", titres: ["Le Courrier indépendant"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "lamballe", ville: "Lamballe", dep: "22", lat: 48.469, lon: -2.517, type: "payant", titres: ["Le Penthièvre"], arrivee: null, chapitre: "aujourdhui", verif: "a_verifier", sources: ["hebdoscom"], note: "Titre sourcé, ville à confirmer." },
    { id: "brest", ville: "Brest", dep: "29", lat: 48.39, lon: -4.486, type: "gratuit", titres: ["Côté Brest"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "quimper", ville: "Quimper", dep: "29", lat: 47.996, lon: -4.102, type: "gratuit", titres: ["Côté Quimper"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "vannes", ville: "Vannes", dep: "56", lat: 47.658, lon: -2.761, type: "gratuit", titres: ["Côté Vannes"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "redon", ville: "Redon", dep: "35", lat: 47.652, lon: -2.084, type: "payant", titres: ["Les Infos (pays de Redon)"], arrivee: "2025", chapitre: "2025", verif: "a_verifier", sources: ["tmlRedon"], note: "Date d'intégration à confirmer." },
    { id: "ploermel", ville: "Ploërmel", dep: "56", lat: 47.932, lon: -2.398, type: "payant", titres: ["Le Ploërmelais"], arrivee: "2025", chapitre: "2025", verif: "a_verifier", sources: ["tmlRedon"], note: "Date d'intégration à confirmer." },
    // Pays de la Loire et Centre-Val de Loire
    { id: "challans", ville: "Challans", dep: "85", lat: 46.847, lon: -1.878, type: "payant", titres: ["Le Courrier vendéen"], arrivee: "2007", chapitre: "2001", verif: "source", sources: ["wikiFr"] },
    { id: "guerande", ville: "Guérande", dep: "44", lat: 47.328, lon: -2.429, type: "payant", titres: ["L'Écho de la Presqu'île"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "pornic", ville: "Pornic", dep: "44", lat: 47.115, lon: -2.104, type: "payant", titres: ["Le Courrier du pays de Retz"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "lafertebernard", ville: "La Ferté-Bernard", dep: "72", lat: 48.187, lon: 0.654, type: "payant", titres: ["L'Écho sarthois"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr"] },
    { id: "chateauduloir", ville: "Château-du-Loir", dep: "72", lat: 47.695, lon: 0.419, type: "payant", titres: ["Le Petit Courrier – L'Écho de la Vallée du Loir"], arrivee: null, chapitre: "aujourdhui", verif: "a_verifier", sources: ["wikiFr"], note: "Titre sourcé, ville à confirmer." },
    { id: "nogent", ville: "Nogent-le-Rotrou", dep: "28", lat: 48.322, lon: 0.822, type: "payant", titres: ["L'Action républicaine"], arrivee: null, chapitre: "aujourdhui", verif: "source", sources: ["wikiFr", "hebdoscom"] },
    // Sud-Ouest et Occitanie
    { id: "marmande", ville: "Marmande", dep: "47", lat: 44.5, lon: 0.165, type: "payant", titres: ["Le Républicain Lot-et-Garonne"], arrivee: "2012", chapitre: "2009", verif: "a_verifier", sources: ["fusacq"], note: "Titre et date sourcés, ville à confirmer." },
    { id: "langon", ville: "Langon", dep: "33", lat: 44.553, lon: -0.249, type: "payant", titres: ["Le Républicain Sud-Gironde"], arrivee: "2012", chapitre: "2009", verif: "a_verifier", sources: ["fusacq"], note: "Titre et date sourcés, ville à confirmer." },
    { id: "toulouse", ville: "Toulouse", dep: "31", lat: 43.605, lon: 1.444, type: "payant", titres: ["La Voix du Midi", "Côté Toulouse", "actu Toulouse"], arrivee: "2014 et 2015", chapitre: "2014", verif: "source", sources: ["cbSepr", "cbToulouse"] },
    { id: "cahors", ville: "Cahors", dep: "46", lat: 44.448, lon: 1.442, type: "payant", titres: ["La Vie quercynoise"], arrivee: null, chapitre: "aujourdhui", verif: "a_verifier", sources: ["wikiEn"], note: "Titre cité, ville du siège à confirmer." },
    { id: "bordeaux", ville: "Bordeaux", dep: "33", lat: 44.838, lon: -0.579, type: "web", titres: ["actu Bordeaux"], arrivee: "vers 2018", chapitre: "villes", verif: "a_verifier", sources: ["ina"] },
    { id: "montpellier", ville: "Montpellier", dep: "34", lat: 43.611, lon: 3.877, type: "web", titres: ["actu Montpellier"], arrivee: "2019", chapitre: "villes", verif: "source", sources: ["cbMontpellier"] },
    { id: "nimes", ville: "Nîmes", dep: "30", lat: 43.837, lon: 4.36, type: "web", titres: ["actu Nîmes"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["nimes"] },
    // Est et Sud-Est
    { id: "lons", ville: "Lons-le-Saunier", dep: "39", lat: 46.674, lon: 5.555, type: "payant", titres: ["La Voix du Jura"], arrivee: "2014 (SEPR)", chapitre: "2014", verif: "a_verifier", sources: ["cbSepr"], note: "Ville et appartenance actuelle au groupe à confirmer." },
    { id: "strasbourg", ville: "Strasbourg", dep: "67", lat: 48.573, lon: 7.752, type: "web", titres: ["actu Strasbourg"], arrivee: "vers 2018", chapitre: "villes", verif: "a_verifier", sources: ["rue89", "ina"] },
    { id: "metz", ville: "Metz", dep: "57", lat: 49.119, lon: 6.176, type: "web", titres: ["actu Metz"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["nimes"] },
    { id: "nancy", ville: "Nancy", dep: "54", lat: 48.692, lon: 6.184, type: "web", titres: ["actu Nancy"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["nimes"] },
    { id: "lyon", ville: "Lyon", dep: "69", lat: 45.764, lon: 4.836, type: "web", titres: ["actu Lyon"], arrivee: "vers 2019", chapitre: "villes", verif: "a_verifier", sources: ["ina", "lyon"] },
    { id: "saintetienne", ville: "Saint-Étienne", dep: "42", lat: 45.44, lon: 4.387, type: "web", titres: ["actu Saint-Étienne"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["ina"] },
    { id: "grenoble", ville: "Grenoble", dep: "38", lat: 45.189, lon: 5.725, type: "web", titres: ["actu Grenoble"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["ina"] },
    { id: "marseille", ville: "Marseille", dep: "13", lat: 43.297, lon: 5.37, type: "web", titres: ["actu Marseille"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["ina"] },
    { id: "nice", ville: "Nice", dep: "06", lat: 43.71, lon: 7.262, type: "web", titres: ["actu Nice"], arrivee: null, chapitre: "villes", verif: "a_verifier", sources: ["ina"] },
  ],

  /* Chiffres du réseau aujourd'hui (bandeau final). */
  chiffres: [
    { valeur: 400, prefixe: "", suffixe: "", libelle: "journalistes professionnels", source: "tmlCampagne", date: "sept. 2026" },
    { valeur: 1200, prefixe: "+ de ", suffixe: "", libelle: "correspondants sur le terrain", source: "tmlCampagne", date: "sept. 2026", note: "Source unique" },
    { valeur: 100, prefixe: "≈ ", suffixe: "", libelle: "rédactions qui travaillent ensemble", source: "tmlCampagne", date: "sept. 2026" },
    { valeur: 95, prefixe: "", suffixe: "", libelle: "journaux papier, dont 79 hebdos payants", source: "tmlRedon", date: "2025" },
    { valeur: 120, prefixe: "", suffixe: " M", libelle: "visites par mois sur actu.fr", source: "tmlCampagne", date: "sept. 2026" },
  ],

  /* Visites mensuelles d'actu.fr, en millions (même indicateur aux trois dates). */
  audience: [
    { annee: "2019", valeur: 50, source: "wikiEn" },
    { annee: "2023", valeur: 100, source: "wikiEn" },
    { annee: "2026", valeur: 120, source: "tmlCampagne" },
  ],
};
