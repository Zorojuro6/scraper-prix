Français | [English](README.md)

# Scraper avec alerte de prix

Programme Python en ligne de commande qui parcourt une librairie en ligne **d'entraînement**, enregistre le prix de chaque livre dans un fichier CSV, puis signale à chaque exécution les **baisses de prix** et les livres **sous un seuil**. Écrit avec `requests` et BeautifulSoup.

Le site visé est [books.toscrape.com](https://books.toscrape.com/), une fausse librairie créée pour s'entraîner au scraping (1 000 livres sur 50 pages). **Ce projet n'est pas conçu pour être utilisé tel quel sur un vrai site** : voir la section « Éthique et limites ».

## Fonctionnalités

- Parcours automatique des 50 pages en suivant le bouton « next », jusqu'à la dernière
- Extraction du titre, du prix et de l'adresse de chaque livre
- Une pause d'une seconde entre deux requêtes, un `User-Agent` qui indique la nature du programme, et un délai maximal par requête
- Écriture dans `donnees/livres.csv`, d'abord dans un fichier temporaire puis renommé : une interruption en cours d'écriture ne détruit pas l'historique
- Comparaison avec l'exécution précédente : signale les livres dont le prix a baissé
- Option `--seuil` : signale les livres dont le prix est inférieur ou égal à une valeur
- Option `--pages` pour tester sur quelques pages ; ces essais écrivent dans `livres_test.csv` et ne touchent jamais à l'historique complet
- Si une page ne contient aucun livre, le programme s'arrête avec un message clair, au lieu d'enregistrer un fichier incomplet
- Les lignes abîmées du CSV sont ignorées à la lecture
- 12 tests automatiques, sans accès à Internet

## Installation

Python 3 est nécessaire. Sous Windows (Git Bash) :

```
git clone https://github.com/Zorojuro6/scraper-prix.git
cd scraper-prix
py -m venv .venv
source .venv/Scripts/activate
py -m pip install -r requirements.txt
```

## Utilisation

```
py scraper.py                  # tout le site (environ une minute)
py scraper.py --seuil 15       # signale aussi les livres à 15 GBP ou moins
py scraper.py --pages 3        # essai sur trois pages, écrit livres_test.csv
```

La première exécution n'a pas d'historique : elle enregistre les prix sans comparaison. Les exécutions suivantes comparent les nouveaux prix avec le dernier fichier.

### Tester l'alerte de baisse

**Les prix de ce site ne changent jamais**, donc aucune baisse n'apparaît d'elle-même. Pour voir l'alerte, il faut modifier l'historique à la main :

1. `py scraper.py --pages 2`
2. Ouvrir `donnees/livres_test.csv` et augmenter le prix d'une ligne (par exemple `51.77` en `60.00`).
3. Relancer `py scraper.py --pages 2` : la baisse de `60.00` à `51.77` est signalée.

## Tests

```
py -m pytest
```

Les tests travaillent sur du HTML fabriqué à la main qui imite le site : ils vérifient le code, pas le site. Si le site change, ils restent verts, et seul le scraper réel échoue (avec le message d'erreur prévu).

## Structure

```
scraper-prix/
├── scraper.py        # téléchargement, extraction, CSV, alertes, ligne de commande
├── test_scraper.py   # tests pytest, sans réseau
├── requirements.txt  # requests, beautifulsoup4, pytest
└── donnees/          # CSV écrits par le programme (ignorés par Git)
```

## Éthique et limites

- **Site d'entraînement uniquement.** Le site visé est fait pour être scrapé. Avant de scraper un vrai site, il faut lire ses conditions d'utilisation et son fichier `robots.txt`, chercher d'abord une API officielle, espacer les requêtes, s'identifier honnêtement, et ne collecter aucune donnée personnelle.
- **Un scraper est fragile.** Il dépend des classes HTML du site (`product_pod`, `next`, `price_color`). Si elles changent, le programme ne trouve plus rien. Il s'arrête alors avec un message, mais il faut modifier le code.
- Les prix du site d'entraînement sont **attribués au hasard** et ne varient pas : l'alerte ne peut être vue qu'en modifiant l'historique à la main.
- Pas d'exécution automatique : le programme se lance à la main. Rien ne l'exécute tous les jours.
- Les alertes s'affichent dans le terminal seulement, sans e-mail ni notification.
- Les tests ne couvrent pas le téléchargement réel ni le parcours des pages (`telecharger` et `scraper_tout`), qui demandent un accès à Internet.
- Un livre est repéré par son adresse : s'il change d'adresse, il est considéré comme un nouveau livre.
- Testé uniquement sous Windows.

## Améliorations possibles

- Lancer le programme automatiquement chaque jour (planificateur de tâches)
- Envoyer l'alerte par e-mail
- Garder l'historique de tous les prix, et non seulement le dernier
- Tester le parcours des pages avec un faux serveur
