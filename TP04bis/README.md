# TP 4 bis : guide de lancement

*Prendre en main Git (et ses équivalents DVC)*  
*Date : 30 décembre 2026*  
*Dossier : C:\mlops\tp-git*  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Branche essai-profondeur-14 (F1 0,8593), fusion fast-forward, suppression de la branche.](captures/01.png)

*Branche essai-profondeur-14 (F1 0,8593), fusion fast-forward, suppression de la branche.*

![Deux branches modifient la même ligne : CONFLICT (content) et marqueurs dans train.py.](captures/02.png)

*Deux branches modifient la même ligne : CONFLICT (content) et marqueurs dans train.py.*

![Côté Salma : git fetch annonce 1 commit de retard, git pull avance en fast-forward.](captures/03.png)

*Côté Salma : git fetch annonce 1 commit de retard, git pull avance en fast-forward.*


## 1. Ce qui est déjà en place

- Git 2.56.1.windows.1 (le compte rendu a été fait avec 2.47.1), identité globale axhraf40.
- C:\mlops\tp-git\.venv : jonction vers le venv de C:\mlops\tp-mlops (pandas, scikit-learn, DVC 3.67.1).
- atelier-git : le dépôt de Salma, 12 commits sur main, branche essai-a, tag v1 (436919f, profondeur 10).
- serveur.git : le dépôt nu qui joue le serveur ; son HEAD pointe sur main.
- collegue : le clone du collègue, à jour avec le serveur (dernier commit 2d732fe « docs: auteurs »).
- stockage-dvc : le stockage DVC partagé ; atelier.bundle (4 251 octets) et atelier-git\historique.txt : les deux livrables.

Le dépôt atelier-git n'est relié à aucun site distant : rien n'est poussé hors du poste.

## 2. Contrôler les livrables (lecture seule)

```powershell
cd C:\mlops\tp-git\atelier-git
git log --oneline --graph --all     # 12 commits, fusion d1992c0 a deux parents
git tag                             # v1
git status --short                  # ?? historique.txt (livrable, non commite)
cd ..
git -C atelier-git bundle verify ..\atelier.bundle   # ... is okay, 5 refs
```

## 3. Rejouer le parcours du collègue (étapes 9 et 10)

Dans un dossier neuf, pour ne pas modifier le clone existant :

```powershell
cd C:\mlops\tp-git
.\.venv\Scripts\Activate.ps1
git clone serveur.git collegue2
cd collegue2
git log --oneline | Measure-Object | Select-Object Count    # 12
dvc remote modify --local stockage url C:\mlops\tp-git\stockage-dvc
dvc pull                            # 1 file fetched and 1 file added
Get-FileHash -Algorithm MD5 data\transactions.csv          # CF9F6F86C141E7DF32C61715C493483F
python train.py                     # max_depth 12 | F1 = 0.8626
```

La commande dvc remote modify --local est nécessaire parce que le chemin enregistré (../../stockage-dvc) est relatif au dossier .dvc du dépôt d'origine. Elle écrit dans .dvc/config.local, qui n'est pas commité.

Voyage dans le temps :

```powershell
git switch --detach v1
Select-String '^MAX_DEPTH' train.py    # MAX_DEPTH = 10
git switch main
Select-String '^MAX_DEPTH' train.py    # MAX_DEPTH = 12
```

## 4. Refaire le TP depuis zéro (étapes 1 à 8)

Dans un dossier neuf (par exemple C:\mlops\tp-git-rejeu), en suivant la fiche. Les commandes qui diffèrent sous Windows :

```powershell
git init -b main atelier-git                   # branche main sans toucher a la config globale
git config core.autocrlf true                   # dans le depot seulement
Remove-Item -Force fichier                      # au lieu de rm -f
git check-ignore -v data/transactions.csv       # .gitignore:1:data/*.csv
```

Valeurs attendues : 5 000 lignes et 568 fraudes ; F1 0,8306 (profondeur 6), 0,8626 (profondeur 10), 0,8593 (profondeur 14). Le conflit de l'étape 8 apparaît sur la ligne MAX_DEPTH : garder une des deux lignes, supprimer les marqueurs <<<<<<<, ======= et >>>>>>>, puis git add et git commit.

**Créer le dépôt nu avec la branche main** : sans l'option -b main, Git 2.56 crée encore la branche master, et le clone du collègue arrive vide (« remote HEAD refers to nonexistent ref »).

```powershell
git init --bare -b main serveur.git
# si le depot nu existe deja avec master :
git -C serveur.git symbolic-ref HEAD refs/heads/main
```

## 5. Tout arrêter

Git et DVC ne laissent aucun processus. Supprimer les dossiers de rejeu quand ils ne servent plus :

```powershell
deactivate
cd C:\mlops\tp-git
Remove-Item -Recurse -Force collegue2
```

Ne pas supprimer atelier-git, serveur.git, collegue, stockage-dvc ni atelier.bundle : ce sont les livrables et les captures du compte rendu.

## 6. Problèmes connus sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| Clone vide, « remote HEAD refers to nonexistent ref » | dépôt nu créé avec master | git init --bare -b main, ou symbolic-ref (section 4) |
| src refspec refs/heads/master does not match any | même cause, côté collègue | recloner après la correction du HEAD |
| dvc pull : stockage introuvable | chemin relatif ../../stockage-dvc | dvc remote modify --local stockage url C:\mlops\tp-git\stockage-dvc |
| Empreinte cf9f6f86... au lieu de celle de la fiche | fins de ligne \r\n de pandas sous Windows | normal sur ce poste |
| « LF will be replaced by CRLF » | core.autocrlf=true | avertissement sans effet sur le contenu |
| historique.txt illisible dans certains éditeurs | PowerShell 5.1 écrit en UTF-16 avec > | git log ... \| Out-File -Encoding utf8 historique.txt |

## Résultat de la vérification du 30/12/2026

Vérification faite dans C:\mlops\verif\tp4bis-run ; les dépôts de C:\mlops\tp-git n'ont été lus qu'en lecture.

- atelier-git, serveur.git et collegue sont au même commit 2d732fe ; le HEAD du dépôt nu pointe sur refs/heads/main.
- atelier.bundle : « is okay », 5 références (main, essai-a, origin/main, tag v1, HEAD), historique complet.
- Nouveau clone de serveur.git : 12 commits, tag v1 ; dvc pull récupère le CSV, MD5 cf9f6f86c141e7df32c61715c493483f.
- python train.py sur main : max_depth 12, F1 0,8626.
- Mini-dépôt de test : branche, conflit sur MAX_DEPTH, fusion à deux parents, git revert : comportement conforme au compte rendu.
- git init --bare sans -b crée toujours master avec Git 2.56.1 : le piège de l'étape 9 existe encore.
- Aucune correction nécessaire.
