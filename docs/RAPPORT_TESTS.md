# Rapport de tests - package `simulateur`

> **Mise à jour finale (TP1 + TP3 + distribution).** Après réorganisation en
> `src/simulateur/{models,core,out}`, ajout des exceptions personnalisées, de
> l'export des états intermédiaires et de l'optimisation : **210 tests,
> 210 réussis, 0 échoué, couverture 100 % (branches incluses)**.
> Journaux : `pytest_final.txt` et `couverture_finale.txt`. Les 153 tests
> d'origine passent tous (seules leurs lignes `import` ont été adaptées aux
> nouveaux chemins `simulateur.models...`). Nouveaux fichiers :
> `test_simulateur.py` (intégration), `test_exceptions_et_parametres.py`
> (fixtures, tests paramétrés, exceptions), `test_acceleration.py` (noyau
> Python/Numba). Le reste de ce document décrit l'état au TP2 (historique).

## 1. Bilan chiffré

| Exécution | Tests exécutés | Réussis | Échoués |
|---|---:|---:|---:|
| **Avant corrections** (code d'origine + nouvelle suite) | 153 | 94 | 59 |
| **Après corrections** | 153 | **153** | **0** |

Couverture de code après corrections : **98 %** (268 instructions, 5 non couvertes).
Les journaux complets sont dans `pytest_avant_corrections.txt` et
`pytest_apres_corrections.txt`. La suite d'origine du fournisseur
(5 tests) passait déjà à 100 % sur le code non corrigé : elle ne détectait
aucune des anomalies ci-dessous.

| Fichier de tests | Total | Échoués avant | Réussis après |
|---|---:|---:|---:|
| test_vehicule.py | 32 | 12 | 32 |
| test_route.py | 31 | 15 | 31 |
| test_reseau.py | 30 | 13 | 30 |
| test_analyseur.py | 19 | 5 | 19 |
| test_simulation.py | 33 | 11 | 33 |
| test_sortie.py | 8 | 3 | 8 |
| **Total** | **153** | **59** | **153** |

## 2. Anomalies détectées et corrections

| N° | Module | Anomalie | Gravité | Correction |
|---|---|---|---|---|
| A1 | vehicule | Aucune validation de `position` / `vitesse` (négatives, hors route, non numériques). | Moyenne | `ValueError` / `TypeError` ; position bornée à la longueur de la route. |
| A2 | vehicule | `avancer(delta_t<0)` faisait reculer le véhicule. | Haute | `delta_t` validé avant toute modification. |
| A3 | vehicule | `changer_de_route(None)` corrompait l'historique puis la route. | Moyenne | `ValueError`, état inchangé. |
| A4 | route | Longueur nulle (`ZeroDivisionError` sur `densite`), valeurs négatives, noms vides acceptés. | Haute | Validation du constructeur. |
| A5 | route | `ajouter_vehicule(None)` -> `AttributeError` ; doublons possibles. | Moyenne | `ValueError` dans les deux cas. |
| A6 | route / reseau | `delta_t` invalide non contrôlé lors des mises à jour. | Moyenne | Validation en tête de `mettre_a_jour*`. |
| A7 | reseau | Route de même nom : l'ancienne était écrasée, intersections incohérentes ; objet non-Route accepté. | Moyenne | `ValueError` / `TypeError`. |
| A8 | reseau | Identifiants dupliqués après 2 appels de `generer_vehicules` ; nombre négatif ignoré ; réseau sans route -> `IndexError`. | Haute | Compteur d'identifiants ; validation. |
| A9 | reseau | Configuration : `KeyError` bruts, valeurs absurdes (nombre négatif, longueur 0) et intersection non déclarée acceptés. | Moyenne | Validation complète -> `ValueError` explicites. |
| A10 | reseau | **Véhicule perdu** arrivant à une intersection sans issue (retiré de la route mais resté dans la liste). | **Critique** | Le véhicule reste à l'arrêt au bout de sa route. |
| A11 | reseau | Vitesse périmée : après changement de route, le véhicule gardait la vitesse de l'ancienne route (> limite possible). | Moyenne | Vitesse recalculée sur la nouvelle route. |
| A12 | analyseur | `AttributeError` si appelé avant simulation ; seuil de congestion négatif/nul accepté. | Moyenne | Valeurs neutres (`{}` / `0.0`) ; seuil validé. |
| A13 | simulation | Aucun contrôle de `n_tours`, `delta_t`, `afficher_toutes` (delta_t négatif = simulation à l'envers). | Haute | Validation avant tout calcul ; état intact en cas d'erreur. |
| A14 | simulation | Deux appels successifs : numéro de tour et temps repartaient de zéro (historique incohérent). | Moyenne | Compteurs `tour_courant` / `temps_ecoule`. |
| A15 | export | `exporter_csv` -> `IndexError` si historique vide. | Basse | En-tête fixe `CHAMPS_CSV`. |
| A16 | affichage | `AttributeError` sur analyseur vide (console et graphique). | Basse | Console : rapport vide ; graphique : `ValueError` explicite. |

Les résultats de la simulation d'exemple (`main.py`, graine 42) sont strictement
identiques avant et après corrections (même `resume.json`, même CSV).
