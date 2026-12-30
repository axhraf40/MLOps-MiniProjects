# Installer le Studio ML local (TP 12)

Le Studio ML local fait tourner sur votre PC une plateforme ML qui imite Azure Machine Learning. Il est gratuit et ne demande ni compte cloud ni carte bancaire.

**Il vous faut :**
- **Python 3.10 ou plus récent**. Si vous ne l'avez pas, l'installeur vous dira comment l'obtenir.
- Environ **1 Go** d'espace disque.
- Une **connexion internet**, pour la seule installation.

## Windows

1. **Décompressez** le fichier `amlocal-studio.zip` dans un dossier de votre choix, par exemple `Documents\amlocal-studio`. Ne lancez rien depuis l'intérieur du zip.
2. Double-cliquez sur **`1-installer.bat`**. Comptez 3 à 10 minutes. L'installation est réussie quand la fenêtre affiche **« Installation terminée. »** en vert.
3. Double-cliquez sur **`2-demarrer-plateforme.bat`**. Le studio s'ouvre dans le navigateur, sur http://127.0.0.1:8800. **Laissez cette fenêtre ouverte** pendant toute la séance.
4. Double-cliquez sur **`3-terminal-tp.bat`**. C'est dans ce terminal que vous tapez les commandes du TP 12, avec `amlocal` à la place de `az` :

   ```
   amlocal group create -n rg-tp-mlops -l westeurope
   ```

Aux séances suivantes, ne refaites que les étapes 3 et 4.

> Si Windows affiche « Windows a protégé votre ordinateur », cliquez sur **Informations complémentaires**, puis **Exécuter quand même**.

## Linux ou macOS

Décompressez le zip, puis ouvrez un terminal dans le dossier `amlocal-studio` :

```bash
bash installer.sh          # une seule fois (3 à 10 minutes)
bash demarrer.sh           # terminal 1 : la plateforme, à laisser ouvert
```

Dans un second terminal :

```bash
source .venv/bin/activate
cd exemple-tp12
amlocal group create -n rg-tp-mlops -l westeurope
```

## Vérifier que tout marche (2 minutes)

La plateforme doit tourner. Dans le terminal du TP, tapez :

```
.\parcours-complet.ps1        # Windows
bash parcours-complet.sh      # Linux / macOS
```

Ce script rejoue tout le TP 12, puis supprime ce qu'il a créé. Il doit finir par **« Parcours terminé : l'installation fonctionne. »**

## En cas de problème

| Message | Solution |
|---|---|
| « Python 3.10 ou plus récent est introuvable » | Installez Python depuis https://www.python.org/downloads/ en cochant **Add python.exe to PATH**, puis relancez `1-installer.bat`. |
| L'installation des paquets échoue | Vérifiez la connexion internet et relancez l'installeur. À l'école, derrière un proxy, demandez son adresse à l'enseignant. |
| « La plateforme ne répond pas » | La fenêtre `2-demarrer-plateforme.bat` a été fermée : relancez-la. |
| « Port 8800 déjà pris » | La plateforme tourne peut-être déjà dans une autre fenêtre. Sinon, voir la section 8 du `README.md`. |
| Vous avez déplacé le dossier après l'installation | Relancez `1-installer.bat`. |

Le mode d'emploi complet de la plateforme (commandes, studio web, coûts simulés) se trouve dans **`README.md`**.
