# -*- coding: utf-8 -*-
API_VERSION = 'API_v1.0'
MOD_NAME = 'WoWs Deck'

import time

# les noms affiches sont dans plugin.mjs, le mod n'envoie que le numero de type
PRET, ACTIF = 0, 3

partie = [0]
minuterie = [None]
lectures = [0]
ancres = {}      # index -> (endTime, heure PC de fin)
vols = {}        # index -> (heure PC de fin de reserve, de fin du minimum, duree minimale)
dernier = ['']   # signature du dernier etat ecrit
degats = [False, False]   # [feu, inondation] sur le navire du joueur
passages = [0]
vus = {}         # messages de diagnostic deja ecrits pendant ce combat


def log(msg):
    utils.logInfo(MOD_NAME, msg[:500])


def log_une_fois(cle, msg):
    if vus.get(cle) != msg and len(vus) < 40:
        vus[cle] = msg
        log(msg)


def icone(conso):
    # nom de l'icone affichee par le jeu, propre au navire, ex. PCY014_SmokeGeneratorOil_Premium
    try:
        nom = str(conso.viewData.iconPath).split('/')[-1].split('.')[0]
    except Exception as e:
        log_une_fois('icone', 'icone illisible: %r' % e)
        return ''
    nom = nom.replace('consumable_', '')
    return ''.join([c for c in nom if c.isalnum() or c == '_'])


def lire_degats():
    # etats affiches a l'ecran du joueur : 'burn' = incendie, 'flood' = inondation
    feu, eau, noms = False, False, []
    for entite in dataHub.getEntityCollections('state') or []:
        for composant in entite.components.values():
            if '.State ' in repr(composant) and getattr(composant, 'visibleInStatusPanel', True):
                nom = str(composant.id).lower()
                noms.append(nom)
                feu = feu or nom == 'burn'
                eau = eau or nom == 'flood'
    noms.sort()
    log_une_fois('etats ' + ' '.join(noms), 'etats du navire: %s' % noms)
    # seconde source : modules endommages, 9 = incendie (4 foyers), 10 = inondation (2 breches)
    avaries = []
    for entite in dataHub.getEntityCollections('damagedModule') or []:
        for composant in entite.components.values():
            drapeau = getattr(composant, 'damageFlag', 0)
            if drapeau:
                module = getattr(composant, 'moduleId', None)
                avaries.append((module, drapeau))
                feu = feu or module == 9
                eau = eau or module == 10
    avaries.sort()
    log_une_fois('avaries %r' % avaries, 'avaries (module, drapeau): %r feu=%s eau=%s' % (avaries, feu, eau))
    degats[0], degats[1] = feu, eau


def composants(entite):
    conso, minuteur, manuel = None, None, None
    for composant in entite.components.values():
        texte = repr(composant)
        if '.BattleConsumable ' in texte:
            conso = composant
        elif '.CountDown ' in texte:
            minuteur = composant
        elif '.TimeBasedFeedback ' in texte:
            manuel = composant   # consommable a reserve de temps, coupe a la main
    return conso, minuteur, manuel


def signature(lus):
    morceaux = []
    for index, conso, minuteur, manuel in lus:
        etat = conso.state
        charge = None if (manuel and etat == ACTIF) else int(conso.currentCharge)
        fin = minuteur.endTime if (minuteur is not None and etat != PRET) else 0
        morceaux.append((index, etat, charge, int(fin)))
    return repr(morceaux) + ' feu=%s eau=%s' % tuple(degats)


def heure_jeu():
    for composant in dataHub.getSingleEntity('timer').components.values():
        if 'Timer ' in repr(composant):
            return composant.currentServerTime
    return None


def heure_fin(index, minuteur):
    # calculee une seule fois par minuteur pour un decompte stable
    cle = minuteur.endTime
    if index not in ancres or ancres[index][0] != cle:
        total = minuteur.duration
        maintenant = heure_jeu()
        reste = total
        if maintenant is not None and 0 <= cle - maintenant <= total + 1:
            reste = cle - maintenant
        ancres[index] = (cle, time.time() + reste)
        try:
            remain = minuteur.remain
        except Exception:
            remain = None
        log('minuteur %s: fin=%r duree=%r heure=%r remain=%r'
            % (index, cle, total, maintenant, remain))
    return ancres[index][1]


def duree_minimale(index, manuel):
    # duree pendant laquelle le consommable ne peut pas encore etre coupe
    try:
        duree = float(manuel.minWorkTime)
        log_une_fois('minimum %s' % index, 'duree minimale %s: %r debut=%r'
                     % (index, duree, getattr(manuel, 'startWorkTime', None)))
        return duree
    except Exception as e:
        log_une_fois('minimum', 'duree minimale illisible: %r' % e)
        return 0


def ecrire(lus):
    lignes = []
    for index, conso, minuteur, manuel in lus:
        etat = conso.state
        statut = {PRET: 'ready', ACTIF: 'active'}.get(etat, 'cooldown')
        fin, total, fin_min, minimum = 0, 0, 0, 0
        charges = int(conso.currentCharge)
        reserve = 'null'
        if manuel and etat == ACTIF:
            # la reserve se vide tant que le consommable est actif
            if index not in vols:
                duree = duree_minimale(index, manuel)
                vols[index] = (time.time() + conso.currentCharge, time.time() + duree, duree)
            fin, fin_min, minimum = vols[index]
            total, charges = conso.workTime, 'null'
        else:
            vols.pop(index, None)
            if etat != PRET and minuteur is not None:
                total = minuteur.duration
                fin = heure_fin(index, minuteur)
            if manuel:
                reserve, charges = '%d' % charges, 'null'
        lignes.append('{"type": %d, "icon": "%s", "status": "%s", "end": %.2f, "total": %.2f, "charges": %s, "reserve": %s, "minEnd": %.2f, "min": %.2f}'
                      % (conso.type, icone(conso), statut, fin, total, charges, reserve, fin_min, minimum))
    with open(utils.getModDir() + '/etat.json', 'w') as f:
        f.write('{"fire": %s, "flood": %s, "consumables": [%s]}'
                % (str(degats[0]).lower(), str(degats[1]).lower(), ', '.join(lignes)))


def tick(numero):
    # ATTENTION : callbacks.callback se repete jusqu'a callbacks.cancel
    if numero != partie[0]:
        return
    passages[0] += 1
    if passages[0] % 2:   # deux fois par seconde suffisent
        try:
            lire_degats()
        except Exception as e:
            degats[0], degats[1] = False, False
            log_une_fois('degats', 'feu et inondation illisibles: %r' % e)
    try:
        lus = []
        for entite in dataHub.getEntityCollections('battleConsumable'):
            conso, minuteur, manuel = composants(entite)
            if conso is not None:
                lus.append((conso.index, conso, minuteur, manuel))
        lus.sort(key=lambda x: x[0])
        texte = signature(lus)
        if texte != dernier[0]:
            ecrire(lus)
            dernier[0] = texte
            lectures[0] += 1
            log_une_fois('icones', 'icones: %s' % [icone(x[1]) for x in lus])
            log('etat (index, etat, charge, fin): ' + texte)
    except Exception as e:
        if dernier[0] != repr(e):
            dernier[0] = repr(e)
            log('erreur: %r' % e)


def nettoyer():
    partie[0] += 1
    if minuterie[0] is not None:
        try:
            callbacks.cancel(minuterie[0])
        except Exception as e:
            log('cancel: %r' % e)
        minuterie[0] = None
    ancres.clear()
    vols.clear()
    vus.clear()
    passages[0] = 0
    degats[0], degats[1] = False, False
    dernier[0] = ''


def debut(*args):
    nettoyer()
    lectures[0] = 0
    numero = partie[0]
    minuterie[0] = callbacks.callback(0.25, lambda: tick(numero))


def fin(*args):
    log('ecritures pendant le combat: %d' % lectures[0])
    nettoyer()
    try:
        ecrire([])
    except Exception as e:
        log('erreur: %r' % e)


events.onBattleStart(debut)
events.onBattleQuit(fin)
fin()
log('mod v11 charge')
