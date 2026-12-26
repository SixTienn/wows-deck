import { readFileSync } from "node:fs";
import { spawn } from "node:child_process";

// Touches des consommables dans le jeu, par emplacement sur le navire (codes physiques de R, T, Y, U, I)
const SCANCODES = [0x13, 0x14, 0x15, 0x16, 0x17];

// PowerShell reste ouvert et envoie une frappe par code reçu
const ps = spawn("powershell.exe", ["-NoProfile", "-NonInteractive", "-Command", `
Add-Type -Name K -Namespace W -MemberDefinition '[DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, uint f, System.UIntPtr e);'
while ($line = [Console]::In.ReadLine()) {
  $s = [byte]$line
  [W.K]::keybd_event(0, $s, 8, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 60
  [W.K]::keybd_event(0, $s, 10, [UIntPtr]::Zero)
}`], { stdio: ["pipe", "ignore", "ignore"], windowsHide: true });
ps.on("error", () => {});
ps.stdin.on("error", () => {});

// Vide = mode simulation. Sinon, chemin du JSON écrit par le mod, ex. "C:/temp/wows_etat.json"
const STATE_FILE = "C:/Program Files (x86)/Steam/steamapps/common/World of Warships/bin/13699633/res_mods/PnFMods/WoWs Deck/etat.json";

// Noms affichés, par numéro de type du jeu (1 ou 2 lignes)
const NOMS = {
  0: ["Contrôle", "avaries"],
  1: ["Avion", "reco"],
  2: ["Tir AA"],
  3: ["Boost", "moteur"],
  4: ["Recharge", "canons"],
  6: ["Fumée"],
  8: ["Réparation"],
  9: ["Chasseurs"],
  10: ["Hydro"],
  11: ["Recharge", "torpilles"],
  12: ["Radar"],
  20: ["Refroid.", "moteur"],
  21: ["Manœuvres", "évitement"],
  22: ["Chasseurs", "patrouille"],
  23: ["Réparation", "avions"],
  36: ["Hydrophone"],
  37: ["Gouvernails", "améliorés"],
  38: ["Batterie", "de réserve"],
  42: ["Surveill.", "sous-marine"],
  43: ["Rideau", "de fumée"],
  65: ["Armes aux.", "+ torpilles"],
};
// Une touche peut suivre plusieurs types, si un navire n'en a jamais qu'un seul à la fois
const AVIONS = [1, 9];         // avion de reconnaissance ou chasseurs
const ARMEMENT = [65, 2];      // armement auxiliaire et torpilles, qui remplace le tir AA défensif (2)
const GROUPES = { 1: AVIONS, 9: AVIONS, 65: ARMEMENT, 2: ARMEMENT };
const nom = (type) => NOMS[type] ?? [`Type ${type}`];

// Icône par défaut de chaque type : hors combat, ou si le mod ne donne pas celle du navire
const ICONE_DEFAUT = {
  0: "PCY009_CrashCrewPremium", 1: "PCY013_SpotterPremium", 2: "PCY087_AuxiliaryTorpedoArmamentBooster",
  3: "PCY015_SpeedBoosterPremium", 4: "PCY022_ArtilleryBoosterPremium", 6: "PCY014_SmokeGeneratorPremium",
  8: "PCY010_RegenCrewPremium", 9: "PCY012_FighterPremium", 10: "PCY016_SonarSearchPremium",
  11: "PCY018_TorpedoReloaderPremium", 12: "PCY020_RLSSearchPremium", 36: "PCY045_Hydrophone",
  37: "PCY046_FastDeepRudders", 38: "PCY047_SubmarineEnergyFreeze", 42: "PCY048_SubmarineLocator",
  65: "PCY087_AuxiliaryTorpedoArmamentBooster",
};
// Icônes de fond : icones/touches/<nom de l'icône dans le jeu>.png, lues une seule fois
const cache = {};
// "petites" : les mêmes en 66 px, plus légères, pendant les animations
function lireIcone(fichier, dossier) {
  if (!/^\w+$/.test(fichier ?? "")) return "";
  const chemin = `icones/${dossier}/${fichier}.png`;
  if (!(chemin in cache)) {
    try { cache[chemin] = readFileSync(new URL(chemin, import.meta.url), "base64"); }
    catch { cache[chemin] = ""; }
  }
  return cache[chemin];
}
const icone = (type, fichier, dossier) => lireIcone(fichier, dossier) || lireIcone(ICONE_DEFAUT[type], dossier);

// Fonds animés à l'échelle du Stream Deck entier (5 x 3 touches), découpés touche par touche.
// Chaque suite commence par l'arrivée du feu ou de l'eau ("debut" images), puis tourne en boucle.
const COLONNES = 5, LIGNES = 3;
const SUITES = {};
for (const nom of ["feu", "eau", "feu-deux", "eau-deux", "eclat"]) {
  try { SUITES[nom] = JSON.parse(readFileSync(new URL(`icones/fonds/${nom}.json`, import.meta.url), "utf8")); }
  catch { /* fichier absent : pas d'animation */ }
}
const OPACITE = 0.5;          // transparence du feu et de l'eau, de 0 (invisible) à 1
const PERIODE = 100;          // 10 images par seconde et par touche, le maximum conseillé par Elgato
let suite = null, image = 0;  // suite en cours et numéro d'image

// Passe à l'image suivante, ou change de suite quand le feu ou l'inondation commence ou s'arrête
let avant = "";
function avancer(feu, eau) {
  const effet = feu && eau ? "deux" : feu ? "feu" : eau ? "eau" : "";
  if (effet === avant) {
    if (!suite) return;
    image++;
    if (image >= suite.images.length) {
      // "eau-deux" n'a que l'arrivée du feu, la boucle est dans "feu-deux"
      if (suite === SUITES["eau-deux"]) suite = SUITES["feu-deux"];
      image = suite?.debut ?? 0;
    }
    return;
  }
  const retour = avant === "deux";   // l'un des deux s'arrête : l'autre continue sans refaire son arrivée
  suite = SUITES[effet === "deux" ? (avant === "eau" ? "eau-deux" : "feu-deux") : effet] ?? null;
  image = retour && suite ? suite.debut : 0;
  avant = effet;
}
const morceau = (k, images, i) => images?.[i]?.[Math.min(k.ligne, LIGNES - 1) * COLONNES + Math.min(k.slot, COLONNES - 1)] ?? "";

// Éclat blanc qui monte en une seconde quand la réparation ou le contrôle des avaries se termine
const REPARATIONS = [0, 8];   // contrôle des avaries, équipe de réparation
const PERIODE_ECLAT = 100;    // 10 images par seconde
let eclat = -1;               // numéro d'image, -1 = pas d'éclat
let actifs = new Set();       // réparations en cours d'utilisation au dernier passage
function surveiller(state) {
  const maintenant = new Set(state.filter((c) => c.status === "active" && REPARATIONS.includes(c.type)).map((c) => c.type));
  // le consommable doit encore être là : la fin du combat ne déclenche rien
  for (const type of actifs) if (!maintenant.has(type) && state.some((c) => c.type === type)) eclat = 0;
  actifs = maintenant;
}

const arg = (n) => process.argv[process.argv.indexOf(n) + 1];
const ws = new WebSocket(`ws://127.0.0.1:${arg("-port")}`);
const keys = new Map(); // context -> { types, slot, ligne, last } (types = null : touche par colonne)

// Emplacement du consommable d'une touche sur le navire actuel, -1 s'il n'y est pas
const place = (k, state) => !k ? -1 : !k.types ? k.slot : state.findIndex((c) => k.types.includes(c.type));

const sim = [
  { type: 0, work: 15, reload: 40, charges: 99 },
  { type: 6, work: 20, reload: 60, charges: 3 },
  { type: 10, work: 25, reload: 50, charges: 4 },
  { type: 3, work: 30, reload: 45, charges: 4 },
  { type: 9, work: 20, reload: 40, charges: 2 },
].map((c) => ({ ...c, status: "ready", end: 0, total: 0 }));

function simState() {
  const now = Date.now() / 1000;
  return sim.map((c) => {
    if (c.status !== "ready" && now >= c.end) {
      if (c.status === "active") Object.assign(c, { status: "cooldown", total: c.reload, end: now + c.reload });
      else c.status = "ready";
    }
    if (c.status === "ready" && c.charges === 0) c.status = "empty";
    return { ...c, remaining: Math.max(0, c.end - now) };
  });
}

let lastGood = [], feu = false, eau = false;
let demo = 0;   // démonstration hors combat : 1 = feu, 2 = eau, 3 = les deux
function readState() {
  if (!STATE_FILE) return simState();
  try {
    const etat = JSON.parse(readFileSync(STATE_FILE, "utf8"));
    lastGood = etat.consumables; feu = !!etat.fire; eau = !!etat.flood;
  }
  catch { /* fichier en cours d'écriture : on garde le dernier état */ }
  const now = Date.now() / 1000;
  return lastGood.map((c) => {
    const remaining = Math.max(0, c.end - now);
    // recharge terminée : la touche repasse à "prêt", ou à "vide" s'il ne reste aucune charge
    const fini = c.status === "ready" || (c.status === "cooldown" && remaining === 0);
    return { ...c, remaining, status: !fini ? c.status : c.charges === 0 ? "empty" : "ready" };
  });
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");

// scene : morceau du fond animé pour cette touche, vide sans incendie ni inondation
// lueur : morceau de l'éclat de fin de réparation, par-dessus l'icône mais sous le temps
function draw(c, types, scene, lueur) {
  const colors = { active: "#1f8a4c", cooldown: "#c99700" }; // prêt ou vide : pas de fond
  // contour sombre dessiné sous le texte, pour rester lisible sur l'icône et les couleurs
  const text = (x, y, size, s, fill = "#fff", anchor = "middle") => ['fill="#111" stroke="#111" stroke-width="7" stroke-linejoin="round"', `fill="${fill}"`]
    .map((style) => `<text x="${x}" y="${y}" font-family="Arial" font-weight="bold" font-size="${size}" ${style} text-anchor="${anchor}">${esc(s)}</text>`).join("");
  const brillance = lueur && `<image width="144" height="144" xlink:href="data:image/png;base64,${lueur}"/>`;
  const svg = (contenu) => `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="144" height="144"><rect width="144" height="144" fill="#111"/>${scene && `<image width="144" height="144" opacity="${OPACITE}" xlink:href="data:image/jpeg;base64,${scene}"/>`}${contenu}</svg>`;
  // icône en fond, celle du navire si le mod la donne, ou nom sans icône ; estompé si le consommable n'est pas utilisable
  const fond = (type, estompe, fichier) => {
    const image = icone(type, fichier, scene ? "petites" : "touches");
    if (image) return `<image x="6" y="6" width="132" height="132"${estompe ? ` opacity="${scene ? 0.5 : 0.25}"` : ""} xlink:href="data:image/png;base64,${image}"/>`;
    const lignes = nom(type), fill = estompe ? "#666" : "#fff";
    return lignes.length > 1 ? text(72, 24, 21, lignes[0], fill) + text(72, 47, 21, lignes[1], fill) : text(72, 34, 22, lignes[0], fill);
  };
  // consommable absent du navire, ou hors combat
  if (!c) return svg((!types?.length ? "" : fond(types === AVIONS ? 9 : types[0], true)) + brillance);
  const ratio = c.total ? Math.min(1, Math.floor(c.remaining) / c.total) : 0;
  // une seule fois par seconde, comme le texte : le vert se vide avec le temps restant,
  // le jaune se remplit de bas en haut jusqu'à la fin de la recharge
  const h = Math.round(144 * (c.status === "cooldown" ? 1 - ratio : ratio));
  const couleur = colors[c.status] ? `<rect y="${144 - h}" width="144" height="${h}" fill="${colors[c.status]}"${scene ? ' opacity="0.85"' : ""}/>` : "";
  // consommable que l'on peut couper : le bleu couvre le vert et se vide pendant la durée minimale d'utilisation
  const minimum = c.status === "active" && c.min > 0 ? Math.max(0, c.minEnd - Date.now() / 1000) : 0;
  const hMin = Math.round(144 * Math.min(1, Math.ceil(minimum) / c.min));
  const bleu = minimum ? `<rect y="${144 - hMin}" width="144" height="${hMin}" fill="#2463c9"${scene ? ' opacity="0.85"' : ""}/>` : "";
  const temps = c.status === "ready" ? "" : c.status === "empty" ? text(72, 90, 44, "VIDE") : text(72, minimum ? 78 : 91, 54, Math.floor(c.remaining) + "s") + (minimum ? text(72, 118, 30, Math.ceil(minimum) + "s") : "");
  const charges = c.reserve != null ? c.reserve + "s" : c.charges == null || c.status === "empty" ? "" : c.charges < 0 || c.charges >= 99 ? "∞" : "x" + c.charges;
  return svg(couleur + bleu + fond(c.type, c.status === "empty", c.icon) + brillance + temps + (charges && text(136, 136, 26, charges, "#fff", "end")));
}

const send = (o) => ws.send(JSON.stringify(o));
ws.onopen = () => send({ event: arg("-registerEvent"), uuid: arg("-pluginUUID") });
ws.onclose = () => process.exit(0);
ws.onmessage = ({ data }) => {
  const m = JSON.parse(data);
  if (m.event === "willAppear") {
    // actions "fr.sixtienn.wows-deck.type<numéro>" : un consommable précis ; "fr.sixtienn.wows-deck.consommable" : par colonne
    const type = Number(/\.type(\d+)$/.exec(m.action)?.[1] ?? NaN);
    // "fr.sixtienn.wows-deck.fond" : aucun consommable, seulement le fond animé
    const types = m.action.endsWith(".fond") ? [] : m.action.endsWith(".avions") ? AVIONS : Number.isNaN(type) ? null : GROUPES[type] ?? [type];
    keys.set(m.context, { types, slot: m.payload.coordinates?.column ?? 0, ligne: m.payload.coordinates?.row ?? 0, last: "" });
  }
  if (m.event === "willDisappear") keys.delete(m.context);
  // hors combat, la touche "Fond" montre les animations : feu, eau, les deux, puis l'éclat de réparation
  if (m.event === "keyDown" && m.action.endsWith(".fond") && !lastGood.length) {
    demo = (demo + 1) % 4;
    if (!demo) eclat = 0;
  }
  if (m.event === "keyDown" && STATE_FILE) {
    const code = SCANCODES[place(keys.get(m.context), lastGood)];
    // une pression = une frappe, seulement pendant un combat
    if (code && lastGood.length) ps.stdin.write(code + "\n");
  }
  if (m.event === "keyDown" && !STATE_FILE) {
    const c = sim[place(keys.get(m.context), sim)];
    if (c?.status === "ready" && c.charges > 0) {
      if (c.charges < 99) c.charges--;
      Object.assign(c, { status: "active", total: c.work, end: Date.now() / 1000 + c.work });
    }
  }
};

let state = [], tour = 0;
setInterval(() => { state = readState() ?? []; surveiller(state); if (state.length) demo = 0; }, 150);

// Envoie l'image d'une touche si elle a changé
function envoyer([context, k]) {
  const svg = draw(state[place(k, state)], k.types, morceau(k, suite?.images, image), morceau(k, SUITES.eclat?.images, eclat));
  if (svg === k.last) return false;
  k.last = svg;
  send({ event: "setImage", context, payload: { image: "data:image/svg+xml," + encodeURIComponent(svg), target: 0 } });
  return true;
}
const libre = () => ws.readyState === WebSocket.OPEN && ws.bufferedAmount < 200000;

// Sans animation : une seule image toutes les 50 ms, chaque touche à son tour,
// donc au plus 20 images par seconde pour tout le Stream Deck.
setInterval(() => {
  if (suite || eclat >= 0 || !libre()) return;
  const liste = [...keys];
  for (let i = 0; i < liste.length; i++) {
    if (!envoyer(liste[(tour + i) % liste.length])) continue;
    tour = (tour + i + 1) % liste.length;
    return;
  }
}, 50);

// Incendie ou inondation : toutes les touches changent ensemble, 10 fois par seconde, comme un seul écran.
// Si Stream Deck ne suit pas, l'image est sautée.
setInterval(() => {
  avancer(feu || demo === 1 || demo === 3, eau || demo >= 2);
  if (suite && eclat < 0 && libre()) for (const touche of keys) envoyer(touche);
}, PERIODE);

// Éclat : toutes les touches ensemble, 10 fois par seconde pendant une seconde
setInterval(() => {
  if (eclat < 0) return;
  if (libre()) for (const touche of keys) envoyer(touche);
  // un passage de plus que le nombre d'images, pour tout effacer d'un coup
  if (++eclat > (SUITES.eclat?.images.length ?? 0)) eclat = -1;
}, PERIODE_ECLAT);
