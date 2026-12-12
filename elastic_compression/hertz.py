"""Hertzian point and line contact, in the notation of Puttock & Thwaite (1969).

Units: force N, length mm, pressure MPa.

    V     = (1 - nu^2) / (pi E)
    Q     = 3/4 (V1 + V2)
    A, B  = curvature constants of the contact, A <= B (sums of 1/diameter)
    a, b  = semi-axes of the contact ellipse, a >= b
    e     = eccentricity, e^2 = 1 - b^2/a^2
    K, E  = complete elliptic integrals of the first and second kind, modulus e

The paper looks up K and -(1/e)dE/de in Tables 3-6; here they are computed.
"""
from dataclasses import dataclass
from math import log, pi, sqrt

from .materials import Material


@dataclass(frozen=True)
class Contact:
    """Result for a single contact, along its own normal."""

    name: str
    kind: str  # "point" or "line"
    load: float  # N, normal to the surfaces
    compression: float  # mm, normal to the surfaces
    semi_major: float  # mm (half the contact length for line contact)
    semi_minor: float  # mm
    max_pressure: float  # MPa, at the centre of the contact


def _elliptic(minor_ratio: float):
    """Return (A/B, K, -(1/e)dE/de) for a contact ellipse with b/a = minor_ratio.

    Arithmetic-geometric mean. ``s`` is 1 - E/K, summed directly so nothing is
    lost to cancellation when the ellipse is nearly circular.
    """
    e2 = 1 - minor_ratio**2
    x, y, s, weight = 1.0, minor_ratio, e2 / 2, 0.5
    while abs(x - y) > 1e-15 * x:
        c = (x - y) / 2
        x, y = (x + y) / 2, sqrt(x * y)
        weight *= 2
        s += weight * c * c
    k = pi / (2 * x)
    # -(1/e)dE/de = (K - E)/e^2   and   A/B = (b/a)^2 (K - E) / (E - (b/a)^2 K)
    return minor_ratio**2 * s / (e2 - s), k, k * s / e2


def ellipse_functions(a_over_b: float):
    """Return (K, -(1/e)dE/de, b/a) for a curvature ratio 0 < A/B <= 1."""
    if not 0 < a_over_b <= 1 + 1e-12:
        raise ValueError("A/B must be greater than 0 and no more than 1")
    if a_over_b > 1 - 1e-9:
        return pi / 2, pi / 4, 1.0
    low, high = 1e-9, 1 - 1e-12
    if _elliptic(low)[0] > a_over_b:
        raise ValueError("The contact is too close to a line contact for this case")
    while high / low - 1 > 1e-14:
        mid = sqrt(low * high)
        if mid <= low or mid >= high:
            break
        if _elliptic(mid)[0] < a_over_b:
            low = mid
        else:
            high = mid
    _, k, d = _elliptic(low)
    return k, d, low


def point_contact(
    name: str, load: float, curv1: float, curv2: float, m1: Material, m2: Material
) -> Contact:
    """Point contact with curvature constants curv1 and curv2 (1/mm, any order).

        a^3   = (2 Q P / A) . (-(1/e) dE/de)
        alpha = (2 Q P / a) . K
        p_max = 3 P / (2 pi a b)
    """
    a_curv, b_curv = sorted((curv1, curv2))
    if a_curv <= 0:
        raise ValueError("The surfaces do not form a point contact")
    k, d, ratio = ellipse_functions(a_curv / b_curv)
    q = 0.75 * (m1.v + m2.v)
    a = (2 * q * load / a_curv * d) ** (1 / 3)
    b = a * ratio
    return Contact(name, "point", load, 2 * q * load / a * k, a, b, 1.5 * load / (pi * a * b))


def line_contact(
    name: str, load: float, length: float, curvature: float, m1: Material, m2: Material
) -> Contact:
    """Line contact of the given length; curvature = 1/D1 + 1/D2 (1/D on a plane).

    With p = P / length and length = 2a:

        alpha = p (V1 + V2) [1 + ln( 8 a^2 . curvature / ((V1 + V2) p) )]
        b^2   = 2 (V1 + V2) p / curvature
        p_max = 2 p / (pi b)
    """
    v = m1.v + m2.v
    p = load / length
    b = sqrt(2 * v * p / curvature)
    if b > length / 2:
        raise ValueError("The contact is wider than it is long; line contact does not apply")
    compression = p * v * (1 + log(2 * length**2 * curvature / (v * p)))
    return Contact(name, "line", load, compression, length / 2, b, 2 * p / (pi * b))
