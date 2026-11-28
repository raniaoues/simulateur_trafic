# Rapport de profilage et d'optimisation (TP3 - partie 3)

Scénario de mesure (`perf/profilage.py`) : réseau d'exemple, **3000 véhicules**,
300 tours de 60 s, puis calcul des indicateurs.

## a) Profilage avec cProfile

Profil **avant** (`docs/profil_avant.txt`), classé par temps propre :

| Fonction | Appels | tottime | Constat |
|---|---:|---:|---|
| `any(...)` + générateur dans `Route.ajouter_vehicule` | 28 604 | 2,2 s cumulé | contrôle de doublon **linéaire** à chaque ajout -> O(n²) |
| `verifier_nombre` | 908 114 | 0,69 s cumulé | `delta_t` revalidé pour **chaque véhicule** |
| `Vehicule.avancer` | 900 000 | 1,0 s cumulé | idem (valide puis déplace) |

Optimisations (résultats numériquement identiques) :

1. `Route` mémorise les `id()` des véhicules dans un ensemble : test de doublon en O(1).
2. `mettre_a_jour_vehicules` reconstruit la liste en **un passage** au lieu d'un `list.remove()` par véhicule arrivé.
3. `Vehicule._deplacer()` (interne, sans validation) est utilisé par la route, qui a déjà validé `delta_t` ; `avancer()` public valide toujours.

| Mesure | Avant | Après |
|---|---:|---:|
| Sous cProfile | 3,63 s | 0,91 s (×4,0) |
| Temps réel (meilleur de 3) | 0,627 s | **0,217 s (×2,9)** |

Vérifications : `resume.json` et `resultats.csv` de `main.py` (graine 42)
identiques octet pour octet avant/après ; indicateurs du scénario lourd
identiques ; les 153 tests d'origine passent toujours.

## b) Cython et c) Numba

Une fois les points chauds algorithmiques supprimés, le noyau numérique restant
est `position += vitesse * delta_t / 3600` appliqué à de grands tableaux. Il est
écrit en trois versions strictement équivalentes :

| Version | Fichier |
|---|---|
| Python pur | `src/simulateur/_acceleration.py::deplacer_python` |
| Numba (`njit` de la même fonction, extra `[perf]`) | `src/simulateur/_acceleration.py::deplacer_flotte(..., moteur="numba")` |
| Cython (mémoire typée, `boundscheck=False`) | `perf/cython_kernels/kernels_cy.pyx` |

Compilation Cython : `cd perf/cython_kernels && python setup.py build_ext --inplace`.
Résultats (`python perf/benchmark_kernels.py`, `docs/benchmark_kernels.txt`) :
200 000 véhicules × 20 pas.

| Moteur | Temps | Accélération | Résultat identique |
|---|---:|---:|:---:|
| Python pur | 1,509 s | 1× | - |
| Cython | 0,0059 s | ≈ 257× | oui |
| Numba | 0,0030 s | ≈ 507× | oui |

(Numba : compilation JIT du premier appel exclue de la mesure.)

## Limites honnêtes

- Ces gains concernent le **noyau sur tableaux**. La boucle principale du
  simulateur manipule des objets `Vehicule` ; la brancher sur ce noyau
  demanderait de convertir les attributs en tableaux à chaque pas, ce qui
  annulerait le gain à cette échelle. Le noyau est donc fourni comme
  fonction optionnelle (`_acceleration`) et non branché dans `Simulateur`,
  pour garder des résultats identiques et aucune dépendance obligatoire.
- Cython demande un compilateur C et n'est pas inclus dans la wheel (la
  distribution reste « pure Python » : `py3-none-any`).
- Numba ralentit le premier appel (compilation JIT).
