"""test_scraper.py : tests automatiques du scraper, SANS accès à Internet.

Les tests travaillent sur du HTML fabriqué à la main, qui imite la structure
de books.toscrape.com. Ainsi, ils vérifient NOTRE code, pas le site : si le
site change, ces tests restent verts, et seul le scraper réel casse.

Lancer avec : py -m pytest
"""

import pytest

from scraper import (
    detecter_alertes,
    ecrire_csv,
    extraire_livres,
    lire_csv,
    trouver_page_suivante,
)


def page_html(livres, suivant=None):
    """Fabrique une petite page HTML imitant books.toscrape.com.

    Paramètres :
        livres : liste de tuples (titre, prix, lien relatif).
        suivant : lien relatif du bouton "next", ou None s'il n'y en a pas.
    """
    cartes = ""
    for titre, prix, href in livres:
        cartes += (
            '<article class="product_pod">'
            f'<h3><a href="{href}" title="{titre}">{titre[:8]}...</a></h3>'
            f'<div class="product_price"><p class="price_color">£{prix}</p></div>'
            "</article>"
        )
    navigation = ""
    if suivant is not None:
        navigation = f'<ul class="pager"><li class="next"><a href="{suivant}">next</a></li></ul>'
    return f"<html><body>{cartes}{navigation}</body></html>"


# ---------------------------------------------------------------------------
# extraire_livres
# ---------------------------------------------------------------------------

# parametrize lance LE MÊME test avec plusieurs jeux de données : c'est ainsi
# qu'on vérifie le piège des liens relatifs sur la page 1 ET sur la page 2.
@pytest.mark.parametrize(
    "url_page, href, attendu",
    [
        # Page d'accueil : le lien contient déjà "catalogue/".
        ("https://books.toscrape.com/", "catalogue/livre_1/index.html",
         "https://books.toscrape.com/catalogue/livre_1/index.html"),
        # Page 2 : le lien est relatif au DOSSIER "catalogue/".
        ("https://books.toscrape.com/catalogue/page-2.html", "livre_1/index.html",
         "https://books.toscrape.com/catalogue/livre_1/index.html"),
    ],
)
def test_extraire_livres_complete_le_lien(url_page, href, attendu):
    html = page_html([("Un livre", "12.50", href)])
    livres = extraire_livres(html, url_page)
    assert livres[0]["url"] == attendu


def test_extraire_livres_lit_titre_et_prix():
    html = page_html([("A Light in the Attic", "51.77", "x/index.html")])
    livre = extraire_livres(html, "https://books.toscrape.com/")[0]
    # Le titre vient de l'attribut "title", pas du texte tronqué avec "...".
    assert livre["titre"] == "A Light in the Attic"
    # Le prix est un NOMBRE, pas le texte "£51.77".
    assert livre["prix"] == 51.77


def test_extraire_livres_page_sans_livre_renvoie_liste_vide():
    # C'est la défaillance SILENCIEUSE d'un sélecteur périmé : c'est
    # scraper_tout() qui se charge d'en faire une erreur claire.
    assert extraire_livres("<html><body></body></html>", "https://books.toscrape.com/") == []


# ---------------------------------------------------------------------------
# trouver_page_suivante
# ---------------------------------------------------------------------------

def test_page_suivante_depuis_la_page_2():
    html = page_html([], suivant="page-3.html")
    suivante = trouver_page_suivante(html, "https://books.toscrape.com/catalogue/page-2.html")
    assert suivante == "https://books.toscrape.com/catalogue/page-3.html"


def test_derniere_page_renvoie_none():
    assert trouver_page_suivante(page_html([]), "https://books.toscrape.com/catalogue/page-50.html") is None


# ---------------------------------------------------------------------------
# detecter_alertes
# ---------------------------------------------------------------------------

def livre(url, prix):
    """Fabrique un dictionnaire livre minimal pour les tests."""
    return {"titre": f"Livre {url}", "prix": prix, "url": url}


def test_baisse_detectee_mais_pas_hausse_ni_nouveau_livre():
    precedent = {"a": 60.0, "b": 10.0}
    actuels = [
        livre("a", 51.0),   # a baissé : 60 -> 51
        livre("b", 12.0),   # b a AUGMENTÉ : ne doit pas être signalé
        livre("c", 5.0),    # c est NOUVEAU : rien à comparer
    ]
    baisses, _ = detecter_alertes(actuels, precedent)
    assert len(baisses) == 1
    assert baisses[0]["url"] == "a"
    assert baisses[0]["ancien"] == 60.0


def test_seuil_inclut_le_prix_egal():
    actuels = [livre("a", 15.0), livre("b", 15.01), livre("c", 3.0)]
    _, sous_seuil = detecter_alertes(actuels, {}, seuil=15.0)
    # "15 GBP ou moins" : 15.0 est inclus, 15.01 non.
    assert [l["url"] for l in sous_seuil] == ["a", "c"]


# ---------------------------------------------------------------------------
# lire_csv et ecrire_csv (avec un dossier temporaire fourni par pytest)
# ---------------------------------------------------------------------------

def test_aller_retour_csv(tmp_path):
    chemin = tmp_path / "livres.csv"
    ecrire_csv([livre("a", 10.5), livre("b", 20.0)], chemin)
    assert lire_csv(chemin) == {"a": 10.5, "b": 20.0}


def test_lire_csv_fichier_absent_renvoie_dictionnaire_vide(tmp_path):
    assert lire_csv(tmp_path / "nexiste_pas.csv") == {}


def test_lire_csv_ignore_les_lignes_abimees(tmp_path):
    chemin = tmp_path / "livres.csv"
    chemin.write_text("titre,prix,url\nBon,10.0,a\nMauvais,abc,b\n", encoding="utf-8")
    # La ligne au prix "abc" est ignorée au lieu de faire planter la lecture.
    assert lire_csv(chemin) == {"a": 10.0}


def test_ecrire_csv_ne_laisse_pas_de_fichier_temporaire(tmp_path):
    chemin = tmp_path / "livres.csv"
    ecrire_csv([livre("a", 1.0)], chemin)
    assert not (tmp_path / "livres.tmp").exists()