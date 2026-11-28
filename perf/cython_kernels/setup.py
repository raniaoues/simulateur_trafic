"""Compile l'extension Cython :  python setup.py build_ext --inplace"""
from Cython.Build import cythonize
from setuptools import setup

setup(name="kernels_cy", ext_modules=cythonize("kernels_cy.pyx", language_level=3))
