#!/usr/bin/env python3
"""Ferme (chiffre) ou ouvre (déchiffre) les pages du module Rakusu.

Le dépôt est public : la page en clair ne doit pas y être publiée. « fermer » remplace
rakusu/index.html et en/rakusu/index.html par un écran de mot de passe qui contient la
page chiffrée (AES-GCM 256, clé tirée du mot de passe par PBKDF2-SHA256). Le navigateur
la déchiffre avec le bon mot de passe et l'affiche à la même adresse.

Le mot de passe n'est jamais écrit dans le dépôt : il est lu dans la variable
RAKUSU_MDP, ou demandé au clavier.

Usage :
  python3 outils/rakusu-verrou.py fermer   # pages en clair -> pages protégées
  python3 outils/rakusu-verrou.py ouvrir   # pages protégées -> pages en clair (pour les modifier)

Pour modifier le module : ouvrir, modifier rakusu/index.html, relancer outils/rakusu-en.py,
puis fermer avant de committer. « fermer » laisse tel quel un fichier déjà protégé.
"""
import base64, getpass, html, json, os, sys
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ROOT = Path(__file__).resolve().parent.parent
PAGES = {'fr': ROOT / 'rakusu' / 'index.html', 'en': ROOT / 'en' / 'rakusu' / 'index.html'}
MARQUE = '<!-- rakusu-verrou -->'
ITER = 600000

TXT = {
  'fr': dict(css='../site.css', home='../', title='Coudre le rakusu · En cours · DharmaGates',
             h='Coudre le rakusu', tag='En cours',
             p='Ce module est en cours de préparation. Il est réservé pour le moment.',
             label='Mot de passe', btn='Ouvrir', keep='Se souvenir sur cet appareil',
             bad='Mot de passe incorrect.', back='← Retour à l’accueil',
             nojs='Cette page a besoin de JavaScript.'),
  'en': dict(css='../../site.css', home='../', title='Sewing the rakusu · Work in progress · DharmaGates',
             h='Sewing the rakusu', tag='Work in progress',
             p='This module is being prepared. It is private for now.',
             label='Password', btn='Open', keep='Remember on this device',
             bad='Wrong password.', back='← Back to home',
             nojs='This page needs JavaScript.'),
}

ECRAN = '''<!doctype html>
{marque}
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>{title}</title>
<link rel="icon" href="{css_root}hannya-shingyo/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{css}">
<style>
.lock{{max-width:420px;margin:12vh auto 0;padding:28px 24px;background:var(--surface);border:1px solid var(--line);border-radius:14px}}
.lock h1{{font:700 1.6rem/1.2 var(--f-display);margin:0 0 6px}}
.lock .tag{{display:inline-block;margin-bottom:14px}}
.lock p{{color:var(--muted);margin:0 0 18px}}
.lock label{{display:block;font-size:.9em;margin-bottom:4px}}
.lock input[type=password]{{width:100%;font:inherit;padding:.55em .7em;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}}
.lock .keep{{display:flex;gap:8px;align-items:center;margin:10px 0 16px;font-size:.9em;color:var(--muted)}}
.lock button{{font:inherit;padding:.55em 1.2em;border:0;border-radius:999px;background:var(--accent);color:var(--on-accent);cursor:pointer}}
.lock .err{{color:var(--seal);min-height:1.4em;margin:10px 0 0;font-size:.9em}}
.lock .back{{display:inline-block;margin-top:18px;color:var(--muted);font-size:.9em}}
</style>
</head>
<body>
<main class="lock">
  <h1>{h}</h1>
  <span class="tag">{tag}</span>
  <p>{p}</p>
  <noscript><p>{nojs}</p></noscript>
  <form id="f">
    <label for="mdp">{label}</label>
    <input id="mdp" type="password" autocomplete="current-password" required autofocus>
    <label class="keep"><input id="keep" type="checkbox" checked> {keep}</label>
    <button type="submit">{btn}</button>
    <p class="err" id="err" role="alert"></p>
  </form>
  <a class="back" href="{home}">{back}</a>
</main>
<script id="rakusu-data" type="application/json">{data}</script>
<script>
(function(){{
  var K='rakusu-mdp', D=JSON.parse(document.getElementById('rakusu-data').textContent);
  function b(s){{return Uint8Array.from(atob(s),function(c){{return c.charCodeAt(0);}});}}
  function ouvrir(mdp){{
    var e=new TextEncoder();
    return crypto.subtle.importKey('raw',e.encode(mdp),'PBKDF2',false,['deriveKey'])
      .then(function(k){{return crypto.subtle.deriveKey({{name:'PBKDF2',salt:b(D.sel),iterations:D.iter,hash:'SHA-256'}},k,{{name:'AES-GCM',length:256}},false,['decrypt']);}})
      .then(function(k){{return crypto.subtle.decrypt({{name:'AES-GCM',iv:b(D.iv)}},k,b(D.c));}})
      .then(function(t){{var h=new TextDecoder().decode(t);document.open();document.write(h);document.close();}});
  }}
  function lire(){{try{{return localStorage.getItem(K)||sessionStorage.getItem(K);}}catch(x){{return null;}}}}
  function oublier(){{try{{localStorage.removeItem(K);sessionStorage.removeItem(K);}}catch(x){{}}}}
  var m=lire(); if(m) ouvrir(m).catch(oublier);
  document.getElementById('f').addEventListener('submit',function(ev){{
    ev.preventDefault();
    var v=document.getElementById('mdp').value, keep=document.getElementById('keep').checked;
    ouvrir(v).then(function(){{try{{oublier();(keep?localStorage:sessionStorage).setItem(K,v);}}catch(x){{}}}})
      .catch(function(){{document.getElementById('err').textContent={bad};}});
  }});
}})();
</script>
</body>
</html>
'''


def cle(mdp, sel):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sel, iterations=ITER).derive(mdp.encode('utf-8'))


def fermer(lang, path, mdp):
    src = path.read_text(encoding='utf-8')
    if MARQUE in src:
        print(f'{path.relative_to(ROOT)} : déjà protégé, laissé tel quel')
        return
    sel, iv = os.urandom(16), os.urandom(12)
    c = AESGCM(cle(mdp, sel)).encrypt(iv, src.encode('utf-8'), None)
    e = lambda x: base64.b64encode(x).decode('ascii')
    t = TXT[lang]
    data = json.dumps({'v': 1, 'iter': ITER, 'sel': e(sel), 'iv': e(iv), 'c': e(c)})
    out = ECRAN.format(marque=MARQUE, lang=lang, data=data, bad=json.dumps(t['bad']),
                       css_root='../' if lang == 'fr' else '../../',
                       **{k: (v if k in ('css', 'home') else html.escape(v, quote=False)) for k, v in t.items() if k != 'bad'})
    path.write_text(out, encoding='utf-8')
    print(f'{path.relative_to(ROOT)} : protégé')


def ouvrir(path, mdp):
    src = path.read_text(encoding='utf-8')
    if MARQUE not in src:
        print(f'{path.relative_to(ROOT)} : déjà en clair')
        return
    j = src.split('<script id="rakusu-data" type="application/json">', 1)[1].split('</script>', 1)[0]
    d = json.loads(j)
    b = lambda x: base64.b64decode(x)
    try:
        txt = AESGCM(cle(mdp, b(d['sel']))).decrypt(b(d['iv']), b(d['c']), None)
    except Exception:
        sys.exit('Mot de passe incorrect.')
    path.write_bytes(txt)
    print(f'{path.relative_to(ROOT)} : en clair')


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in ('fermer', 'ouvrir'):
        sys.exit(__doc__)
    mdp = os.environ.get('RAKUSU_MDP') or getpass.getpass('Mot de passe : ')
    for lang, p in PAGES.items():
        fermer(lang, p, mdp) if sys.argv[1] == 'fermer' else ouvrir(p, mdp)
