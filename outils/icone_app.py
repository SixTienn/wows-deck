# Dessine les icones de l'app Stream Deck : categorie (blanche, transparente) et plugin (couleur).
# Usage : python icone_app.py <dossier de sortie>      (demande Pillow)
import os, sys
from PIL import Image, ImageDraw

# dessin sur une grille de 28 x 28, agrandie 40 fois puis reduite
E = 40
COQUE = [(1.5, 16.5), (26.8, 15.3), (23.6, 21), (4.2, 21)]
FORMES = [
    [(10, 15.9), (10, 11), (12.2, 11), (12.2, 7.5), (15.4, 7.5), (15.4, 11), (17, 11), (17, 15.6)],  # chateau
    [(13.3, 7.5), (13.3, 3.2), (14.3, 3.2), (14.3, 7.5)],                                            # mat
    [(11, 3.2), (16.6, 3.2), (16.6, 4.6), (11, 4.6)],                                                # radar
    [(14.3, 5.8), (18.6, 5.8), (18.6, 6.7), (14.3, 6.7)],                                            # vergue
    [(18.3, 15.5), (18.3, 12.8), (21.4, 12.8), (21.4, 15.4)],                                        # tourelle avant
    [(21, 12.9), (25.6, 11.5), (25.9, 12.5), (21, 14.1)],
    [(5.2, 16), (5.2, 13.3), (8.4, 13.3), (8.4, 15.9)],                                              # tourelle arriere
    [(5.6, 13.4), (1.2, 12), (0.9, 13), (5.6, 14.6)],
]


def navire(dessin, x, y, k, couleur):
    for forme in [COQUE] + FORMES:
        dessin.polygon([(x + a * k, y + b * k) for a, b in forme], fill=couleur)


def touches(dessin, x, y, k, couleurs):
    # trois touches de Stream Deck sous le navire
    for i, couleur in enumerate(couleurs):
        g = 6.2 + i * 5.6
        dessin.rounded_rectangle([x + g * k, y + 22.6 * k, x + (g + 4.4) * k, y + 27 * k], 1.1 * k, fill=couleur)


sortie = sys.argv[1]
image = Image.new('RGBA', (28 * E, 28 * E), (255, 255, 255, 0))
d = ImageDraw.Draw(image)
navire(d, 0, 0, E, (255, 255, 255, 255))
touches(d, 0, 0, E, [(255, 255, 255, 255)] * 3)
for taille, nom in ((28, 'categorie.png'), (56, 'categorie@2x.png')):
    image.resize((taille, taille), Image.LANCZOS).save(os.path.join(sortie, nom))

T = 1536
image = Image.new('RGBA', (T, T), (16, 40, 66, 0))
d = ImageDraw.Draw(image)
d.rounded_rectangle([0, 0, T - 1, T - 1], 270, fill=(16, 40, 66, 255))
k = T * 0.76 / 28
navire(d, T * 0.12, T * 0.09, k, (255, 255, 255, 255))
touches(d, T * 0.12, T * 0.09, k, [(31, 138, 76, 255), (201, 151, 0, 255), (36, 99, 201, 255)])
for taille, nom in ((256, 'plugin.png'), (512, 'plugin@2x.png')):
    image.resize((taille, taille), Image.LANCZOS).save(os.path.join(sortie, nom))
