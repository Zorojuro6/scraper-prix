"""scraper.py : scraper de prix pour books.toscrape.com (étape 2).

Ce fichier télécharge UNE page du site d'entraînement, en extrait les
livres (titre, prix, adresse) et affiche les cinq premiers.

ÉTHIQUE : books.toscrape.com est un site fait pour s'entraîner à scraper.
Ne pas réutiliser ce code tel quel sur un vrai site sans avoir lu ses
conditions d'utilisation et son fichier robots.txt.
"""
import argparse
import csv
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = "https://books.toscrape.com/"

# Pause entre deux requêtes, en secondes. POLITESSE : on ne bombarde pas
# le serveur d'un site, même un site d'entraînement.
PAUSE_SECONDES = 1.0

# Dossier où on j'écrit les résultats (ignoré par Git, voir .gitignore).
DOSSIER_DONNEES = Path("donnees")

# Je me présente honnêtement au serveur. Sans cet en-tête, request envoie
# "python-requests/..." : ça marche, mais un site peut préférer savoir qui passe.
EN_TETES = {"User-Agent": "scraper-prix (projet d'apprentissage)"}

def telecharger(url):
    """Télécharge une page et renvoie son HTML sous forme de texte.

    Paramètre : url, l'adresse de la page.
    Lève une exception si le serveur répond par une erreur (404, 500...).
    """
    # timeout : sans lui, un serveur muet ferait attendre le programme
    # indéfiniment. Ici, on abandonne après 10 secondes.
    reponse = requests.get(url, timeout=10, headers=EN_TETES)

     # requests ne signale PAS les erreurs HTTP tout seul (comme fetch en
     # JavaScript). Cette méthode lève une exception si le code est 4xx/5xx.
    reponse.raise_for_status()

    # PIÈGE : ce site n'indique pas son encodage. Sans cette ligne, requests
    # devine mal et le symbole "£" devient "Â£", ce qui casse la conversion
    # du prix en nombre plus bas.
    reponse.encoding = "utf-8"
    return reponse.text

def extraire_livres(html, url_page):
     """Extrait les livres d'une page HTML.

     Paramètres :
        html : le texte HTML de la page.
        url_page : l'adresse de CETTE page, pour reconstruire les liens.
     Renvoie : une liste de dictionnaires {"titre", "prix", "url"}.
     """
     soupe = BeautifulSoup(html, "html.parser")
     livres = []

     # select() prend un sélecteur CSS, comme querySelectorAll en JavaScript.
     # Chaque livre est un <article> dont la classe est à TROUVER avec les
     # outils de développement du navigateur (clic droit sur un livre,
     # "Inspecter").
     for carte in soupe.select("article.product_pod"):
        lien = carte.select_one("h3 a")
        # Le titre complet est dans l'attribut "title" du lien : le texte
        # affiché est souvent tronqué avec "...".
        titre = lien["title"]

        prix_texte = carte.select_one("p.price_color").text # ex. "£51.77"
        prix = float(prix_texte.replace("£", ""))

        # PIÈGE : le lien est RELATIF ("catalogue/..."). urljoin le complète
        # à partir de l'adresse de la page où on l'a trouvé.
        url = urljoin(url_page, lien["href"])

        livres.append({"titre": titre, "prix": prix, "url": url})
     return livres 

def trouver_page_suivante(html, url_page):
    """Renvoie l'adresse de la page suivante, ou None s'il n'y en a pas.

    Paramètres :
        html : le HTML de la page actuelle.
        url_page : l'adresse de la page actuelle.
    """
    soupe = BeautifulSoup(html, "html.parser")
    # Le bouton "next" du bas de page est un lien dans un <li> dont la classe est à 
    # trouver avec l'inspecteur du navigateur (descends tout en bas de la page d'acceuil).
    lien = soupe.select_one("li.next a")
    if lien is None:
        # Dernière page : il n'y a plus de bouton "next".
        return None
        # PIÈGE : sur la page d'accueil le lien est "catalogue/page-2.html", et
        # sur la page 2 il est "page-3.html". Les deux sont RELATIFS à la page où
        # on les lit : urljoin avec l'adresse de la page ACTUELLE les complète
        # correctement dans les deux cas.
    return urljoin(url_page, lien["href"])

def scraper_tout(url_depart, max_pages=None):
    """Parcourt les pages une à une en suivant le bouton "suivant".

    Paramètres :
        url_depart : l'adresse de la première page.
        max_pages : nombre maximal de pages à lire (None = toutes).
    Renvoie : la liste de tous les livres trouvés.
    """
    livres = []
    url = url_depart
    numero = 0

    while url is not None:
        numero += 1
        print(f"Page {numero} : {url}")
        html = telecharger(url)
        page = extraire_livres(html, url)

        # SÉCURITÉ DU SCRAPER : une page vide veut dire que la structure du
        # site a changé (ou qu'on est bloqué). Mieux vaut s'arrêter avec un
        # message clair que d'enregistrer un fichier incomplet en silence.
        if not page:
            raise RuntimeError(f"Aucun livre trouvé sur {url} : la structure de la page a peut-être changé.")

        livres.extend(page)

        if max_pages is not None and numero >= max_pages:
            break

        url = trouver_page_suivante(html, url) 
        if url is not None:
            time.sleep(PAUSE_SECONDES)  # pause avant la requê suivante
    return livres

def ecrire_csv(livres, chemin):
    """Écrit la liste de livres dans un fichier CSV.

    Paramètres :
        livres : liste de dictionnaires {"titre", "prix", "url"}.
        chemin : un objet Path, l'emplacement du fichier.
    """
    # Crée le dossier s'il n'existe pas encore.
    chemin.parent.mkdir(exist_ok=True)

    # PIÈGE : newline="" est indispensable sous Windows. Sans lui, chaque
    # ligne du CSV est suivie d'une ligne vide en trop.
    # encoding="utf-8" garde les accents des titres.
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=["titre", "prix", "url"])
        ecrivain.writeheader() # première ligne : les noms de colonnes
        ecrivain.writerows(livres) # une ligne par livre  


if __name__ == "__main__":
      parser = argparse.ArgumentParser(description="Scrape les prix de books.toscrape.com.")
      parser.add_argument("--pages", type=int, default=None, help="nombre maximal de pages à lire (par défaut : toutes)")
      args = parser.parse_args()

      livres = scraper_tout(URL, max_pages=args.pages)
      chemin = DOSSIER_DONNEES / "livres.csv"
      ecrire_csv(livres, chemin)
      print(f"{len(livres)} livres enregistrés dans {chemin}")