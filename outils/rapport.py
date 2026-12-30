"""Generation des comptes rendus .docx (Times New Roman partout).

Un rapport est une liste de blocs :
  ('titre', texte)            page de garde
  ('h1', texte) / ('h2', texte)
  ('p', texte)                paragraphe ; **gras** accepte
  ('liste', [textes])
  ('code', texte)             bloc de code (Times New Roman aussi, sur fond gris)
  ('img', chemin, legende, largeur_cm)
  ('table', [[en-tetes], [ligne], ...])
  ('saut',)
"""
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

POLICE = 'Times New Roman'


def _police(run_or_style, taille=None, gras=None, couleur=None):
    f = run_or_style.font
    f.name = POLICE
    rpr = run_or_style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts'); rpr.append(rfonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rfonts.set(qn(a), POLICE)
    if taille: f.size = Pt(taille)
    if gras is not None: f.bold = gras
    if couleur: f.color.rgb = RGBColor(*couleur)


def _styles(doc):
    for nom, taille, gras in [('Normal', 12, False), ('Title', 26, True),
                              ('Heading 1', 16, True), ('Heading 2', 13, True),
                              ('Caption', 10, False), ('List Bullet', 12, False)]:
        st = doc.styles[nom]
        _police(st, taille, gras, (0, 0, 0))
        if nom.startswith('Heading'):
            st.paragraph_format.space_before = Pt(14 if nom == 'Heading 1' else 10)
            st.paragraph_format.space_after = Pt(6)
            st.paragraph_format.keep_with_next = True
        if nom == 'Caption':
            st.font.italic = True
    doc.styles['Normal'].paragraph_format.space_after = Pt(6)
    doc.styles['Normal'].paragraph_format.line_spacing = 1.15
    # styles de tableau et de theme : on force aussi la police par defaut du document
    rpr = doc.styles.element.find(qn('w:docDefaults'))
    if rpr is not None:
        rf = rpr.find('.//' + qn('w:rFonts'))
        if rf is not None:
            for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
                rf.set(qn(a), POLICE)
            for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
                if rf.get(qn(a)) is not None:
                    del rf.attrib[qn(a)]


def _texte(par, texte, taille=None):
    for i, morceau in enumerate(re.split(r'\*\*', texte)):
        if not morceau:
            continue
        r = par.add_run(morceau)
        _police(r, taille, gras=(i % 2 == 1) or None)


def _fond(par, couleur='F2F2F2'):
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), couleur)
    ppr.append(shd)


def _champ(par, instr, attente='Clic droit puis « Mettre à jour les champs ».'):
    """Insere un champ Word (TOC, SEQ...) ; Word calcule son contenu a la mise a jour."""
    def fld(t):
        r = OxmlElement('w:r'); f = OxmlElement('w:fldChar'); f.set(qn('w:fldCharType'), t); r.append(f); return r
    par._p.append(fld('begin'))
    r = OxmlElement('w:r'); it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve')
    it.text = f' {instr} '; r.append(it); par._p.append(r)
    par._p.append(fld('separate'))
    run = par.add_run(attente); _police(run)
    par._p.append(fld('end'))


def _titre_liste(doc, texte):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(12)
    r = p.add_run(texte); _police(r, 16, True)


def mettre_a_jour(sortie):
    """Ouvre le document dans Word, calcule table des matieres, liste des figures
    et numeros de figures, force Times New Roman partout, puis enregistre."""
    import os, win32com.client
    w = win32com.client.DispatchEx('Word.Application'); w.Visible = False
    d = w.Documents.Open(os.path.abspath(sortie))
    d.Fields.Update()
    for t in d.TablesOfContents: t.Update()
    for t in d.TablesOfFigures: t.Update()
    for nom in ('TOC 1', 'TOC 2', 'Table of Figures'):
        try: d.Styles(nom).Font.Name = POLICE
        except Exception: pass
    d.Content.Font.Name = POLICE
    d.Save(); d.Close(); w.Quit()


def construire(blocs, sortie):
    doc = Document()
    _styles(doc)
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Cm(2)
        s.left_margin = s.right_margin = Cm(2.2)
    num_fig = 0
    for b in blocs:
        k = b[0]
        if k == 'titre':
            for _ in range(6):
                doc.add_paragraph()
            lignes = b[1]
            p = doc.add_paragraph(style='Title'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _texte(p, lignes[0], 24)
            for l in lignes[1:]:
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                _texte(p, l, 13)
            doc.add_page_break()
            _titre_liste(doc, 'Table des matières')
            _champ(doc.add_paragraph(), r'TOC \o "1-2" \h \z \u')
            doc.add_page_break()
            if any(x[0] == 'img' for x in blocs):
                _titre_liste(doc, 'Liste des figures')
                _champ(doc.add_paragraph(), r'TOC \h \z \c "Figure"')
                doc.add_page_break()
        elif k == 'h1':
            p = doc.add_heading(level=1); _texte(p, b[1])
        elif k == 'h2':
            p = doc.add_heading(level=2); _texte(p, b[1])
        elif k == 'p':
            p = doc.add_paragraph(); _texte(p, b[1])
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif k == 'liste':
            for t in b[1]:
                p = doc.add_paragraph(style='List Bullet'); _texte(p, t)
        elif k == 'code':
            for ligne in b[1].rstrip('\n').split('\n'):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.left_indent = Cm(0.3)
                _fond(p)
                r = p.add_run(ligne if ligne else ' ')
                _police(r, 9.5)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif k == 'img':
            num_fig += 1
            largeur = b[3] if len(b) > 3 else 16
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(b[1], width=Cm(largeur))
            c = doc.add_paragraph(style='Caption'); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = c.add_run('Figure '); _police(r)
            _champ(c, r'SEQ Figure \* ARABIC', str(num_fig))
            _texte(c, f'. {b[2]}')
        elif k == 'table':
            rows = b[1]
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for i, row in enumerate(rows):
                for j, val in enumerate(row):
                    cell = t.cell(i, j); cell.text = ''
                    p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
                    _texte(p, str(val), 10.5)
                    if i == 0:
                        for r in p.runs: r.font.bold = True
            doc.add_paragraph()
        elif k == 'saut':
            doc.add_page_break()
    doc.save(sortie)
    mettre_a_jour(sortie)
    print('ecrit :', sortie, '|', num_fig, 'figures')
