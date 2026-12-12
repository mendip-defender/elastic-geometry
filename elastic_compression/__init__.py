"""Elastic compression of spheres and cylinders at point and line contact.

    from elastic_compression import calculate, Material
    r = calculate(2, force=10, d=5, m1="Ruby [Synthetic Sapphire]",
                  m2=Material("My alloy", 70, 0.33))
    print(r.micrometres)
"""
from .cases import CASES, Case, Field, Result, calculate
from .hertz import Contact
from .materials import DEFAULT_MATERIAL, MATERIALS, Material
from .units import UNITS, to_base

__version__ = "1.0.0"

__all__ = [
    "CASES", "Case", "Contact", "DEFAULT_MATERIAL", "Field", "MATERIALS",
    "Material", "Result", "UNITS", "calculate", "to_base",
]
