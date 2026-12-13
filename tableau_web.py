"""tableau_web.py : extrait un tableau d'une page web publique en CSV (séparateur ;), sans navigateur.

Usage : python -I tableau_web.py URL sortie.csv [--table N] [--max N] [--rangs] [--ecraser] [--local]
  --table N : numéro du tableau de données (0 = le premier). Par défaut : le premier tableau
              « wikitable », sinon celui qui a le plus de lignes.
  --max N   : ne garder que N lignes de données (l'en-tête est toujours gardé).
  --rangs   : ne garder que les lignes dont la 1re cellule est un nombre (enlève « Monde », totaux…).
  --ecraser : remplacer le fichier de sortie s'il existe déjà (refusé sinon).
  --local   : autoriser une adresse du réseau local ou de cette machine (refusée sinon).

Ignore les appels de note (<sup class="reference">), les clés de tri cachées, les styles et scripts.
Les nombres « 1 438 069 596 » deviennent « 1438069596 ». Affiche le nombre de lignes et les 3 premières.
Pour une page qui demande une connexion ou qui se construit en JavaScript, passer par le navigateur.

Garde-fous : http(s) seulement, adresses publiques seulement (redirections comprises, sauf --local),
15 Mo au plus, sortie en .csv sans écraser, cellules qui commencent comme une formule neutralisées.
"""
import argparse, csv, html.parser, ipaddress, os, re, socket, sys, urllib.parse, urllib.request

NUM = re.compile(r'[\d\s  ]+(?:[.,]\d+)?')
MAX_OCTETS = 15 * 1024 * 1024          # une page plus lourde est refusée
FORMULE = re.compile(r'^[=+\-@\t\r]')   # Excel exécuterait ces cellules comme des formules


def sure(s):
    """Neutralise une cellule qui commence comme une formule (injection CSV), sauf les nombres signés
    et un caractère seul (« - » veut souvent dire « sans objet » ; un seul caractère n'est pas une formule)."""
    return "'" + s if len(s) > 1 and FORMULE.match(s) and not NUM.fullmatch(s.lstrip('+-')) else s


def adresse_publique(url):
    """Vrai si l'hôte de l'URL ne mène qu'à des adresses publiques (ni réseau local, ni cette machine)."""
    hote = urllib.parse.urlsplit(url).hostname
    if not hote:
        return False
    try:
        infos = socket.getaddrinfo(hote, None)
    except socket.gaierror:
        return True  # nom inconnu : urlopen signalera l'erreur lui-même
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split('%')[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            return False
    return True


def verifier(url, local):
    if not re.match(r'https?://', url, re.I):
        sys.exit(f'ERREUR: adresse refusée ({url}) : http:// ou https:// seulement.')
    if not local and not adresse_publique(url):
        sys.exit(f'ERREUR: {url} mène au réseau local ou à cette machine ; ajouter --local si c\'est voulu.')


def ouvreur(local):
    """urlopen qui revérifie chaque redirection (une page publique ne peut pas renvoyer vers le réseau local)."""
    class Redirections(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            verifier(newurl, local)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    return urllib.request.build_opener(Redirections)


class Lecteur(html.parser.HTMLParser):
    """Texte caché : <style>, <script>, appels de note <sup class="reference">, clés de tri
    (<span class="sortkey"> ou style display:none). Les autres <sup> (« 1er ») sont gardés."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.pile, self.cache, self.balises, self.n = [], [], 0, [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls, style = a.get('class') or '', (a.get('style') or '').replace(' ', '')
        mots = cls.split()
        if tag in ('style', 'script', 'sup', 'span'):
            cache = (tag in ('style', 'script') or (tag == 'sup' and 'reference' in mots)
                     or (tag == 'span' and ('sortkey' in mots or 'display:none' in style)))
            self.balises.append((tag, cache))
            self.cache += cache
        elif tag == 'table':
            self.pile.append({'cls': cls, 'rangs': [], 'ligne': None, 'cellule': None, 'n': self.n})
            self.n += 1
        elif self.pile:
            f = self.pile[-1]
            if tag == 'tr':
                f['ligne'] = []
            elif tag in ('td', 'th') and f['ligne'] is not None:
                f['cellule'] = []
            elif tag == 'br' and f['cellule'] is not None:
                f['cellule'].append(' ')

    def handle_endtag(self, tag):
        if tag in ('style', 'script', 'sup', 'span'):
            # dépile jusqu'à la balise ouvrante correspondante (tolère le HTML mal fermé)
            for i in range(len(self.balises) - 1, -1, -1):
                if self.balises[i][0] == tag:
                    for _, c in self.balises[i:]:
                        self.cache -= c
                    del self.balises[i:]
                    break
            return
        if not self.pile:
            return
        f = self.pile[-1]
        if tag in ('td', 'th') and f['cellule'] is not None and f['ligne'] is not None:
            s = ' '.join(''.join(f['cellule']).split())
            if NUM.fullmatch(s):
                s = re.sub(r'[\s  ]', '', s)
            f['ligne'].append(s)
            f['cellule'] = None
        elif tag == 'tr' and f['ligne'] is not None:
            if f['ligne']:
                f['rangs'].append(f['ligne'])
            f['ligne'] = None
        elif tag == 'table':
            self.tables.append(self.pile.pop())

    def handle_data(self, d):
        if self.pile and self.pile[-1]['cellule'] is not None and not self.cache:
            self.pile[-1]['cellule'].append(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('sortie')
    ap.add_argument('--table', type=int)
    ap.add_argument('--max', type=int)
    ap.add_argument('--rangs', action='store_true')
    ap.add_argument('--ecraser', action='store_true')
    ap.add_argument('--local', action='store_true')
    o = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

    if not o.sortie.lower().endswith('.csv'):
        sys.exit('ERREUR: le fichier de sortie doit finir par .csv.')
    if os.path.exists(o.sortie) and not o.ecraser:
        sys.exit(f'ERREUR: {o.sortie} existe déjà (ajouter --ecraser pour le remplacer).')
    verifier(o.url, o.local)
    req = urllib.request.Request(o.url, headers={'User-Agent': 'Mozilla/5.0 (compatible; tableau-web/1.0)'})
    with ouvreur(o.local).open(req, timeout=30) as r:
        brut = r.read(MAX_OCTETS + 1)
        if len(brut) > MAX_OCTETS:
            sys.exit('ERREUR: page de plus de 15 Mo, refusée.')
        page = brut.decode(r.headers.get_content_charset() or 'utf-8', 'replace')

    lect = Lecteur()
    lect.feed(page)
    tables = sorted((t for t in lect.tables if len(t['rangs']) >= 2), key=lambda t: t['n'])
    if not tables:
        sys.exit('ERREUR: aucun tableau de données dans la page (page construite en JavaScript ? passer par le navigateur).')
    if o.table is not None:
        if not 0 <= o.table < len(tables):
            sys.exit(f'ERREUR: --table {o.table} : la page n\'a que {len(tables)} tableaux (0 à {len(tables) - 1}).')
        t = tables[o.table]
    else:
        wiki = [t for t in tables if 'wikitable' in t['cls']]
        t = wiki[0] if wiki else max(tables, key=lambda t: len(t['rangs']))

    entete, lignes = t['rangs'][0], t['rangs'][1:]
    if o.rangs:
        lignes = [l for l in lignes if l and re.fullmatch(r'\d+', l[0])]
    if o.max:
        lignes = lignes[:o.max]
    with open(o.sortie, 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, delimiter=';').writerows([[sure(c) for c in l] for l in [entete] + lignes])
    print(f'OK: {len(lignes)} lignes, {len(entete)} colonnes ({len(tables)} tableaux dans la page) -> {o.sortie}')
    for l in [entete] + lignes[:3]:
        print('  ' + ';'.join(l))


if __name__ == '__main__':
    main()
