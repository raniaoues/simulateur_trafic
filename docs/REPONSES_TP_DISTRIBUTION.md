# Réponses au TP « Distribution d'un package Python »

Projet : `traffic-simulator` 1.0.0 (module importable : `simulateur`).

## 1. Quel est le rôle de `[build-system]` ?

Cette section de `pyproject.toml` indique **comment construire** le projet,
avant même qu'il soit installé. Elle déclare :

- `requires` : les outils nécessaires à la construction (`setuptools`, `wheel`),
  que `pip` / `build` installent dans un environnement isolé et temporaire ;
- `build-backend` : le module Python (`setuptools.build_meta`) auquel `pip` ou
  `build` délègue la fabrication des archives, selon l'interface standard PEP 517.

Grâce à elle, n'importe quel outil sait construire le projet sans exécuter un
`setup.py` arbitraire, et deux développeurs obtiennent le même résultat.
(Ici `setuptools>=77` est demandé car c'est la première version qui accepte la
licence au format SPDX `license = "MIT"`, l'ancien format étant déprécié.)

## 2. Nom du projet et nom du module

- **Nom du projet** (`name = "traffic-simulator"`) : le nom de la *distribution*
  sur l'index (PyPI/TestPyPI). C'est celui de `pip install traffic-simulator`,
  `pip show traffic-simulator`. Il peut contenir des tirets.
- **Nom du module** (`simulateur`, le dossier `src/simulateur/`) : le nom du
  *package importable*, utilisé dans `import simulateur`. Il doit être un
  identifiant Python valide : **pas de tiret**.

Les deux sont indépendants : `pip install scikit-learn` / `import sklearn`,
`pip install pillow` / `import PIL`. Garder des noms cohérents aide les
utilisateurs, mais rien ne l'impose.

## 3. sdist et wheel

| | **sdist** (`.tar.gz`) | **wheel** (`.whl`) |
|---|---|---|
| Contenu | code source + `pyproject.toml`, README, LICENSE, tests (selon `MANIFEST.in`) | fichiers déjà prêts à être copiés dans `site-packages` |
| Installation | `pip` doit **construire** le projet d'abord (setuptools, parfois un compilateur C) | simple copie : **rapide**, sans étape de construction |
| Cas d'usage | archiver/auditer le code source, packagers de distributions Linux, plateformes sans wheel adaptée, base pour reconstruire | installation courante par les utilisateurs finaux |

Ici le package est en Python pur : une seule wheel `py3-none-any` convient à
tous les systèmes. On publie les deux : la wheel pour l'installation rapide, la
sdist comme source de référence.

## 4. Pourquoi tester le package installé depuis un autre répertoire ?

Quand on exécute du code depuis le dossier du projet, Python trouve
`src/simulateur` (ou `./simulateur`) grâce au répertoire courant / `pythonpath`,
**même si le package est mal empaqueté**. Tester la wheel installée dans un
environnement vierge, depuis un dossier extérieur, prouve que :

- tous les modules et sous-packages sont bien dans l'archive (`packages.find`) ;
- les données (`config_reseau.json`) sont bien embarquées (`package-data`) ;
- les dépendances sont bien déclarées (`matplotlib` s'installe seul) ;
- le code n'utilise pas de chemin relatif vers le dossier source.

Dans ce projet, `client.py` a été exécuté ainsi : voir `docs/preuve_installation.txt`
(le module est bien importé depuis `site-packages`).

## 5. Intérêt de TestPyPI

TestPyPI est un index **séparé** de PyPI, destiné aux essais : on y vérifie
l'envoi (`twine upload`), l'affichage de la page (README, métadonnées) et
l'installation depuis un index réel, sans polluer le registre officiel.

Il ne faut pas publier directement une version non vérifiée sur PyPI car :

- **une version publiée est définitive** : un nom de fichier ne peut jamais être
  renvoyé, même après suppression ; corriger une erreur impose un nouveau
  numéro de version ;
- PyPI est public : une erreur (secret oublié, métadonnées fausses, package
  cassé) est immédiatement visible et téléchargeable, et le nom est « consommé » ;
- les erreurs d'empaquetage (fichier de données manquant...) ne se voient
  qu'après installation depuis un index.

## 6. Publier sur TestPyPI (à faire avec votre compte)

La publication nécessite **votre** compte et **votre** jeton : elle n'a pas pu
être faite depuis l'environnement de préparation. Procédure :

1. Créer un compte sur <https://test.pypi.org/>, puis un jeton
   (*Account settings → API tokens*).
2. Remplacer `PRÉNOM NOM` dans `pyproject.toml` et `LICENSE`.
3. Fournir le jeton **hors du code source**, par exemple :

   ```bash
   # Linux / macOS
   export TWINE_USERNAME=__token__
   export TWINE_PASSWORD=pypi-AgEN...       # votre jeton
   # Windows (PowerShell) :  $env:TWINE_USERNAME="__token__"; $env:TWINE_PASSWORD="pypi-..."
   python -m twine upload --repository-url https://test.pypi.org/legacy/ dist/*
   ```

   (ou `--repository testpypi` si `~/.pypirc` contient une section `[testpypi]`
   — fichier personnel, à ne jamais rendre avec le TP.)
4. Vérifier la page : <https://test.pypi.org/project/traffic-simulator/1.0.0/>
5. Dans un nouvel environnement virtuel :

   ```bash
   python -m pip install --index-url https://test.pypi.org/simple/ \
          --extra-index-url https://pypi.org/simple/ traffic-simulator
   python client.py
   ```

   (`--extra-index-url` : `matplotlib` n'est pas sur TestPyPI.)

Si le nom `traffic-simulator` est déjà pris sur TestPyPI, choisissez-en un
autre dans `[project] name` (le module importable `simulateur` ne change pas).
