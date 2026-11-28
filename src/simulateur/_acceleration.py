"""Module ``_acceleration`` : noyau numérique du déplacement, avec accélération optionnelle.

Le calcul ``position += vitesse * delta_t / 3600`` appliqué à un grand nombre
de véhicules est le cœur numérique du simulateur. Ce module l'expose sous une
forme « tableaux » et propose deux moteurs :

* ``"python"`` : boucle Python pure (toujours disponible) ;
* ``"numba"``  : la **même** fonction compilée en code machine par Numba
  (JIT). Disponible si l'extra ``perf`` est installé
  (``pip install "traffic-simulator[perf]"``).

Le moteur ``"auto"`` (défaut) choisit Numba s'il est installé, sinon Python.
La version Cython équivalente se trouve dans ``perf/cython_kernels/`` (elle se
compile à part, voir ``docs/RAPPORT_OPTIMISATION.md``).

Les trois versions exécutent exactement les mêmes opérations flottantes : leurs
résultats sont identiques bit à bit.
"""

_noyau_numba = None


def deplacer_python(positions, vitesses, longueur, delta_t):
    """Fait avancer ``positions`` (en km) sur place et compte les arrivées.

    Args:
        positions (sequence[float] | numpy.ndarray): positions en km, modifiées
            sur place.
        vitesses (sequence[float] | numpy.ndarray): vitesses en km/h, de même
            taille que ``positions``.
        longueur (float): longueur de la route en km.
        delta_t (float): durée du pas en secondes.

    Returns:
        int: nombre de véhicules ayant atteint ou dépassé ``longueur``.
    """
    arrives = 0
    for i in range(len(positions)):
        positions[i] += vitesses[i] * delta_t / 3600
        if positions[i] >= longueur:
            arrives += 1
    return arrives


def numba_disponible():
    """Indique si Numba est installé.

    Returns:
        bool: ``True`` si ``import numba`` réussit.
    """
    try:
        import numba  # noqa: F401
    except ImportError:
        return False
    return True


def _obtenir_noyau_numba():
    """Compile (une seule fois) la version Numba de :func:`deplacer_python`."""
    global _noyau_numba
    if _noyau_numba is None:
        from numba import njit
        _noyau_numba = njit(deplacer_python)
    return _noyau_numba


def deplacer_flotte(positions, vitesses, longueur, delta_t, moteur="auto"):
    """Version accélérable de :func:`deplacer_python`.

    Args:
        positions (numpy.ndarray): positions en km (``float64``), modifiées sur place.
        vitesses (numpy.ndarray): vitesses en km/h (``float64``).
        longueur (float): longueur de la route en km.
        delta_t (float): durée du pas en secondes.
        moteur (str): ``"auto"``, ``"python"`` ou ``"numba"``.

    Returns:
        int: nombre de véhicules arrivés au bout de la route.

    Raises:
        ValueError: si ``moteur`` est inconnu.
        ImportError: si ``moteur == "numba"`` alors que Numba n'est pas installé.
    """
    if moteur not in ("auto", "python", "numba"):
        raise ValueError(f"moteur inconnu : {moteur!r} (auto, python ou numba)")
    if moteur == "auto":
        moteur = "numba" if numba_disponible() else "python"
    if moteur == "numba":
        return int(_obtenir_noyau_numba()(positions, vitesses, longueur, delta_t))
    return deplacer_python(positions, vitesses, longueur, delta_t)
