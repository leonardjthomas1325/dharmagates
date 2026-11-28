#!/usr/bin/env python3
"""Génère en/rakusu/index.html à partir de rakusu/index.html.

La page française est la source. Les textes anglais sont dans rakusu-en.json :
des paires [littéral JS français, littéral JS anglais], guillemets compris.
Le script s'arrête si un texte français n'a pas de traduction.
Usage : python3 outils/rakusu-en.py
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / 'rakusu' / 'index.html').read_text(encoding='utf-8')
PAIRS = json.loads((ROOT / 'outils' / 'rakusu-en.json').read_text(encoding='utf-8'))
MAP = dict(PAIRS)

# Textes hors des littéraux JS traduits un par un : HTML statique et quelques mots isolés du script.
HTML = [
 ('<html lang="fr">', '<html lang="en">'),
 ('<title>Coudre le rakusu en 3D, étape par étape · DharmaGates</title>', '<title>Sewing the rakusu in 3D, step by step · DharmaGates</title>'),
 ('content="Coudre un rakusu de la lignée Deshimaru : la coupe, les digues, les cinq bandes, le cadre, les bretelles, l’aiguille de pin et les points, montrés en 3D à l’échelle, avec toutes les mesures en cm."',
  'content="Sewing a rakusu in the Deshimaru lineage style: cutting, dikes, the five strips, the frame, the straps, the pine needle and the stitches, shown in 3D to scale, with all measurements in cm."'),
 ('<link rel="canonical" href="https://dharmagates.eu/rakusu/">', '<link rel="canonical" href="https://dharmagates.eu/en/rakusu/">'),
 ('<meta property="og:locale" content="fr_FR">', '<meta property="og:locale" content="en_US">'),
 ('<meta property="og:url" content="https://dharmagates.eu/rakusu/">', '<meta property="og:url" content="https://dharmagates.eu/en/rakusu/">'),
 ('<meta property="og:title" content="Coudre le rakusu en 3D, étape par étape · DharmaGates">', '<meta property="og:title" content="Sewing the rakusu in 3D, step by step · DharmaGates">'),
 ('content="La coupe, les plis, les coutures et les points du rakusu, en 3D et à l’échelle."', 'content="Cutting, folds, seams and stitches of the rakusu, in 3D and to scale."'),
 ('href="../hannya-shingyo/favicon.svg"', 'href="../../hannya-shingyo/favicon.svg"'),
 ('href="../hannya-shingyo/hannya.ico"', 'href="../../hannya-shingyo/hannya.ico"'),
 ('<a href="../" aria-label="DharmaGates, accueil">DharmaGates</a>', '<a href="../" aria-label="DharmaGates, home">DharmaGates</a>'),
 ('<a class="back" href="../#pratiquer">← Pratiquer</a>', '<a class="back" href="../#pratiquer">← Practice</a>'),
 ('<a class="back" href="../en/rakusu/" hreflang="en" lang="en" aria-label="English version">EN</a>', '<a class="back" href="../../rakusu/" hreflang="fr" lang="fr" aria-label="Version française">FR</a>'),
 ('<p>Cette page montre la couture du rakusu en 3D et a besoin de JavaScript.</p>', '<p>This page shows how to sew the rakusu in 3D and needs JavaScript.</p>'),
 ('Zen Sōtō · rakusu de la lignée Deshimaru · toutes les mesures en <span id="u-name">cm</span>, à l’échelle', 'Sōtō Zen · rakusu in the Deshimaru lineage style · all measurements in <span id="u-name">cm</span>, to scale'),
 ('<h1>Coudre le rakusu</h1>', '<h1>Sewing the rakusu</h1>'),
 ('Une vue d’ensemble et huit chapitres, de la coupe aux points de couture. Chaque pièce est modélisée à ses mesures réelles. Fais tourner la vue, zoome, touche une pièce pour l’identifier.',
  'An overview and eight chapters, from cutting to the stitches. Each piece is modelled at its real size. Turn the view, zoom, touch a piece to identify it.'),
 ('aria-label="Chapitres"', 'aria-label="Chapters"'),
 ('aria-label="Vue 3D de l’étape"', 'aria-label="3D view of the step"'),
 ('Dessous, vu par derrière · à déplacer', 'Underside, seen from behind · drag to move'),
 ('<button id="vprev">‹ Précédent</button>', '<button id="vprev">‹ Previous</button>'),
 ('<button id="vnext" class="primary">Suivant ›</button>', '<button id="vnext" class="primary">Next ›</button>'),
 ('>Rejouer</button>', '>Replay</button>'),
 ('<button id="b-slow" aria-pressed="false">Ralenti</button>', '<button id="b-slow" aria-pressed="false">Slow</button>'),
 ('>Voir l’envers</button>', '>Show the back</button>'),
 ('<button id="b-cut" aria-pressed="false">Coupe</button>', '<button id="b-cut" aria-pressed="false">Section</button>'),
 ('>Recentrer</button>', '>Recentre</button>'),
 ('<button id="b-unit" aria-pressed="false">Pouces</button>', '<button id="b-unit" aria-pressed="false">Inches</button>'),
 ('En pouces, chaque mesure est convertie puis arrondie au 1/16 (au 1/32 pour les millimètres). Les additions peuvent donc tomber à 1/16 près. Les mesures de référence restent celles en cm.', 'In inches, each measurement is converted and then rounded to 1/16 (1/32 for millimetres). Sums may therefore be off by 1/16. The reference measurements remain those in cm.'),
 ('checked> Cotes</label>', 'checked> Dimensions</label>'),
 ('checked> Noms</label>', 'checked> Names</label>'),
 ('checked> Une couleur par pièce</label>', 'checked> One colour per piece</label>'),
 ('checked> Mains</label>', 'checked> Hands</label>'),
 ('checked> Dessous</label>', 'checked> Underside</label>'),
 ('for="r-exp">Éclaté <input', 'for="r-exp">Exploded <input'),
 ('<button id="prev">Précédent</button>', '<button id="prev">Previous</button>'),
 ('<button id="next" class="primary">Suivant</button>', '<button id="next" class="primary">Next</button>'),
 ('Mesures et méthode : rakusu façon lignée Deshimaru. Trois points restent à confirmer sur un rakusu réel : le débord des petits carrés sur le cadre (« à un tiers », soit environ 0,8 cm), le sens de l’aiguille de pin une fois le rakusu porté, et la hauteur exacte de sa pointe.',
  'Measurements and method: a rakusu in the Deshimaru lineage style. Three points remain to be confirmed on a real rakusu: how far the small squares overlap the frame (“a third”, about 0.8 cm), which way the pine needle points when the rakusu is worn, and the exact height of its point.'),
 ('L’épaisseur du tissu est légèrement grossie pour que les couches se lisent. La couture d’un rakusu se fait normalement en atelier, avec un enseignant.',
  'The thickness of the fabric is slightly enlarged so that the layers can be read. A rakusu is normally sewn in a workshop, with a teacher.'),
 ('<script src="three.min.js"></script>', '<script src="../../rakusu/three.min.js"></script>'),
 ('© 2026 Thomas Léonard. Tous droits réservés. · Éditeur : DharmaGates', '© 2026 Thomas Léonard. All rights reserved. · Publisher: DharmaGates'),
 ('>Écrire à l’éditeur</a>', '>Write to the editor</a>'),
 ('<a href="../hannya-shingyo/mentions.html">Mentions légales et vie privée</a>', '<a href="../../hannya-shingyo/mentions.html">Legal notice and privacy</a>'),
 ('3D : three.js r128, licence MIT', '3D: three.js r128, MIT licence'),
]
JS = [
 ('const PINNAME={N:"N",U:"H",D:"B",L:"G",R:"D",P:"P",E:"F"};', 'const PINNAME={N:"K",U:"T",D:"B",L:"L",R:"R",P:"P",E:"E"};'),
 ('[["N",2.15,2.85],["H",3.2,.85],["B",3.2,3.8],["G",1.05,2.3],["D",8.5,2.3],["P",6,.45],["F",8.05,3.75]]', '[["K",2.15,2.85],["T",3.2,.85],["B",3.2,3.8],["L",1.05,2.3],["R",8.5,2.3],["P",6,.45],["E",8.05,3.75]]'),
 ('lab=String(m[0]).replace(".",",")', 'lab=String(m[0])'),
]
WORDS = {'"Reprendre"': '"Resume"', '"Suivant"': '"Next"', '"Précédent"': '"Previous"', '"bretelle"': '"strap"',
         '"1re"': '"1st"', '"2e"': '"2nd"', '"angle"': '"corner"', '"fin"': '"end"', '"ourlet"': '"hem"',
         '"digue"': '"dike"', '"po"': '"in"', '"pouces"': '"inches"', '"soie"': '"silk"', '"Fil"': '"Thread"'}

def literals(js):
    """Positions (début, fin) des littéraux de chaîne du script, commentaires // ignorés."""
    out, k, n = [], 0, len(js)
    while k < n:
        c = js[k]
        if c == '/' and js[k+1] == '/' and js[k-1] != ':':
            k = js.index('\n', k); continue
        if c in '"\'`':
            j = k + 1
            while js[j] != c:
                if js[j] == '\\': j += 1
                j += 1
            out.append((k, j + 1)); k = j + 1; continue
        k += 1
    return out

def sub1(text, pairs, what):
    for a, b in pairs:
        if text.count(a) != 1:
            sys.exit(f'{what} : attendu une seule fois, trouvé {text.count(a)} fois : {a[:70]}')
        text = text.replace(a, b)
    return text

i = src.index('<script>\n(function(){')
html, js = src[:i], src[i:]
html = sub1(html, HTML[:-4], 'HTML')
j = js.index('</script>') ; tail = js[j:] ; js = js[:j]
tail = sub1(tail, HTML[-4:], 'pied de page')
js = sub1(js, JS, 'script')

FRENCH = re.compile(r'[À-ÖØ-öø-ÿœŒ’«»]|\b(le|la|les|des|une|du|sur|sous|vers|avec|pour|dans|et)\b')
out, last, missing = [], 0, []
for a, b in literals(js):
    lit = js[a:b]
    new = MAP.get(lit) or WORDS.get(lit)
    if new is None:
        new = lit
        if FRENCH.search(lit[1:-1]) and not re.search(r'[ōū]', lit):
            missing.append(lit)
        if 'rgb' not in lit:   # 27,5 devient 27.5 et « A1 : 9 » devient « A1: 9 », hors des ${…}
            parts = re.split(r'(\$\{[^}]*\})', lit)
            new = ''.join(q if q.startswith('${') else re.sub(r'(?<=\d),(?=\d)', '.', q).replace(' : ', ': ') for q in parts)
    out.append(js[last:a]); out.append(new); last = b
out.append(js[last:])
if missing:
    sys.exit('Textes sans traduction dans outils/rakusu-en.json :\n' + '\n'.join(missing))
dest = ROOT / 'en' / 'rakusu'
dest.mkdir(parents=True, exist_ok=True)
(dest / 'index.html').write_text(html + ''.join(out) + tail, encoding='utf-8')
print('ok')
