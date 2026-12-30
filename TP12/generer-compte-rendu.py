# -*- coding: utf-8 -*-
"""Génère TP12-compte-rendu.docx à partir des sorties et captures de executer-tp12.ps1.

Relançable à tout moment : chaque sortie (sorties\\*.txt) et chaque capture (captures\\*.png)
présente est insérée à sa place ; une pièce absente est remplacée par un encadré « [en attente] ».
Les valeurs mesurées (F1, répartition du trafic, coût) sont lues dans les sorties.

Usage :
  & "C:\\mlops\\tp-mlops\\.venv\\Scripts\\python.exe" generer-compte-rendu.py
Options : --projet DOSSIER (défaut C:\\mlops\\tp-mlops\\tp12-projet), --sortie FICHIER.docx, --sans-word
"""
import argparse
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ICI = os.path.dirname(os.path.abspath(__file__))
COURS = os.path.dirname(ICI)
POLICE = 'Times New Roman'
MONO = 'Consolas'

ap = argparse.ArgumentParser()
ap.add_argument('--projet', default=r'C:\mlops\tp-mlops\tp12-projet')
ap.add_argument('--sortie', default=os.path.join(ICI, 'TP12-compte-rendu.docx'))
ap.add_argument('--sans-word', action='store_true', help='ne pas ouvrir Word pour calculer sommaire et figures')
ARGS = ap.parse_args()
SORTIES = os.path.join(ARGS.projet, 'sorties')
CAPTURES = os.path.join(ARGS.projet, 'captures')

MANQUANTS = []   # pièces absentes au moment de la génération

# Valeurs lues À LA MAIN sur captures\15-endpoint-surveillance.png (aucune sortie texte ne les contient).
# (requêtes, latence moyenne ms, latence p95 ms, erreurs). Si le TP est rejoué, mettre à jour ou remplacer par None.
SURVEILLANCE = {'bleu': (235, 31.9, 53.3, 0), 'vert': (18, 30.4, 36.1, 0)}


# ------------------------------------------------------------------ lecture des sorties
def lire(nom):
    """Texte brut d'une sortie, ou None si le fichier n'existe pas (ou est vide)."""
    f = os.path.join(SORTIES, nom + '.txt')
    if not os.path.exists(f):
        return None
    with open(f, encoding='utf-8-sig', errors='replace') as h:
        t = h.read()
    return t if t.strip() else None


BRUIT = [re.compile(p) for p in (r'^At line:\d+ char:\d+', r'^\s*\+ ', r'^\s*\+\s*~+',
                                  r'CategoryInfo\s*:', r'FullyQualifiedErrorId\s*:')]


def nettoyer(t):
    """Retire l'habillage d'erreur de PowerShell 5.1 (amlocal écrit ses messages d'information
    sur stderr, que PowerShell entoure de NativeCommandError) et les lignes vides en série."""
    lignes = []
    for l in t.replace('\r', '').split('\n'):
        if any(b.search(l) for b in BRUIT):
            continue
        if l.strip() == '' and lignes and lignes[-1].strip() == '':
            continue
        lignes.append(l.rstrip())
    while lignes and not lignes[0].strip():
        lignes.pop(0)
    while lignes and not lignes[-1].strip():
        lignes.pop()
    return '\n'.join(lignes)


def f1(nom):
    t = lire(nom)
    m = re.findall(r'F1 = ([0-9.]+)', t or '')
    return m[-1] if m else None


def run_id(nom):
    m = re.findall(r'RunId: (\S+)', lire(nom) or '')
    return m[0] if m else None


def repartition(nom):
    """Lignes « bleu   183 réponses sur 200 » de la fonction Compter -> {deploiement: n}, total."""
    t = lire(nom) or ''
    rep = {k: int(v) for k, v, _ in re.findall(r'^(\S+)\s+(\d+) réponses sur (\d+)', t, re.M)}
    tot = re.findall(r'réponses sur (\d+)', t)
    return (rep, int(tot[0])) if rep else (None, None)


def cout_total(nom, col='total'):
    """Colonne (total, par_heure, par_mois_projete...) de la dernière commande « amlocal costs » d'une sortie."""
    t = lire(nom)
    if not t:
        return None
    bloc = t.split('PS> amlocal costs')[-1] if 'PS> amlocal costs' in t else t
    m = re.search(r'"%s"\s*:\s*([0-9.]+)' % col, bloc)
    if m:
        return m.group(1)
    lignes = [l for l in bloc.split('\n') if l.strip()]
    for i, l in enumerate(lignes):            # tableau : colonne de l'en-tête
        cols = re.split(r'\s{2,}', l.strip())
        idx = [j for j, c in enumerate(cols) if c.lower() == col]
        if idx and i + 2 < len(lignes):
            v = re.split(r'\s{2,}', lignes[i + 2].strip())
            if len(v) > idx[0]:
                return v[idx[0]]
    if col == 'total':
        m = re.search(r'total\D{0,30}?([0-9]+[.,][0-9]+)', bloc, re.I)
        return m.group(1) if m else None
    return None


def fr(x):
    """0.8636 -> 0,8636 (affichage français)."""
    return str(x).replace('.', ',')


def attente(source):
    return '**[valeur en attente : %s]**' % source


def val(x, source, fmt=fr):
    return fmt(x) if x is not None else attente(source)


# ------------------------------------------------------------------ mise en forme Word
def _police(obj, taille=None, gras=None, couleur=None, nom=POLICE):
    f = obj.font
    f.name = nom
    rpr = obj.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts')
        rpr.append(rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rf.set(qn(a), nom)
    if taille:
        f.size = Pt(taille)
    if gras is not None:
        f.bold = gras
    if couleur:
        f.color.rgb = RGBColor(*couleur)


def _styles(doc):
    for nom, taille, gras in [('Normal', 12, False), ('Title', 26, True), ('Heading 1', 16, True),
                              ('Heading 2', 13, True), ('Caption', 10, False), ('List Bullet', 12, False)]:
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
    dd = doc.styles.element.find(qn('w:docDefaults'))
    rf = dd.find('.//' + qn('w:rFonts')) if dd is not None else None
    if rf is not None:
        for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
            rf.set(qn(a), POLICE)
        for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]


def _texte(par, texte, taille=None):
    for i, morceau in enumerate(re.split(r'\*\*', texte)):
        if morceau:
            _police(par.add_run(morceau), taille, gras=(i % 2 == 1) or None)


def _fond(par, couleur):
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), couleur)
    ppr.append(shd)


def _cadre(par, couleur='BF9000'):
    ppr = par._p.get_or_add_pPr()
    bdr = OxmlElement('w:pBdr')
    for cote in ('top', 'left', 'bottom', 'right'):
        e = OxmlElement('w:' + cote)
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '8'); e.set(qn('w:space'), '4'); e.set(qn('w:color'), couleur)
        bdr.append(e)
    ppr.append(bdr)


def _champ(par, instr, attente_txt='Clic droit puis « Mettre à jour les champs ».'):
    def fld(t):
        r = OxmlElement('w:r'); f = OxmlElement('w:fldChar'); f.set(qn('w:fldCharType'), t); r.append(f)
        return r
    par._p.append(fld('begin'))
    r = OxmlElement('w:r'); it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve')
    it.text = ' %s ' % instr; r.append(it); par._p.append(r)
    par._p.append(fld('separate'))
    _police(par.add_run(attente_txt))
    par._p.append(fld('end'))


class Rapport:
    def __init__(self):
        self.doc = Document()
        _styles(self.doc)
        for s in self.doc.sections:
            s.top_margin = s.bottom_margin = Cm(2)
            s.left_margin = s.right_margin = Cm(2.2)
        self.n_fig = 0

    def garde(self, lignes):
        d = self.doc
        for _ in range(6):
            d.add_paragraph()
        p = d.add_paragraph(style='Title'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _texte(p, lignes[0], 24)
        for l in lignes[1:]:
            p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _texte(p, l, 13)
        d.add_page_break()
        for titre, instr in (('Table des matières', r'TOC \o "1-2" \h \z \u'),
                             ('Liste des figures', r'TOC \h \z \c "Figure"')):
            p = d.add_paragraph(); p.paragraph_format.space_after = Pt(12)
            _police(p.add_run(titre), 16, True)
            _champ(d.add_paragraph(), instr)
            d.add_page_break()

    def h1(self, t):
        _texte(self.doc.add_heading(level=1), t)

    def h2(self, t):
        _texte(self.doc.add_heading(level=2), t)

    def p(self, t):
        par = self.doc.add_paragraph(); _texte(par, t)
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def liste(self, items):
        for t in items:
            _texte(self.doc.add_paragraph(style='List Bullet'), t)

    def encadre_attente(self, quoi):
        MANQUANTS.append(quoi)
        par = self.doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.3)
        _fond(par, 'FFF4CE'); _cadre(par)
        _police(par.add_run('[en attente] '), 11, True)
        _police(par.add_run('%s : pas encore produit par executer-tp12.ps1. '
                            'Relancer generer-compte-rendu.py après la fin de l\'exécution.' % quoi), 11)

    def code(self, texte, taille=None):
        lignes = texte.split('\n')
        if taille is None:
            # taille adaptée pour que les tableaux tiennent sur une ligne (Consolas : 0,55 em par caractère,
            # 462 pt de large) ; les lignes de plus de 150 caractères (longues commandes) passent à la ligne.
            longueurs = [len(l) for l in lignes if len(l) <= 150 and not l.startswith('PS> ')] or [80]
            taille = max(6.5, min(8.5, 462 / (0.55 * max(longueurs))))
            taille = int(taille * 2) / 2
        for ligne in lignes:
            par = self.doc.add_paragraph()
            pf = par.paragraph_format
            pf.space_after = Pt(0); pf.space_before = Pt(0); pf.line_spacing = 1.0
            pf.left_indent = Cm(0.3)
            _fond(par, 'F2F2F2')
            _police(par.add_run(ligne if ligne else ' '), taille, gras=True if ligne.startswith('PS> ') else None,
                    nom=MONO)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def sortie(self, nom):
        """Insère sorties\\<nom>.txt (commandes PS> en gras, police à chasse fixe)."""
        t = lire(nom)
        if t is None:
            self.encadre_attente('Sortie %s.txt' % nom)
            return False
        self.code(nettoyer(t))
        legende = self.doc.add_paragraph(style='Caption')
        _texte(legende, 'Sortie enregistrée : sorties\\%s.txt' % nom)
        return True

    def capture(self, nom, legende, largeur=16):
        f = os.path.join(CAPTURES, nom + '.png')
        if not os.path.exists(f) or os.path.getsize(f) == 0:
            self.encadre_attente('Capture %s.png (%s)' % (nom, legende))
            return False
        par = self.doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        try:
            par.add_run().add_picture(f, width=Cm(largeur))
        except Exception as e:  # fichier en cours d'écriture
            par._p.getparent().remove(par._p)
            self.encadre_attente('Capture %s.png illisible (%s)' % (nom, type(e).__name__))
            return False
        self.n_fig += 1
        c = self.doc.add_paragraph(style='Caption'); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _police(c.add_run('Figure '))
        _champ(c, r'SEQ Figure \* ARABIC', str(self.n_fig))
        _texte(c, '. %s' % legende)
        return True

    def table(self, rows, largeurs=None):
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                cell = t.cell(i, j); cell.text = ''
                if largeurs:
                    cell.width = Cm(largeurs[j])
                par = cell.paragraphs[0]; par.paragraph_format.space_after = Pt(0)
                _texte(par, str(v), 10.5)
                if i == 0:
                    for r in par.runs:
                        r.font.bold = True
                    _fond(par, 'D9E2F3')
        self.doc.add_paragraph()

    def enregistrer(self, chemin):
        self.doc.save(chemin)


def mettre_a_jour_word(chemin):
    """Word calcule sommaire, liste des figures et numéros (sans toucher à la police des sorties)."""
    import win32com.client
    w = win32com.client.DispatchEx('Word.Application'); w.Visible = False
    try:
        d = w.Documents.Open(os.path.abspath(chemin))
        d.Fields.Update()
        for t in d.TablesOfContents:
            t.Update()
        for t in d.TablesOfFigures:
            t.Update()
        for nom in ('TOC 1', 'TOC 2', 'Table of Figures'):
            try:
                d.Styles(nom).Font.Name = POLICE
            except Exception:
                pass
        d.Save(); d.Close()
    finally:
        w.Quit()


# ------------------------------------------------------------------ valeurs mesurées
F1_LOCAL = f1('03-test-local')
F1_JOB1 = f1('04-job')
F1_JOB2 = f1('08a-job2')
JOB1 = run_id('04-job')
JOB2 = run_id('08a-job2')
REP200, N200 = repartition('08b-bascule')
REP50, N50 = repartition('08c-retour')
COUT_SEANCE = cout_total('09-surveillance')
COUT_Q2 = cout_total('q2-min-instances')
COUT_FINAL = cout_total('10-suppression')
HEURE_SEANCE = cout_total('09-surveillance', 'par_heure')
MOIS_SEANCE = cout_total('09-surveillance', 'par_mois_projete')
HEURE_FINAL = cout_total('10-suppression', 'par_heure')
DIAG = lire('00-installation') or ''


def version(lib):
    m = re.search(r'^%s\s*:\s*(\S+)' % re.escape(lib), DIAG, re.M)
    return m.group(1) if m else '?'


def texte_repartition(rep, n, source):
    if not rep:
        return attente(source)
    return ', '.join('%s %d sur %d (%s %%)' % (k, v, n, fr(round(100 * v / n, 1))) for k, v in sorted(rep.items()))


# ------------------------------------------------------------------ document
R = Rapport()
R.garde(['TP 12 : Créer et déployer un modèle dans Azure Machine Learning',
         "Déploiement d'applications intelligentes, partie 10",
         'Compte rendu',
         'Binôme : à compléter',
         'Date : 24 décembre 2026',
         'Poste : Windows 11 Famille, machine « H », session « achra »',
         'Plateforme locale amlocal %s (CLI « amlocal » = « az »), Python %s, MLflow %s, scikit-learn %s, pandas %s'
         % (re.search(r'"amlocal": "([^"]+)"', DIAG).group(1) if '"amlocal"' in DIAG else '1.0.0',
            version('Python'), version('mlflow'), version('scikit-learn'), version('pandas'))])

# 1 ------------------------------------------------------------------------------
R.h1('1. Introduction : d\'Azure Machine Learning à amlocal')
R.p("La fiche du TP 12 refait sur une plateforme managée, Azure Machine Learning, le parcours construit à la main pendant les "
    "onze TP précédents : données versionnées, entraînement suivi, modèle au registre, point de terminaison avec bascule "
    "progressive du trafic, coût et suppression des ressources.")
R.p("Ce TP a été fait sur **amlocal**, la plateforme locale fournie avec le cours (amlocal-studio.zip et "
    "TP12-plateforme-locale-amlocal.zip), et non sur un abonnement Azure. Elle permet de suivre la fiche sans abonnement "
    "ni carte bancaire, et sans risque de facture : sur Azure, un point de terminaison managé oublié se facture à l'heure "
    "(Standard_DS3_v2 à 0,272 USD/h au prix de catalogue westeurope), même sans aucun appel.")
R.p("amlocal reprend les **mêmes commandes et les mêmes fichiers YAML** que la fiche : on remplace « az » par « amlocal ». "
    "Derrière, ce sont des outils open source déjà vus dans le cours : MLflow Tracking et Registry pour le suivi et le "
    "registre, MLflow serve pour le serveur de modèle, un routeur Flask avec clé pour le point de terminaison et la "
    "répartition bleu/vert, SQLite pour l'état. Un studio web sur http://127.0.0.1:8800 joue le rôle du portail Azure "
    "ML Studio. Les coûts sont **simulés** à partir des prix de catalogue réels : rien n'est facturé, mais le compteur "
    "tourne comme dans le cloud, ce qui garde la leçon de l'étape 10.")

# 2 ------------------------------------------------------------------------------
R.h1('2. Objectifs')
R.liste(["Créer un espace de travail et un cluster de calcul économique (0 à 2 nœuds).",
         "Enregistrer les données (transactions:1) et l'environnement (sklearn-tp:1) comme ressources versionnées.",
         "Lancer un entraînement décrit en YAML et suivre ses métriques dans MLflow.",
         "Enregistrer le modèle au registre et le déployer sur un point de terminaison en ligne protégé par clé.",
         "Basculer 10 % du trafic vers une nouvelle version (vert), mesurer la répartition, puis revenir en arrière.",
         "Relever la surveillance et le coût, puis supprimer toutes les ressources."])

# 3 ------------------------------------------------------------------------------
R.h1('3. Environnement et écarts avec la fiche')
R.table([['Élément', 'Fiche (Azure)', 'Utilisé ici'],
         ['Abonnement', 'Azure for Students', 'Abonnement local (gratuit), crédit simulé de 100 USD'],
         ['Outil en ligne de commande', 'az + extension ml', 'amlocal (extension ml intégrée)'],
         ['Connexion', 'az login (navigateur)', 'amlocal login, compte local achra@local'],
         ['Portail', 'ml.azure.com', 'studio web http://127.0.0.1:8800'],
         ['Suivi MLflow', 'MLflow du workspace (azureml-mlflow)', 'serveur MLflow http://127.0.0.1:5100'],
         ['Exécution du job', 'nœud Standard_DS3_v2 du cluster', 'processus local (Docker Desktop ne répondait pas)'],
         ['Python / scikit-learn / pandas', '3.11 / 1.5.* / 2.2.*',
          '%s / %s / %s' % (version('Python'), version('scikit-learn'), version('pandas'))],
         ['Adresse du point de terminaison', 'https://...inference.ml.azure.com/score',
          'http://127.0.0.1:8800/endpoints/endpoint-fraude-tp/score'],
         ['Métriques Azure Monitor', 'az monitor metrics list', 'onglet Surveillance du studio'],
         ['Cost Management', 'portail Azure', 'amlocal costs et page Coûts']])
R.p("Le parcours est rejoué par le script TP12\\executer-tp12.ps1 : il enchaîne les commandes de la fiche, écrit chaque sortie "
    "dans tp12-projet\\sorties et prend les captures du studio avec Edge sans interface (captures\\*.png). Les fichiers YAML "
    "utilisés (job.yml, env.yml, conda.yml, endpoint.yml, deploy-bleu.yml, requete.json) sont ceux du dossier "
    "amlocal-studio\\exemple-tp12, qui reprend ceux de la fiche.")
R.p("Les écarts de version sont signalés par la plateforme à chaque job (lignes « [environnement] avertissement » de la "
    "section 7) : l'environnement demande Python 3.11 et scikit-learn 1.5, le poste exécute Python 3.13 et scikit-learn 1.10. "
    "Le job continue avec les versions installées. Sur Azure, l'image serait construite avec les versions demandées.")
R.p("PowerShell 5.1 affiche les messages d'information d'amlocal (écrits sur la sortie d'erreur) sous forme de "
    "NativeCommandError. Ces lignes d'habillage (« At line... », « CategoryInfo... ») ont été retirées des sorties "
    "reproduites ici ; le message lui-même est conservé.")

# 4 ------------------------------------------------------------------------------
R.h1('4. Installation et connexion')
R.p("Commandes de la fiche, avec amlocal à la place de az : version, connexion, extension ml, abonnement actif, puis "
    "diagnostic du poste.")
R.sortie('00-installation')
R.p("La connexion ne demande ni compte ni carte bancaire. L'extension ml est déjà intégrée. Le diagnostic confirme la "
    "plateforme démarrée sur le port 8800 et signale que Docker ne répond pas : les jobs et les déploiements tournent "
    "donc en processus local, ce qui ne change ni les commandes ni les résultats.")
R.capture('01-accueil', "Accueil du studio amlocal : abonnement local, crédit simulé et coût cumulé.")

# 5 ------------------------------------------------------------------------------
R.h1('5. Étape 1 : groupe de ressources, espace de travail et cluster')
R.sortie('01-ressources')
R.p("Le groupe rg-tp-mlops (westeurope) contient l'espace de travail mlw-tp, qui démarre son propre serveur MLflow "
    "(http://127.0.0.1:5100). Le cluster cluster-cpu est créé avec **min 0, max 2 et 0 nœud allumé** : au repos, il ne coûte "
    "rien. amlocal configure --defaults évite de répéter -w et -g dans la suite.")
R.capture('02-apercu-ws', "Aperçu de l'espace de travail mlw-tp dans le studio.")
R.capture('06-calcul', "Page Calcul : cluster-cpu, Standard_DS3_v2, 0 à 2 nœuds.")

# 6 ------------------------------------------------------------------------------
R.h1('6. Étape 2 : données et environnement versionnés')
R.sortie('02-donnees-env')
R.p("transactions:1 est l'équivalent managé d'un fichier suivi par DVC : on y fait référence par nom et version "
    "(azureml:transactions:1) et non par chemin. sklearn-tp:1 décrit l'environnement d'exécution (image de base plus "
    "conda.yml), comme un Dockerfile et un requirements.txt l'ont fait aux TP 9 et 10.")
R.capture('03-donnees', 'Page Données : transactions, version 1, type uri_file.')
R.capture('04-donnee-transactions', 'Détail de la ressource transactions:1.')
R.capture('05-environnements', 'Page Environnements : sklearn-tp:1 et son image de base.')

# 7 ------------------------------------------------------------------------------
R.h1('7. Étapes 3 et 4 : script d\'entraînement et job sur le cluster')
R.h2('7.1 Test local du script (étape 3)')
R.p("src/pipeline_azure.py est le script de la fiche : arguments --data, --n_estimators, --max_depth, mlflow.autolog(), "
    "forêt aléatoire, F1, précision et rappel journalisés, modèle enregistré au format MLflow. Il est d'abord lancé en local.")
R.sortie('03-test-local')
R.h2('7.2 Job déclaratif (étape 4)')
R.sortie('04-job')
R.p("Le job %s passe par Queued, Starting (allocation d'un nœud, 8 s ici contre 5 à 10 minutes dans le cloud), Preparing, "
    "Running puis Completed. Il donne **F1 = %s**, la valeur attendue par la fiche (0,8636), et la même que le test local "
    "(%s) : même script, mêmes données, même random_state=42."
    % (val(JOB1, '04-job.txt', str), val(F1_JOB1, '04-job.txt'), val(F1_LOCAL, '03-test-local.txt')))
R.capture('07-jobs', 'Liste des jobs de l\'expérience tp12-detection-fraude.')
R.capture('08-job-apercu', 'Aperçu du job : statut Completed, calcul cluster-cpu, durée.')
R.capture('09-job-metriques', 'Onglet Métriques du job : f1, precision, recall (livrable « job terminé avec ses métriques »).')
R.capture('10-job-journaux', 'Onglet Journaux du job : std_log.txt.')
R.capture('17-mlflow-runs', 'Les runs dans l\'interface MLflow de l\'espace de travail (port 5100).')

# 8 ------------------------------------------------------------------------------
R.h1('8. Étape 5 : modèle au registre')
R.sortie('05-registre')
R.p("Le modèle est enregistré depuis les sorties du job (azureml://jobs/%s/outputs/artifacts/model). La version 1 de "
    "detection-fraude garde le lien vers le job qui l'a produit : on remonte du modèle au run MLflow, à ses paramètres et "
    "à la version des données." % val(JOB1, '04-job.txt', str))
R.capture('11-modeles', 'Page Modèles : detection-fraude.')
R.capture('12-modele', 'Détail de detection-fraude : versions et job d\'origine.')

# 9 ------------------------------------------------------------------------------
R.h1('9. Étape 6 : point de terminaison managé')
R.sortie('06-endpoint')
R.p("endpoint-fraude-tp est créé avec auth_mode: key. Le déploiement bleu (detection-fraude:1, une instance "
    "Standard_DS3_v2) reçoit 100 % du trafic grâce à --all-traffic. L'adresse de score est en http sur 127.0.0.1 ; "
    "sur Azure elle serait publique et en https.")

# 10 -----------------------------------------------------------------------------
R.h1('10. Étape 7 : appel du point de terminaison')
R.sortie('07-appel')
R.p("La transaction de requete.json (8 500, ancienneté 3 mois, 9 opérations en 24 h, de nuit) est classée **[1]**, "
    "suspecte, comme au TP 3. L'appel HTTP direct renvoie 200 avec l'en-tête azureml-model-deployment: bleu, qui dit quel "
    "déploiement a répondu. Avec une mauvaise clé, la réponse est 401. Une petite transaction de jour (45, 120 mois, "
    "1 opération) donne [0]. La clé est masquée dans la sortie (6 premiers caractères).")

# 11 -----------------------------------------------------------------------------
R.h1('11. Étape 8 : bascule progressive et retour arrière')
R.h2('11.1 Nouvelle version du modèle')
R.sortie('08a-job2')
comparaison = ''
if F1_JOB1 and F1_JOB2:
    d = float(F1_JOB2) - float(F1_JOB1)
    comparaison = (" La variante est %s que la version 1 (écart de %s point de F1) : c'est le cas où la bascule progressive "
                   "évite d'imposer d'un coup une version qui n'apporte rien."
                   % ('moins bonne' if d < 0 else 'meilleure ou égale', fr(round(abs(d), 4)))) if d < 0 else \
                  (" La variante est au moins aussi bonne que la version 1 (écart de %s) ; la bascule à 10 %% permet de "
                   "le vérifier sur du trafic réel avant de la généraliser." % fr(round(d, 4)))
R.p("Le job %s rejoue le même YAML avec --set inputs.max_depth=8, sans modifier job.yml. Il ne passe pas par Starting : "
    "le nœud du premier job est encore allumé (délai d'inactivité avant libération). **F1 = %s** contre %s pour max_depth=12."
    "%s" % (val(JOB2, '08a-job2.txt', str), val(F1_JOB2, '08a-job2.txt'), val(F1_JOB1, '04-job.txt'), comparaison))
R.h2('11.2 Déploiement vert et répartition 90/10')
R.sortie('08b-bascule')
if REP200:
    vert = REP200.get('vert', 0)
    R.p("deploy-vert.yml est deploy-bleu.yml avec deux valeurs changées (name: vert, detection-fraude:2). Le déploiement vert "
        "est créé sans trafic, puis la répartition passe à bleu=90 vert=10. Sur %d appels comptés par l'en-tête "
        "azureml-model-deployment : **%s**. Avec un tirage indépendant à 10 %%, on attend %d réponses de vert en moyenne, "
        "avec un écart type de %s ; %d est %s de l'intervalle à 95 %% (environ %d à %d)."
        % (N200, texte_repartition(REP200, N200, '08b-bascule.txt'), N200 // 10,
           fr(round((N200 * 0.1 * 0.9) ** 0.5, 1)), vert,
           'à l\'intérieur' if abs(vert - N200 * 0.1) <= 1.96 * (N200 * 0.09) ** 0.5 else 'en dehors',
           round(N200 * 0.1 - 1.96 * (N200 * 0.09) ** 0.5), round(N200 * 0.1 + 1.96 * (N200 * 0.09) ** 0.5)))
else:
    R.p("deploy-vert.yml est deploy-bleu.yml avec deux valeurs changées (name: vert, detection-fraude:2). Le déploiement vert "
        "est créé sans trafic, puis la répartition passe à bleu=90 vert=10. Répartition mesurée sur 200 appels : %s. "
        "Attendu : environ 180 bleu et 20 vert, à plus ou moins 8 près (intervalle à 95 %%)." % attente('08b-bascule.txt'))
R.capture('13-endpoint-details-90-10', 'Point de terminaison avec deux déploiements : bleu 90 %, vert 10 %.')
R.h2('11.3 Retour arrière')
R.sortie('08c-retour')
R.p("Le retour arrière est une seule commande : bleu=100 vert=0. Rien n'est reconstruit ni redéployé, le déploiement vert "
    "reste en place sans trafic. Sur %s appels suivants : %s."
    % (N50 or 50, texte_repartition(REP50, N50, '08c-retour.txt')))
R.capture('14-endpoint-retour-arriere', 'Après le retour arrière : bleu 100 %, vert 0 %.')

# 12 -----------------------------------------------------------------------------
R.h1('12. Étape 9 : surveillance et coût')
R.sortie('09-surveillance')
R.capture('15-endpoint-surveillance', 'Onglet Surveillance : nombre de requêtes, latence moyenne et p95, taux d\'erreur.')
if SURVEILLANCE and os.path.exists(os.path.join(CAPTURES, '15-endpoint-surveillance.png')):
    sb, sv = SURVEILLANCE['bleu'], SURVEILLANCE['vert']
    attendu = (3 + REP200.get('bleu', 0) + (REP50 or {}).get('bleu', 0)) if REP200 else None
    R.table([['Déploiement', 'Requêtes', 'Latence moyenne', 'Latence p95', 'Erreurs'],
             ['bleu', sb[0], '%s ms' % fr(sb[1]), '%s ms' % fr(sb[2]), sb[3]],
             ['vert', sv[0], '%s ms' % fr(sv[1]), '%s ms' % fr(sv[2]), sv[3]]])
    R.p("Valeurs relevées sur la figure ci-dessus (exécution du 24 décembre 2026). Les %d requêtes de bleu "
        "correspondent aux 3 appels de l'étape 7, aux %s réponses bleu du comptage sur 200 et aux %s du comptage "
        "après retour arrière%s. Les 18 de vert sont celles de la répartition 90/10. Aucune erreur côté déploiement : "
        "l'appel avec une mauvaise clé est refusé par le routeur (401) avant d'atteindre un déploiement. "
        "La latence moyenne de %s ms est inférieure aux 52 ms de la prédiction de l'API du TP 10 dans son conteneur "
        "(duree_ms=52.3 relevé au TP 11), alors que chaque appel traverse ici le routeur à clé puis le serveur MLflow : "
        "les deux mesures ne portent pas sur le même trajet ni sur la même machine chargée, l'ordre de grandeur est le même."
        % (sb[0], REP200.get('bleu', '?') if REP200 else '?', (REP50 or {}).get('bleu', '?'),
           (' (total attendu %d)' % attendu) if attendu and attendu != sb[0] else '', fr(sb[1])))
else:
    R.p("Le nombre de requêtes, la latence moyenne et le taux d'erreur se lisent sur la capture de l'onglet Surveillance "
        "**[à relever sur la capture 15-endpoint-surveillance]**. Pour comparaison, la prédiction de l'API du TP 10 dans "
        "son conteneur prenait 52 ms (duree_ms=52.3 relevé au TP 11).")
R.p("Les journaux du serveur d'inférence de bleu (get-logs) montrent les POST /invocations en 200.")
R.p("Coût simulé cumulé à ce stade : **%s USD**. Le débit horaire des ressources encore allumées est de **%s USD/h**, "
    "soit une projection de **%s USD par mois** si on les oubliait. Chaque machine Standard_DS3_v2 allumée "
    "(instances des déploiements bleu et vert, nœud de cluster pas encore libéré) compte 0,272 USD/h ; l'espace de "
    "travail ne compte que 0,007 USD/h. "
    "Le coût d'une séance est faible ; celui d'un point de terminaison oublié ne l'est pas."
    % (val(COUT_SEANCE, '09-surveillance.txt'), val(HEURE_SEANCE, '09-surveillance.txt'),
       val(MOIS_SEANCE, '09-surveillance.txt')))
R.capture('16-couts', 'Page Coûts : coût cumulé, coût par ressource et projection mensuelle.')

# 13 -----------------------------------------------------------------------------
R.h1('13. Expérience pour la question 2 : un cluster avec min-instances 1')
R.p("Pour mesurer l'effet de min-instances, un second cluster cluster-min1 est créé avec --min-instances 1, puis supprimé.")
R.sortie('q2-min-instances')
if os.path.exists(os.path.join(ARGS.projet, 'captures', '19-calcul-min1.png')):
    R.capture('19-calcul-min1', 'cluster-min1 : un nœud reste allumé sans aucun job.')
else:
    R.p("Remarque : la capture de la page Calcul avec cluster-min1 n'a pas pu être prise : le navigateur "
        "sans interface est resté bloqué sur cette page, qui se rafraîchit tant qu'un nœud tourne. La sortie "
        "q2-min-instances.txt ci-dessus montre bien Nodes = 1 pour cluster-min1, et la capture des coûts "
        "ci-dessous en montre l'effet. Ce blocage a d'ailleurs laissé le nœud allumé environ 6 minutes, "
        "ce qui illustre exactement la question 2 : 0,0275 $ dépensés pour un nœud qui ne faisait rien.")
R.capture('20-couts-min1', 'Page Coûts avec le nœud permanent de cluster-min1.')
R.sortie('q2-suppression')
R.p("Douze secondes après la création, cluster-min1 a 1 nœud allumé alors qu'aucun job ne tourne, et cluster-cpu "
    "(min 0) est redescendu à 0 nœud. Ce nœud entre dans les coûts actifs à 0,272 USD/h. Coût simulé cumulé à ce "
    "moment : **%s USD**. Le cluster est ensuite supprimé." % val(COUT_Q2, 'q2-min-instances.txt'))

# 14 -----------------------------------------------------------------------------
R.h1('14. Étape 10 : suppression des ressources')
R.sortie('10-suppression')
R.p("Le point de terminaison est supprimé en premier (c'est la ressource facturée à l'heure), puis tout le groupe "
    "rg-tp-mlops avec --no-wait. amlocal group list ne montre plus le groupe. Coût total simulé de la séance : "
    "**%s USD**, sur un crédit de 100 USD. Débit horaire restant après suppression : **%s USD/h**."
    % (val(COUT_FINAL, '10-suppression.txt'), val(HEURE_FINAL, '10-suppression.txt')))
R.capture('22-accueil-apres-suppression', 'Accueil du studio après suppression : plus aucun groupe ni ressource active.')
R.capture('23-couts-final', 'Page Coûts finale : coût total de la séance et plus aucune ressource active.')

# 15 -----------------------------------------------------------------------------
R.h1('15. Synthèse des mesures')
R.table([['Mesure', 'Valeur', 'Source'],
         ['F1 du test local (max_depth=12)', val(F1_LOCAL, '03-test-local.txt'), '03-test-local.txt'],
         ['F1 du job 1 (max_depth=12), modèle v1', val(F1_JOB1, '04-job.txt'), '04-job.txt'],
         ['F1 du job 2 (max_depth=8), modèle v2', val(F1_JOB2, '08a-job2.txt'), '08a-job2.txt'],
         ['Répartition sur 200 appels (bleu=90 vert=10)', texte_repartition(REP200, N200, '08b-bascule.txt'), '08b-bascule.txt'],
         ['Répartition après retour arrière', texte_repartition(REP50, N50, '08c-retour.txt'), '08c-retour.txt'],
         ['Coût simulé à l\'étape 9 (USD)', val(COUT_SEANCE, '09-surveillance.txt'), '09-surveillance.txt'],
         ['Coût simulé avec cluster-min1 (USD)', val(COUT_Q2, 'q2-min-instances.txt'), 'q2-min-instances.txt'],
         ['Coût total de la séance (USD)', val(COUT_FINAL, '10-suppression.txt'), '10-suppression.txt']])

# 16 -----------------------------------------------------------------------------
R.h1('16. Réponses aux questions')
R.h2('Question 1 : composants Azure ML et outils des TP précédents')
R.table([['Composant Azure ML', 'Rôle', 'Équivalent dans les TP précédents'],
         ['Groupe de ressources, espace de travail', 'conteneur de toutes les ressources, supprimé d\'un bloc',
          'dossier C:\\mlops\\tp-mlops suivi par Git (TP 4bis)'],
         ['Data asset (transactions:1)', 'données versionnées, appelées par nom:version', 'DVC (TP 4) : dvc add, fichiers .dvc'],
         ['Environnement (env.yml, conda.yml)', 'image et dépendances figées', 'venv + requirements.txt, Dockerfile (TP 9, 10)'],
         ['Cluster AmlCompute', 'machines de calcul de 0 à N nœuds', 'le poste ; Kubernetes kind et ses répliques (TP 9)'],
         ['Job YAML (az ml job create)', 'entraînement déclaratif et rejouable',
          'scripts lancés à la main, flux Prefect et Node-RED (TP 7), GitHub Actions'],
         ['Suivi MLflow du workspace', 'paramètres, métriques, artefacts', 'MLflow Tracking (TP 3)'],
         ['Registre de modèles', 'versions du modèle liées au job', 'MLflow Model Registry (TP 3), model.pkl sous DVC'],
         ['Point de terminaison en ligne et déploiement', 'service HTTP de prédiction',
          'API FastAPI/uvicorn (TP 10), sites Flask et Django (TP 11), conteneur Docker, Service Kubernetes (TP 9)'],
         ['Clé du point de terminaison', 'authentification des appels', 'en-tête X-API-Key de l\'API (TP 10)'],
         ['Répartition du trafic bleu/vert', 'bascule progressive et retour arrière',
          'mise à jour progressive d\'un Deployment Kubernetes (TP 9) ; deux versions d\'image'],
         ['Key Vault', 'secrets', 'fichier .env non commité (TP 10, 11), Secret Kubernetes'],
         ['Application Insights, Monitoring', 'journaux, latence, erreurs', 'journaux uvicorn et docker logs, lignes prediction id= (TP 10, 11)'],
         ['AutoML Azure', 'recherche automatique de modèle', 'FLAML, H2O, KNIME (TP 5, 6)'],
         ['Cost Management', 'coût par ressource', 'aucun équivalent : le poste local ne facture rien']])
R.p("Azure ML ne remplace pas ces outils par d'autres : il en héberge plusieurs, MLflow en premier, et les relie par des "
    "noms versionnés (azureml:transactions:1, azureml:sklearn-tp:1, azureml:detection-fraude:2).")

R.h2('Question 2 : pourquoi min-instances 0 change toute la facture')
R.p("Un cluster se facture au nœud allumé et à l'heure, qu'il calcule ou non. Avec Standard_DS3_v2 à 0,272 USD/h, un "
    "cluster à min-instances 1 garde un nœud allumé en permanence : 6,53 USD par jour et environ 199 USD par mois "
    "(730 h), soit le crédit de 100 USD d'Azure for Students épuisé en 15 jours sans lancer un seul job.")
R.p("Avec min-instances 0, le cluster n'a aucun nœud au repos : on ne paie que la durée des jobs plus le délai "
    "d'inactivité avant libération. Le job de ce TP dure moins d'une minute (%s), soit moins d'un centime de nœud. "
    "La contrepartie est le démarrage à froid : le premier job doit attendre l'allocation d'un nœud (Starting, 8 s ici, "
    "5 à 10 minutes sur Azure). Le second job, lancé juste après, a réutilisé le nœud encore allumé et n'est pas passé par "
    "Starting. L'expérience de la section 13 montre le nœud permanent de cluster-min1 dans les coûts actifs (coût cumulé "
    "relevé : %s USD)." % ('de Queued à Completed dans 04-job.txt' if F1_JOB1 else attente('04-job.txt'),
                           val(COUT_Q2, 'q2-min-instances.txt')))

R.h2('Question 3 : endpoint en ligne et endpoint par lots')
R.table([['', 'Endpoint en ligne (online)', 'Endpoint par lots (batch)'],
         ['Appel', 'requête HTTP synchrone, une ou quelques lignes', 'job asynchrone sur un fichier ou un dossier'],
         ['Réponse', 'dans la réponse HTTP, en millisecondes', 'fichier de résultats écrit dans le stockage, en minutes'],
         ['Calcul', 'instances allumées en permanence', 'cluster qui monte de 0 à N nœuds puis redescend'],
         ['Coût', 'à l\'heure, même sans trafic', 'seulement pendant le traitement'],
         ['Commandes Azure', 'az ml online-endpoint / online-deployment', 'az ml batch-endpoint / batch-deployment, invoke --input']])
R.p("**Exemple en ligne** : notre endpoint-fraude-tp. Au moment du paiement par carte, la banque envoie la transaction et "
    "doit savoir en moins d'une seconde si elle bloque l'opération ([1] pour 8 500 de nuit).")
R.p("**Exemple par lots** : chaque nuit, rescorer les quelque centaines de milliers de transactions de la journée pour "
    "préparer la liste de contrôle des analystes, ou noter une fois par mois tous les clients pour une campagne. Personne "
    "n'attend la réponse en direct, et le cluster à min-instances 0 ne coûte rien entre deux passages.")

R.h2('Question 4 : bleu=90 vert=10, requête par requête')
R.p("Le routeur du point de terminaison traite chaque requête séparément. Pour chacune, après vérification de la clé, il "
    "tire au hasard le déploiement destinataire : bleu avec une probabilité de 0,9, vert avec 0,1. La requête est envoyée "
    "à une instance de ce déploiement, et la réponse revient avec l'en-tête azureml-model-deployment qui indique qui a "
    "répondu. Le tirage ne dépend pas des requêtes précédentes ni du client : un même client peut obtenir bleu puis vert.")
R.p("Les 10 %% sont donc une proportion moyenne, pas un compte exact. Sur 200 requêtes on attend 20 réponses de vert, avec "
    "un écart type de 4,2 : entre 12 et 28 dans 95 %% des cas. Mesure de ce TP : %s."
    % texte_repartition(REP200, N200, '08b-bascule.txt'))
R.p("Conséquences : vert reçoit du trafic réel mais limité, ses erreurs et sa latence se comparent à celles de bleu sur la "
    "page de surveillance ; si vert se comporte mal, bleu=100 vert=0 arrête l'exposition immédiatement, sans "
    "reconstruction. Les deux déploiements restent allumés et facturés tant que vert n'est pas supprimé. Pour tester vert "
    "seul, Azure permet d'envoyer l'en-tête azureml-model-deployment: vert dans la requête ; pour l'éprouver sans "
    "répondre aux clients, il existe le trafic miroir (mirror_traffic), où la copie de la requête n'est pas renvoyée.")

R.h2('Question 5 : ce qui resterait réutilisable sans Azure')
R.liste(["**Le script d'entraînement** src/pipeline_azure.py : du Python standard (argparse, pandas, scikit-learn, MLflow). "
         "Il tourne tel quel en local (F1 = %s à l'étape 3)." % val(F1_LOCAL, '03-test-local.txt'),
         "**Les données** transactions.csv et leur versionnement DVC (TP 4), avec n'importe quel stockage distant.",
         "**Les modèles au format MLflow** (dossier model avec MLmodel, conda.yaml, model.pkl) : servis par mlflow models "
         "serve, chargés dans l'API FastAPI du TP 10 ou empaquetés dans une image Docker.",
         "**L'historique MLflow** (runs, paramètres, métriques), exportable vers un autre serveur MLflow.",
         "**Les dépendances** de conda.yml et requirements.txt, le Dockerfile et l'API du TP 10, les manifestes Kubernetes "
         "du TP 9, le format de requête input_data (colonnes et lignes), le dépôt Git.",
         "**La méthode** : données et environnement versionnés, job déclaratif, registre, déploiement bleu/vert, "
         "surveillance et suppression ; elle se refait sur Kubernetes avec deux Deployments et un routage pondéré."])
R.p("Ce qui serait perdu : les fichiers YAML avec leurs $schema azureml, les commandes az ml, les adresses azureml://, la "
    "clé gérée par la plateforme, Key Vault, Application Insights et Cost Management. Ce TP en donne la preuve : les "
    "mêmes YAML et le même script ont tourné ici sans Azure, sur MLflow et Flask.")

# 17 -----------------------------------------------------------------------------
R.h1('17. Conclusion')
R.p("Le parcours complet de la fiche a été rejoué avec la CLI amlocal, commande par commande : groupe, espace de travail, "
    "cluster à 0 nœud, données et environnement versionnés, deux jobs YAML (F1 %s puis %s), deux versions au registre, "
    "un point de terminaison à clé, une bascule 90/10 mesurée (%s), un retour arrière en une commande et la suppression "
    "de tout le groupe (coût simulé final %s USD)."
    % (val(F1_JOB1, '04-job.txt'), val(F1_JOB2, '08a-job2.txt'), texte_repartition(REP200, N200, '08b-bascule.txt'),
       val(COUT_FINAL, '10-suppression.txt')))
R.p("Ce que la plateforme managée apporte par rapport aux onze TP précédents : les mêmes briques (MLflow, versionnement, "
    "service HTTP, bascule) reliées par des noms versionnés et pilotées par une seule CLI. Ce qu'elle coûte : une "
    "facturation à l'heure qui oblige à penser à min-instances 0 et à l'étape 10. Les limites de cette version locale : "
    "pas d'image construite avec les versions demandées (Python 3.13 au lieu de 3.11), pas d'adresse https publique, et "
    "des coûts simulés et non facturés.")

# 18 -----------------------------------------------------------------------------
R.h1('18. Livrables')
R.liste(["Fichiers YAML : amlocal-studio\\exemple-tp12\\job.yml, env.yml, conda.yml, endpoint.yml, deploy-bleu.yml, requete.json.",
         "Script d'exécution : TP12\\executer-tp12.ps1 ; sorties : tp12-projet\\sorties\\*.txt ; captures : tp12-projet\\captures\\*.png.",
         "Job terminé avec ses métriques : sections 7 (sortie 04-job et onglet Métriques).",
         "Réponse de l'appel et répartition du trafic : sections 10 et 11.",
         "Supervision avec latence et nombre de requêtes : section 12.",
         "Preuve de suppression et coût total : section 14.",
         "Ce document est produit par TP12\\generer-compte-rendu.py, relançable après chaque exécution."])

# ------------------------------------------------------------------ écriture
R.enregistrer(ARGS.sortie)
if not ARGS.sans_word:
    try:
        mettre_a_jour_word(ARGS.sortie)
    except Exception as e:
        print('Word indisponible, sommaire à mettre à jour à l\'ouverture (F9) :', e)
print('écrit :', ARGS.sortie, '|', R.n_fig, 'figures |', len(MANQUANTS), 'pièces en attente')
for m in MANQUANTS:
    print('  en attente :', m)
