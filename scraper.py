"""scraper.py : scraper de prix pour books.toscrape.com (étape 1).

Ce fichier télécharge UNE page du site d'entraînement, en extrait les
livres (titre, prix, adresse) et affiche les cinq premiers.

ÉTHIQUE : books.toscrape.com est un site fait pour s'entraîner à scraper.
Ne pas réutiliser ce code tel quel sur un vrai site sans avoir lu ses
conditions d'utilisation et son fichier robots.txt.
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = "https://books.toscrape.com/"

def telecharger(url):
    """Télécharge une page et renvoie son HTML sous forme de texte.

    Paramètre : url, l'adresse de la page.
    Lève une exception si le serveur répond par une erreur (404, 500...).
    """
    # timeout : sans lui, un serveur muet ferait attendre le programme
    # indéfiniment. Ici, on abandonne après 10 secondes.
    reponse = requests.get(url, timeout=10)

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

if __name__ == "__main__":
      html = telecharger(URL)
      livres = extraire_livres(html, URL)
      print(f"{len(livres)} livres trouvés")
      for livre in livres[:5]:
          # On écrit "GBP" plutôt que "£" pour éviter tout souci d'affichage
          # dans le terminal.  
          print(f"{livre['prix']:.2f} GBP {livre['titre']}")