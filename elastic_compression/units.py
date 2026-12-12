"""Unit conversion. Base units: newton, millimetre, degree, gigapascal."""
from math import pi

_LBF = 4.4482216152605
_PSI_GPA = _LBF / 25.4**2 / 1e3

# Multiply by the factor to get the base unit. The first entry is the default.
UNITS = {
    "force": {
        "N": 1.0,
        "dyn": 1e-5,
        "gf": 9.80665e-3,
        "kgf": 9.80665,
        "kip": _LBF * 1e3,
        "ozf": _LBF / 16,
        "lbf": _LBF,
        "pdl": 0.138254954376,
    },
    "length": {"mm": 1.0, "cm": 10.0, "m": 1e3, "in": 25.4, "ft": 304.8},
    "angle": {"deg": 1.0, "min": 1 / 60, "sec": 1 / 3600, "rad": 180 / pi},
    "modulus": {
        "GPa": 1.0,
        "MPa": 1e-3,
        "kPa": 1e-6,
        "Pa": 1e-9,
        "ksi": _PSI_GPA * 1e3,
        "psi": _PSI_GPA,
        "psf": _PSI_GPA / 144,
    },
}


def to_base(value: float, kind: str, unit: str) -> float:
    """Convert e.g. ``to_base(1, "length", "in")`` -> 25.4 (mm)."""
    return value * UNITS[kind][unit]
