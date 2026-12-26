# WoWs Deck

Affiche en direct l'état des consommables de votre navire World of Warships sur un Stream Deck (prêt, actif, recharge, charges) et permet de les activer depuis les touches.

Projet personnel, sans lien avec Wargaming ni Elgato.

## Contenu

- `plugin/fr.perso.wows.sdPlugin/` : le plugin Stream Deck.
- `mod/PnFMods/StreamDeck/Main.py` : le mod du jeu, dont le plugin a besoin.
- `outils/` : les scripts Python qui créent les animations (feu, eau, éclat).

## Fonctionnement

1. Le mod lit les consommables pendant le combat et écrit `etat.json`.
2. Le plugin lit `etat.json` et dessine les touches.
3. Un appui envoie une seule frappe au jeu : R, T, Y, U ou I, selon l'emplacement du consommable. Il n'y a aucune automatisation.

## Installation (Windows 10 ou plus, Stream Deck 7.1 ou plus)

1. Fermez le jeu et Stream Deck.
2. Copiez `plugin/fr.perso.wows.sdPlugin` dans `%appdata%\Elgato\StreamDeck\Plugins\`.
3. Copiez `mod/PnFMods` dans `World of Warships\bin\<numéro>\res_mods\`, en prenant le numéro le plus récent.
4. Dans `plugin.mjs`, corrigez `STATE_FILE` pour qu'il pointe vers le `etat.json` de ce dossier.
5. Relancez Stream Deck, puis le jeu.

Le numéro du dossier `bin` change à chaque mise à jour du jeu : refaites alors les étapes 3 et 4.

## Droits

Les icônes des consommables viennent de World of Warships et appartiennent à Wargaming. Elles ne sont pas libres de droits.
