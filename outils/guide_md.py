"""Conversion des blocs d'un guide (format tools/rapport.py) en Markdown."""
import os


def _ligne_table(cells):
    return '| ' + ' | '.join(str(c).replace('|', '\\|') for c in cells) + ' |'


def markdown(blocs, chemin, verification=None):
    """verification : liste de blocs ajoutes a la fin sous un titre dedie."""
    out = []
    for b in list(blocs) + ([('h1', 'Résultat de la vérification du 30/12/2026')] + verification if verification else []):
        t = b[0]
        if t == 'titre':
            lignes = b[1]
            out.append('# ' + lignes[0])
            out.append('')
            out += ['*' + l + '*  ' for l in lignes[1:]]
        elif t == 'h1':
            out.append('## ' + b[1])
        elif t == 'h2':
            out.append('### ' + b[1])
        elif t == 'p':
            out.append(b[1])
        elif t == 'liste':
            out += ['- ' + x for x in b[1]]
        elif t == 'code':
            out += ['```powershell', b[1], '```']
        elif t == 'table':
            rows = b[1]
            out.append(_ligne_table(rows[0]))
            out.append('|' + '---|' * len(rows[0]))
            out += [_ligne_table(r) for r in rows[1:]]
        elif t == 'img':
            continue
        out.append('')
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out))
