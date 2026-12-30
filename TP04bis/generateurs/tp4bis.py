import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP04bis-compte-rendu.docx'

blocs = [
('titre', ['TP 4 bis : Prendre en main Git (et ses équivalents DVC)',
           "Déploiement d'applications intelligentes, partie 4 bis",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Git 2.47.1.windows.2, DVC 3.67.1, Python 3.11.16, scikit-learn 1.9.1']),

('h1', '1. Mise en place (étape 1)'),
('p', "Le travail se fait dans C:\\mlops\\tp-git. L'environnement Python est celui du projet tp-mlops, relié par une jonction NTFS (.venv), pour ne pas réinstaller pandas, scikit-learn et DVC."),
('p', "J'ai gardé l'identité Git déjà configurée sur le poste (axhraf40) au lieu de la remplacer par celle de l'exemple. Je n'ai pas modifié la configuration globale : "
      "la branche par défaut est fixée à la création du dépôt avec git init -b main, et core.autocrlf est réglé pour ce dépôt seulement. Ce choix a eu une conséquence à l'étape 9, décrite plus bas."),
('img', S + 'tp4b_01_init.png', 'Identité Git, création du dépôt atelier-git et premier git status.', 15),

('h1', '2. Premier commit (étape 2)'),
('p', "README.md passe du répertoire de travail (Untracked files) à l'index (Changes to be committed) avec git add, puis au dépôt local avec git commit. Le commit racine porte l'empreinte 64614b1."),
('img', S + 'tp4b_02_commit.png', 'Les trois zones locales vues par git status, puis git log.', 15),

('h1', '3. Projet ML et .gitignore (étape 3)'),
('img', S + 'tp4b_03_gitignore.png', 'Génération des données, entraînement, puis exclusion de data/ par .gitignore.', 15),
('p', "Le script donne 5 000 lignes dont 568 fraudes et un F1 de 0,8306 pour une profondeur de 6, les valeurs de l'énoncé. Après la création de .gitignore, data/ disparaît de git status ; "
      "git check-ignore -v indique la règle responsable : .gitignore:1:data/*.csv."),

('h1', '4. Modifier, comparer, enregistrer (étape 4)'),
('img', S + 'tp4b_04_diff.png', 'git diff avant git add, vide après, puis git diff --staged --stat.', 15),
('p', "Avec MAX_DEPTH = 10, le F1 monte à 0,8626. Après git add, git diff ne montre plus rien parce qu'il compare le répertoire de travail à l'index, qui contient maintenant la modification ; "
      "git diff --staged la montre, puisqu'il compare l'index au dernier commit."),

('h1', '5. Annuler : restore et revert (étape 5)'),
('img', S + 'tp4b_05_restore.png', 'git restore, git restore --staged, puis git revert du commit profondeur 10.', 15),
('p', "git restore train.py jette la ligne ajoutée sans confirmation. git restore --staged notes.txt fait passer le fichier de « A » (dans l'index) à « ?? » (non suivi) sans toucher à son contenu. "
      "git revert crée le commit cb4b5a4 qui remet MAX_DEPTH = 6 : l'historique garde le commit annulé."),

('h1', '6. Tag et voyage dans le temps (étape 6)'),
('img', S + 'tp4b_06_tag.png', 'Tag v1 posé sur HEAD~1, passage en HEAD détachée puis retour sur main.', 15),
('p', "En v1, train.py contient MAX_DEPTH = 10 ; de retour sur main, MAX_DEPTH = 6. Le dossier de travail suit le commit consulté."),

('h1', '7. Branche et fusion fast-forward (étape 7)'),
('img', S + 'tp4b_07_branche.png', 'Branche essai-profondeur-14 (F1 0,8593), fusion fast-forward, suppression de la branche.', 15),
('p', "main n'avait pas bougé pendant l'essai : Git avance simplement l'étiquette main jusqu'au commit c8e8ab0 (« Fast-forward »), sans créer de commit de fusion."),

('h1', '8. Conflit et résolution (étape 8)'),
('img', S + 'tp4b_08_conflit.png', 'Deux branches modifient la même ligne : CONFLICT (content) et marqueurs dans train.py.', 15),
('p', "Pour résoudre, j'ai gardé la ligne de main (profondeur 12) et supprimé les trois lignes de marqueurs avec une commande PowerShell au lieu d'un éditeur, pour que la manipulation apparaisse dans la capture."),
('code', "$c = Get-Content train.py\n$i = [array]::IndexOf($c, ($c -match '^<<<<<<<')[0])\n$c[0..($i-1)] + $c[$i+1] + $c[($i+5)..($c.Length-1)] | Set-Content -Encoding ascii train.py"),
('img', S + 'tp4b_09_resolution.png', 'Plus aucun marqueur, commit de fusion d1992c0 à deux parents.', 15),

('h1', '9. Travail à deux avec un dépôt distant (étape 9)'),
('p', "Le push vers le dépôt nu a fonctionné, mais le clone du collègue est arrivé vide : « warning: remote HEAD refers to nonexistent ref, unable to checkout ». "
      "git init --bare a créé le dépôt avec la branche par défaut du poste, master, puisque je n'avais pas réglé init.defaultBranch en global. Le HEAD du serveur pointait donc vers master, qui n'existe pas ; "
      "le collègue s'est retrouvé sur une branche master vide et son git push a échoué (« src refspec refs/heads/master does not match any »)."),
('img', S + 'tp4b_10_remote_erreur.png', 'Difficulté réelle : clone vide car le HEAD du dépôt nu pointe vers master.', 15),
('p', "Correction : faire pointer le HEAD du serveur vers main, supprimer le clone raté et recloner. Le collègue voit alors l'historique, ajoute la ligne des auteurs et pousse."),
('code', "git -C serveur.git symbolic-ref HEAD refs/heads/main\ngit clone serveur.git collegue"),
('img', S + 'tp4b_10b_clone.png', 'Clone correct, commit « docs: auteurs » poussé par le collègue.', 15),
('p', "La correction a été faite après l'étape 10 côté Salma : le collègue récupère donc aussi les trois commits DVC. Cela ne change rien au mécanisme observé."),
('img', S + 'tp4b_11_pull.png', 'Côté Salma : git fetch annonce 1 commit de retard, git pull avance en fast-forward.', 15),

('h1', '10. Le même parcours avec DVC (étape 10)'),
('img', S + 'tp4b_12_dvc.png', 'dvc init, dvc add, dvc remote add, dvc push et git push.', 15),
('p', "Comme au TP 1, l'empreinte vaut cf9f6f86c141e7df32c61715c493483f et la taille 85 902 octets, à cause des fins de ligne \\r\\n de Windows. Le collègue n'a d'abord que le pointeur ; dvc pull télécharge le fichier depuis ../stockage-dvc."),
('img', S + 'tp4b_13_dvcpull.png', 'Chez le collègue : dvc pull, puis même empreinte MD5 que dans les deux pointeurs.', 15),
('img', S + 'tp4b_14_historique.png', 'historique.txt et atelier.bundle (4 251 octets), les deux livrables.', 15),

('h1', '11. Réponses aux questions'),
('p', "**1. Les quatre zones.** Répertoire de travail, index (staging area), dépôt local, dépôt distant. git add : travail vers index. git commit : index vers dépôt local. "
      "git push : dépôt local vers dépôt distant. git pull : dépôt distant vers dépôt local (fetch), puis vers le répertoire de travail (merge)."),
('p', "**2. .gitignore.** git status ne signale plus que les fichiers non suivis qui ne correspondent à aucune règle ; data/*.csv exclut transactions.csv. Deux raisons de ne pas commiter le CSV : "
      "chaque version resterait pour toujours dans l'historique et serait téléchargée par chaque clone ; et le fichier se régénère à partir de donnees.py, qui est, lui, versionné."),
('p', "**3. git diff vide après git add.** Rien n'est perdu : la modification est dans l'index. git diff compare le travail à l'index, qui sont maintenant identiques ; git diff --staged la montre."),
('p', "**4. restore et revert.** git restore modifie le répertoire de travail (ou l'index avec --staged) et peut faire perdre une modification non enregistrée, sans confirmation. "
      "git revert crée un nouveau commit inverse et ne réécrit pas l'historique : c'est lui qu'on utilise sur un commit déjà poussé."),
('p', "**5. HEAD detached at v1.** HEAD pointe directement sur un commit et non sur une branche. On en sort par git switch main. Pour travailler à partir de v1 sans perdre ses commits, on crée une branche : git switch -c correctif-v1."),
('p', "**6. Fast-forward ou commit de fusion.** À l'étape 7, main était un ancêtre direct de la branche d'essai : le graphe reste une ligne et Git avance l'étiquette. "
      "À l'étape 8, fd0d177 (main) et ba7e0b9 (essai-a) ont divergé depuis c8e8ab0 : le graphe se sépare, et la fusion d1992c0 a deux parents."),
('p', "**7. « ! [rejected] ... (fetch first) ».** Le serveur contient des commits que je n'ai pas ; Git refuse un push qui les ferait disparaître. Il faut git pull, résoudre un éventuel conflit, puis git push. "
      "git push --force remplace la branche du serveur par la mienne et efface les commits du collègue."),
('p', "**8. Pas de data/ après clone.** Le CSV est ignoré par Git ; le clone ne contient que donnees.py et, après l'étape 10, le pointeur .dvc. "
      "git pull (pour le pointeur) puis dvc pull (pour le contenu) redonnent le fichier. L'empreinte identique chez les deux (CF9F6F86...) prouve que le collègue a exactement les mêmes octets."),
('p', "**9. Pas de dvc commit.** C'est Git qui enregistre la version des données, sous la forme du fichier .dvc (empreinte md5, taille, chemin) commité avec le code. DVC range le contenu dans son cache et le stockage distant."),
('p', "**10. Tableau de correspondance Git et DVC.**"),
('table', [['Git', 'DVC'],
           ['git init', 'dvc init (exige un dépôt Git)'],
           ['git config', 'dvc config (écrit dans .dvc/config)'],
           ['git status', 'dvc status'],
           ['git add', 'dvc add'],
           ['git commit', 'délégué à Git (on commite le pointeur .dvc)'],
           ['git log', 'délégué à Git'],
           ['git diff', 'dvc diff (fichiers entiers, pas de lignes)'],
           ['git restore', 'dvc checkout <fichier> (--force pour écraser)'],
           ['git switch v1', 'git switch v1 puis dvc checkout'],
           ['git revert', 'git revert puis dvc checkout'],
           ['git tag', 'délégué à Git'],
           ['git switch -c / git merge', 'dvc exp run, dvc exp apply, dvc exp branch'],
           ['git remote add', 'dvc remote add'],
           ['git push', 'dvc push'],
           ['git clone', 'délégué à Git, suivi de dvc pull'],
           ['git fetch', 'dvc fetch'],
           ['git pull', 'dvc pull (fetch + checkout)'],
           ['git rm / git mv', 'dvc remove / dvc move']]),

('h1', '12. Livrables'),
('liste', ["historique.txt et atelier.bundle dans C:\\mlops\\tp-git (figure 15).",
           "Tableau de correspondance complété (question 10).",
           "Sorties réelles du poste : empreintes de commits, F1 (0,8306 ; 0,8626 ; 0,8593) et MD5 des données."]),
]
construire(blocs, OUT)

