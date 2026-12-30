"""Convertit les blocs d'un guide (format de rapport.construire) en Markdown,
et ajoute la section de vérification."""
import os


def _ligne_table(cells):
    return '| ' + ' | '.join(str(c).replace('|', '\\|').replace('\n', ' ') for c in cells) + ' |'


def ecrire_md(blocs, chemin, verif):
    out = []
    for b in blocs:
        k = b[0]
        if k == 'titre':
            t = b[1]
            out.append('# ' + t[0])
            out.append('')
            for x in t[1:]:
                out.append(x + '  ')
            out.append('')
        elif k == 'h1':
            out += ['## ' + b[1], '']
        elif k == 'h2':
            out += ['### ' + b[1], '']
        elif k == 'p':
            out += [b[1], '']
        elif k == 'liste':
            out += ['- ' + x for x in b[1]] + ['']
        elif k == 'code':
            out += ['```powershell', b[1], '```', '']
        elif k == 'table':
            rows = b[1]
            out.append(_ligne_table(rows[0]))
            out.append('|' + '---|' * len(rows[0]))
            out += [_ligne_table(r) for r in rows[1:]]
            out.append('')
    out += ['## Résultat de la vérification du 30/12/2026', '']
    out += verif + ['']
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out))
    print('ecrit :', chemin)
