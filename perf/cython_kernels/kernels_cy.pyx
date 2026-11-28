# cython: boundscheck=False, wraparound=False, cdivision=True
"""Version Cython du noyau de déplacement (mêmes opérations que deplacer_python)."""


def deplacer_cython(double[::1] positions, double[::1] vitesses,
                    double longueur, double delta_t):
    cdef Py_ssize_t i
    cdef Py_ssize_t n = positions.shape[0]
    cdef long arrives = 0
    for i in range(n):
        positions[i] += vitesses[i] * delta_t / 3600
        if positions[i] >= longueur:
            arrives += 1
    return arrives
