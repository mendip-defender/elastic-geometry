"""Checks against NIST's own calculator and the tables in Puttock & Thwaite.

Run with:  python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from elastic_compression import CASES, MATERIALS, Material, calculate, to_base
from elastic_compression.hertz import ellipse_functions

AL, ST, S52 = "Aluminum", "Steel [1% Carbon]", "Steel [52100]"
WC = "Tungsten Carbide [6% Cobalt]"
BR, CU = "Brass [70% Copper 30% Zinc]", "Copper [OFHC]"
RU, ZE = "Ruby [Synthetic Sapphire]", "Zerodur"


def F(value, unit):
    return to_base(value, "force", unit)


def L(value, unit):
    return to_base(value, "length", unit)


# (case, inputs, microinches reported by emtoolbox.nist.gov, December 2026)
NIST = [
    (1, dict(force=4.45, d1=25.4, d2=25.4, m1=ST, m2=ST), 20.45),
    (1, dict(force=100, d1=10, d2=40, m1=AL, m2=WC), 250.4),
    (1, dict(force=F(2, "lbf"), d1=L(0.5, "in"), d2=L(1, "in"), m1=ST, m2=ST), 37.14),
    (1, dict(force=F(40, "lbf"), d1=L(0.25, "in"), d2=L(3, "in"), m1=RU, m2=BR), 349.36),
    (2, dict(force=100, d=10, m1=AL, m2=WC), 232.45),
    (2, dict(force=F(20, "kgf"), d=L(0.6, "cm"), m1=RU, m2=CU), 335.39),
    (2, dict(force=200, d=8, m1=Material("x", to_base(16e6, "modulus", "psi"), 0.33), m2=S52),
     378.04),
    (3, dict(force=100, d=10, m1=ST, m2=WC, m3=AL), 399.02),
    (3, dict(force=F(1000, "ozf"), d=L(0.05, "ft"), m1=ZE, m2=CU, m3=S52), 892.42),
    (4, dict(force=100, d1=20, d2=25, m1=AL, m2=ST), 124.28),
    (4, dict(force=F(2000, "pdl"), d1=6, d2=30, m1=RU, m2=BR), 431.75),
    (5, dict(force=100, d=10, m1=AL, m2=WC), 232.45),
    (5, dict(force=F(30000, "gf"), d=L(0.012, "m"), m1=BR, m2=ZE), 555.74),
    (6, dict(force=100, d1=40, d2=5, m1=ST, m2=AL), 225.34),
    (6, dict(force=F(0.05, "kip"), d1=100, d2=3, m1=BR, m2=RU), 243.26),
    (6, dict(force=400, d1=20, d2=19.9, m1=ST, m2=ST), 352.84),
    (6, dict(force=400, d1=40, d2=0.5, m1=ST, m2=ST), 465.69),
    (8, dict(force=300, d1=40, d2=10, length=12, m1=ST, m2=AL), 70.76),
    (8, dict(force=F(4e7, "dyn"), d1=60, d2=6, length=L(0.5, "in"), m1=BR, m2=ZE), 100.43),
    (9, dict(force=300, d=10, length=12, m1=ST, m2=AL), 69.59),
    (9, dict(force=400, d=3, length=5, m1=CU, m2=ZE), 198.61),
    (10, dict(force=300, d=10, length1=12, length2=6, m1=ST, m2=AL, m3=WC), 113.75),
    (10, dict(force=400, d=4, length1=20, length2=5, m1=S52, m2=BR, m3=RU), 134.69),
    (11, dict(force=100, d1=10, d2=30, m1=WC, m2=ST), 137.59),
    (11, dict(force=400, d1=3, d2=100, m1=RU, m2=BR), 753.05),
    (11, dict(force=400, d1=50, d2=2, m1=RU, m2=BR), 443.01),
    (12, dict(force=100, d1=10, d2=30, m1=WC, m2=ST), 122.44),
    (12, dict(force=400, d1=4, d2=50, m1=RU, m2=BR), 671.45),
    (12, dict(force=400, d1=20, d2=21, m1=RU, m2=BR), 213.54),
    (13, dict(force=100, d1=5, d2=50, angle=30, m1=WC, m2=ST), 333.44),
    (13, dict(force=300, d1=3, d2=25, angle=to_base(1, "angle", "rad"), m1=RU, m2=S52), 394.63),
    (13, dict(force=300, d1=20, d2=15, angle=to_base(1650, "angle", "min"), m1=RU, m2=S52), 606.0),
    (14, dict(force=100, d1=5, d2=50, d3=54, angle1=40, angle2=20, m1=WC, m2=ST), 326.95),
    (14, dict(force=100, d1=5, d2=20, d3=80, angle1=45, angle2=7, m1=WC, m2=ST), 387.8),
    (14, dict(force=300, d1=4, d2=30, d3=33, angle1=50, angle2=30, m1=RU, m2=S52), 552.96),
    (15, dict(force=100, d1=5, d2=50, d3=54, angle1=40, angle2=20, m1=WC, m2=ST), 174.56),
    (15, dict(force=100, d1=3, d2=20, d3=80, angle1=45, angle2=7, m1=WC, m2=ST), 234.42),
    (15, dict(force=300, d1=4, d2=30, d3=33, angle1=50, angle2=30, m1=RU, m2=S52), 333.75),
    (16, dict(force=100, d1=5, d2=50, angle=30, m1=WC, m2=ST), 179.43),
    (16, dict(force=300, d1=2, d2=25, angle=55, m1=RU, m2=S52), 268.65),
]

# All 24 materials in pairs: Case 1 with force 445 N, diameters 10 and 30 mm.
NIST_MATERIALS = [913.71, 464.28, 479.82, 864.21, 1310.52, 791.48,
                  469.96, 786.94, 739.15, 529.4, 246.44, 645.18]


class AgainstNist(unittest.TestCase):
    def check(self, got, nist):
        # NIST rounds to 1 nm and then converts, and interpolates the elliptic integrals.
        self.assertLessEqual(abs(got - nist), 0.025 + 3e-4 * nist, f"got {got:.2f}, NIST {nist}")

    def test_cases(self):
        for number, inputs, nist in NIST:
            with self.subTest(case=number, inputs=inputs):
                self.check(calculate(number, **inputs).microinches, nist)

    def test_materials(self):
        names = list(MATERIALS)
        for m1, m2, nist in zip(names[::2], names[1::2], NIST_MATERIALS, strict=True):
            with self.subTest(m1=m1, m2=m2):
                self.check(calculate(1, force=445, d1=10, d2=30, m1=m1, m2=m2).microinches, nist)


class Case7(unittest.TestCase):
    """NIST's Case 7 is up to 2.6 % low, so it is checked by consistency instead."""

    BASE = dict(force=400, m1=ST, m2=ST)

    def test_right_angle_equals_case_6(self):
        for d1, d2 in ((40, 10), (20, 19.9), (100, 2)):
            seven = calculate(7, d1=d1, d2=d2, angle=90, **self.BASE).compression_mm
            six = calculate(6, d1=d1, d2=d2, **self.BASE).compression_mm
            self.assertAlmostEqual(seven / six, 1, places=10)

    def test_supplementary_angles_match(self):
        a = calculate(7, d1=40, d2=10, angle=60, **self.BASE).compression_mm
        b = calculate(7, d1=40, d2=10, angle=120, **self.BASE).compression_mm
        self.assertAlmostEqual(a / b, 1, places=12)

    def test_close_to_nist(self):
        for angle, nist in ((10, 144.81), (30, 247.08), (60, 318.82), (90, 339.23)):
            got = calculate(7, d1=40, d2=10, angle=angle, **self.BASE).microinches
            self.assertLess(abs(got / nist - 1), 0.014)


class Theory(unittest.TestCase):
    def test_paper_tables(self):
        # Tables 3 and 5: A/B, K, -(1/e)dE/de
        for ratio, k, d in (
            (1.0, 1.5708, 0.7854), (0.99, 1.5761, 0.7894), (0.75, 1.7249, 0.9037),
            (0.5, 1.9521, 1.0874), (0.25, 2.3595, 1.4391), (0.1, 2.9142, 1.9507),
            (0.05, 3.3342, 2.3536),
        ):
            got_k, got_d, _ = ellipse_functions(ratio)
            self.assertAlmostEqual(got_k, k, delta=1.1e-4)
            self.assertAlmostEqual(got_d, d, delta=1.1e-4)

    def test_smooth_near_circular(self):
        for ratio in (1 - 1e-6, 1 - 1e-8, 1 - 2e-9):
            self.assertAlmostEqual(ellipse_functions(ratio)[0], 1.5707963, places=5)

    def test_symmetric_vees_match_asymmetric(self):
        for sym, asym in ((13, 14), (16, 15)):
            a = calculate(sym, force=50, d1=4, d2=30, angle=35, m1=RU, m2=ST)
            b = calculate(asym, force=50, d1=4, d2=30, d3=30, angle1=35, angle2=35, m1=RU, m2=ST)
            self.assertAlmostEqual(a.compression_mm / b.compression_mm, 1, places=12)

    def test_sphere_pressure_balances_load(self):
        c = calculate(2, force=100, d=10, m1=ST, m2=ST).contacts[0]
        self.assertAlmostEqual(c.semi_major, c.semi_minor)
        # Circular contact: alpha = 2 a^2 / D
        self.assertAlmostEqual(c.compression, 2 * c.semi_major**2 / 10, places=10)


class Validation(unittest.TestCase):
    def test_every_case_runs_with_its_defaults(self):
        for number, case in CASES.items():
            with self.subTest(case=number):
                r = calculate(number, **{f.key: f.default for f in case.fields})
                self.assertGreater(r.compression_mm, 0)
                self.assertEqual(r.warnings, ())

    def test_bad_inputs(self):
        ok = dict(force=10, d1=10, d2=20, m1=ST, m2=ST)
        bad = [
            (1, {**ok, "force": 0}), (1, {**ok, "d1": -1}), (1, {**ok, "d1": float("nan")}),
            (1, {**ok, "m1": "Cheese"}), (1, {**ok, "extra": 1}), (1, dict(force=10)),
            (4, {**ok, "d2": 10}), (12, {**ok, "d2": 5}),
            (7, {**ok, "angle": 180}), (13, {**ok, "angle": 90}), (99, ok),
        ]
        for number, inputs in bad:
            with self.subTest(case=number, inputs=inputs), self.assertRaises(ValueError):
                calculate(number, **inputs)
        for e, nu in ((0, 0.3), (200, 0.6), (200, -0.1)):
            with self.assertRaises(ValueError):
                Material("bad", e, nu)

    def test_warns_when_contact_is_too_large(self):
        r = calculate(4, force=445, d1=10, d2=10.001, m1=ST, m2=ST)
        self.assertTrue(r.warnings)


if __name__ == "__main__":
    unittest.main()
