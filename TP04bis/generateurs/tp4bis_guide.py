import sys; sys.path.insert(0, r'C:\mlops\tools'); sys.path.insert(0, r'C:\mlops\rapports')
from rapport import construire
from guide_md import markdown
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP04bis-guide-de-lancement.docx'
MD = r'C:\mlops\verif\repo\TP04bis\README.md'

blocs = [
('titre', ['TP 4 bis : guide de lancement',
           'Prendre en main Git (et ses équivalents DVC)',
           'Date : 30 décembre 2026',
           'Dossier : C:\\mlops\\tp-git']),

('h1', '1. Ce qui est déjà en place'),
('liste', ["Git 2.56.1.windows.1 (le compte rendu a été fait avec 2.47.1), identité globale axhraf40.",
           "C:\\mlops\\tp-git\\.venv : jonction vers le venv de C:\\mlops\\tp-mlops (pandas, scikit-learn, DVC 3.67.1).",
           "atelier-git : le dépôt de Salma, 12 commits sur main, branche essai-a, tag v1 (436919f, profondeur 10).",
           "serveur.git : le dépôt nu qui joue le serveur ; son HEAD pointe sur main.",
           "collegue : le clone du collègue, à jour avec le serveur (dernier commit 2d732fe « docs: auteurs »).",
           "stockage-dvc : le stockage DVC partagé ; atelier.bundle (4 251 octets) et atelier-git\\historique.txt : les deux livrables."]),
('p', "Le dépôt atelier-git n'est relié à aucun site distant : rien n'est poussé hors du poste."),

('h1', '2. Contrôler les livrables (lecture seule)'),
('code', "cd C:\\mlops\\tp-git\\atelier-git\ngit log --oneline --graph --all     # 12 commits, fusion d1992c0 a deux parents\ngit tag                             # v1\ngit status --short                  # ?? historique.txt (livrable, non commite)\ncd ..\ngit -C atelier-git bundle verify ..\\atelier.bundle   # ... is okay, 5 refs"),

('h1', '3. Rejouer le parcours du collègue (étapes 9 et 10)'),
('p', "Dans un dossier neuf, pour ne pas modifier le clone existant :"),
('code', "cd C:\\mlops\\tp-git\n.\\.venv\\Scripts\\Activate.ps1\ngit clone serveur.git collegue2\ncd collegue2\ngit log --oneline | Measure-Object | Select-Object Count    # 12\ndvc remote modify --local stockage url C:\\mlops\\tp-git\\stockage-dvc\ndvc pull                            # 1 file fetched and 1 file added\nGet-FileHash -Algorithm MD5 data\\transactions.csv          # CF9F6F86C141E7DF32C61715C493483F\npython train.py                     # max_depth 12 | F1 = 0.8626"),
('p', "La commande dvc remote modify --local est nécessaire parce que le chemin enregistré (../../stockage-dvc) est relatif au dossier .dvc du dépôt d'origine. Elle écrit dans .dvc/config.local, qui n'est pas commité."),
('p', "Voyage dans le temps :"),
('code', "git switch --detach v1\nSelect-String '^MAX_DEPTH' train.py    # MAX_DEPTH = 10\ngit switch main\nSelect-String '^MAX_DEPTH' train.py    # MAX_DEPTH = 12"),

('h1', '4. Refaire le TP depuis zéro (étapes 1 à 8)'),
('p', "Dans un dossier neuf (par exemple C:\\mlops\\tp-git-rejeu), en suivant la fiche. Les commandes qui diffèrent sous Windows :"),
('code', "git init -b main atelier-git                   # branche main sans toucher a la config globale\ngit config core.autocrlf true                   # dans le depot seulement\nRemove-Item -Force fichier                      # au lieu de rm -f\ngit check-ignore -v data/transactions.csv       # .gitignore:1:data/*.csv"),
('p', "Valeurs attendues : 5 000 lignes et 568 fraudes ; F1 0,8306 (profondeur 6), 0,8626 (profondeur 10), 0,8593 (profondeur 14). Le conflit de l'étape 8 apparaît sur la ligne MAX_DEPTH : garder une des deux lignes, supprimer les marqueurs <<<<<<<, ======= et >>>>>>>, puis git add et git commit."),
('p', "**Créer le dépôt nu avec la branche main** : sans l'option -b main, Git 2.56 crée encore la branche master, et le clone du collègue arrive vide (« remote HEAD refers to nonexistent ref »)."),
('code', "git init --bare -b main serveur.git\n# si le depot nu existe deja avec master :\ngit -C serveur.git symbolic-ref HEAD refs/heads/main"),

('h1', '5. Tout arrêter'),
('p', "Git et DVC ne laissent aucun processus. Supprimer les dossiers de rejeu quand ils ne servent plus :"),
('code', "deactivate\ncd C:\\mlops\\tp-git\nRemove-Item -Recurse -Force collegue2"),
('p', "Ne pas supprimer atelier-git, serveur.git, collegue, stockage-dvc ni atelier.bundle : ce sont les livrables et les captures du compte rendu."),

('h1', '6. Problèmes connus sur ce poste'),
('table', [['Symptôme', 'Cause', 'Solution'],
           ['Clone vide, « remote HEAD refers to nonexistent ref »', 'dépôt nu créé avec master', 'git init --bare -b main, ou symbolic-ref (section 4)'],
           ['src refspec refs/heads/master does not match any', 'même cause, côté collègue', 'recloner après la correction du HEAD'],
           ['dvc pull : stockage introuvable', 'chemin relatif ../../stockage-dvc', 'dvc remote modify --local stockage url C:\\mlops\\tp-git\\stockage-dvc'],
           ['Empreinte cf9f6f86... au lieu de celle de la fiche', 'fins de ligne \\r\\n de pandas sous Windows', 'normal sur ce poste'],
           ['« LF will be replaced by CRLF »', 'core.autocrlf=true', 'avertissement sans effet sur le contenu'],
           ['historique.txt illisible dans certains éditeurs', 'PowerShell 5.1 écrit en UTF-16 avec >', 'git log ... | Out-File -Encoding utf8 historique.txt']]),
]

verification = [
('p', "Vérification faite dans C:\\mlops\\verif\\tp4bis-run ; les dépôts de C:\\mlops\\tp-git n'ont été lus qu'en lecture."),
('liste', ["atelier-git, serveur.git et collegue sont au même commit 2d732fe ; le HEAD du dépôt nu pointe sur refs/heads/main.",
           "atelier.bundle : « is okay », 5 références (main, essai-a, origin/main, tag v1, HEAD), historique complet.",
           "Nouveau clone de serveur.git : 12 commits, tag v1 ; dvc pull récupère le CSV, MD5 cf9f6f86c141e7df32c61715c493483f.",
           "python train.py sur main : max_depth 12, F1 0,8626.",
           "Mini-dépôt de test : branche, conflit sur MAX_DEPTH, fusion à deux parents, git revert : comportement conforme au compte rendu.",
           "git init --bare sans -b crée toujours master avec Git 2.56.1 : le piège de l'étape 9 existe encore.",
           "Aucune correction nécessaire."]),
]

if __name__ == '__main__':
    construire(blocs, OUT)
    markdown(blocs, MD, verification)
