# WoWs Deck

> 🤖 **This project was generated with AI.** / **Ce projet a été généré avec l'IA.**

[English](#english) · [Français](#français)

## English

Shows the live status of your World of Warships ship's consumables on a Stream Deck (ready, active, reloading, charges) and lets you activate them from the keys.

Personal project, not affiliated with Wargaming or Elgato.

### Contents

- `plugin/fr.sixtienn.wows-deck.sdPlugin/`: the Stream Deck plugin.
- `mod/PnFMods/WoWs Deck/Main.py`: the game mod, which the plugin needs.
- `outils/`: the Python scripts that create the animations (fire, water, flash) and the app icon.

### How it works

1. During a battle, the mod reads the consumables and writes `etat.json`.
2. The plugin reads `etat.json` and draws the keys.
3. One press sends a single keystroke to the game: R, T, Y, U or I, depending on the consumable's slot. Nothing is automated.

### Installation (Windows 10 or later, Stream Deck 7.1 or later)

> **Did you download the mod from Modhub?** Close the game and Stream Deck, then go straight to step 3.

1. Close the game and Stream Deck.
2. Copy `mod/PnFMods` into `World of Warships\bin\<number>\res_mods\`, using the highest number.
3. Copy `plugin/fr.sixtienn.wows-deck.sdPlugin` into `%appdata%\Elgato\StreamDeck\Plugins\`.
4. Open `plugin.mjs` in the plugin folder with a text editor. `STATE_FILE` must point to the `etat.json` file in the game files. Replace `<number>` with the same number as in step 2, adapt the start of the path if your game is installed elsewhere, and keep the forward slashes `/`:

   ```js
   const STATE_FILE = "C:/Program Files (x86)/Steam/steamapps/common/World of Warships/bin/<number>/res_mods/PnFMods/WoWs Deck/etat.json";
   ```

5. Start Stream Deck, then the game.

> ⚠️ **After every game update**, the number of the `bin` folder changes. Install the mod again in the new folder, put the new number in the `STATE_FILE` path too (step 4), then restart Stream Deck. Otherwise the keys no longer follow the game.

### Rights

The consumable icons come from World of Warships and belong to Wargaming. They are not free to reuse.

---

## Français

Affiche en direct l'état des consommables de votre navire World of Warships sur un Stream Deck (prêt, actif, recharge, charges) et permet de les activer depuis les touches.

Projet personnel, sans lien avec Wargaming ni Elgato.

### Contenu

- `plugin/fr.sixtienn.wows-deck.sdPlugin/` : le plugin Stream Deck.
- `mod/PnFMods/WoWs Deck/Main.py` : le mod du jeu, dont le plugin a besoin.
- `outils/` : les scripts Python qui créent les animations (feu, eau, éclat) et l'icône de l'app.

### Fonctionnement

1. Le mod lit les consommables pendant le combat et écrit `etat.json`.
2. Le plugin lit `etat.json` et dessine les touches.
3. Un appui envoie une seule frappe au jeu : R, T, Y, U ou I, selon l'emplacement du consommable. Il n'y a aucune automatisation.

### Installation (Windows 10 ou plus, Stream Deck 7.1 ou plus)

> **Vous avez téléchargé le mod via Modhub ?** Fermez le jeu et Stream Deck, puis allez directement à l'étape 3.

1. Fermez le jeu et Stream Deck.
2. Copiez `mod/PnFMods` dans `World of Warships\bin\<numéro>\res_mods\`, en prenant le numéro le plus grand.
3. Copiez `plugin/fr.sixtienn.wows-deck.sdPlugin` dans `%appdata%\Elgato\StreamDeck\Plugins\`.
4. Ouvrez `plugin.mjs`, dans le dossier du plugin, avec un éditeur de texte. `STATE_FILE` doit pointer vers le fichier `etat.json` dans les fichiers du jeu. Remplacez `<numéro>` par le même numéro qu'à l'étape 2, adaptez le début du chemin si votre jeu est installé ailleurs, et gardez les barres `/` :

   ```js
   const STATE_FILE = "C:/Program Files (x86)/Steam/steamapps/common/World of Warships/bin/<numéro>/res_mods/PnFMods/WoWs Deck/etat.json";
   ```

5. Lancez Stream Deck, puis le jeu.

> ⚠️ **Après chaque mise à jour du jeu**, le numéro du dossier `bin` change. Réinstallez le mod dans le nouveau dossier, mettez aussi le nouveau numéro dans le chemin de `STATE_FILE` (étape 4), puis relancez Stream Deck. Sinon, les touches ne suivent plus le jeu.

### Droits

Les icônes des consommables viennent de World of Warships et appartiennent à Wargaming. Elles ne sont pas libres de droits.
