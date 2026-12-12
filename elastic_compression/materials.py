"""Elastic constants used by the NIST Elastic Compression Calculator.

Values were read back from https://emtoolbox.nist.gov/Elastic/ (December 2026).
NIST warns that they are only approximate: expect 10 % or more variation
between alloys. Use ``Material("My alloy", E, nu)`` for known values.
"""
from dataclasses import dataclass
from math import isfinite, pi


@dataclass(frozen=True)
class Material:
    name: str
    youngs_gpa: float
    poisson: float

    def __post_init__(self):
        if not (isfinite(self.youngs_gpa) and self.youngs_gpa > 0):
            raise ValueError(f"{self.name}: Young's modulus must be greater than 0")
        if not 0 <= self.poisson <= 0.5:
            raise ValueError(f"{self.name}: Poisson's ratio must be between 0 and 0.5")

    @property
    def v(self) -> float:
        """V = (1 - nu^2) / (pi E), in mm^2/N."""
        return (1 - self.poisson**2) / (pi * self.youngs_gpa * 1e3)


MATERIALS = {
    m.name: m
    for m in (
        Material("Aluminum", 71.9, 0.345),
        Material("Brass [70% Copper 30% Zinc]", 104.11, 0.374),
        Material("Ceramic [Partially Stabilized Zirconia]", 200, 0.23),
        Material("Chromium Carbide [Carmet CA-815G]", 341.98, 0.28),
        Material("Copper [OFHC]", 129.83, 0.343),
        Material("Diamond [Natural]", 950, 0.2),
        Material("Diamond [Synthetic]", 860, 0.2),
        Material("Glass [Heavy Silicate Flint]", 53.5, 0.224),
        Material("Glass [Light Borate Crown]", 46.13, 0.274),
        Material("Glass [Pyrex]", 62.05, 0.24),
        Material("Gold", 77.91, 0.44),
        Material("Invar and Super Invar", 148, 0.29),
        Material("Platinum", 168.03, 0.377),
        Material("Ruby [Synthetic Sapphire]", 380, 0.254),
        Material("Silica [Fused]", 72.88, 0.17),
        Material("Silicon Nitride", 300, 0.28),
        Material("Silver", 82.74, 0.367),
        Material("Steel [1% Carbon]", 205, 0.29),
        Material("Steel [52100]", 205, 0.29),
        Material("Steel [Stainless]", 200, 0.29),
        Material("Tungsten Carbide [6% Cobalt]", 723.95, 0.28),
        Material("Tungsten Carbide [10% Cobalt]", 599.84, 0.2),
        Material("Tungsten Carbide [16% Cobalt]", 524, 0.22),
        Material("Zerodur", 91, 0.24),
    )
}

DEFAULT_MATERIAL = "Steel [1% Carbon]"
