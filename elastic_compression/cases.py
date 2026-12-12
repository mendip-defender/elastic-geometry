"""The sixteen geometry cases of the NIST Elastic Compression Calculator.

Each case lists its input fields, so a user interface can be generated from
``CASES`` without knowing anything about the physics. ``calculate`` is the one
function a program needs to call.
"""
from dataclasses import dataclass
from math import cos, isfinite, radians, sin, sqrt
from typing import Callable

from .hertz import Contact, line_contact, point_contact
from .materials import DEFAULT_MATERIAL, MATERIALS, Material


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str  # "force", "length", "angle" or "material"
    default: object
    hint: str = ""


@dataclass(frozen=True)
class Case:
    number: int
    group: str
    title: str
    fields: tuple
    formula: str
    solve: Callable  # inputs dict -> (compression in mm, [Contact, ...])


@dataclass(frozen=True)
class Result:
    case: Case
    compression_mm: float
    contacts: tuple
    warnings: tuple

    @property
    def micrometres(self) -> float:
        return self.compression_mm * 1e3

    @property
    def nanometres(self) -> float:
        return self.compression_mm * 1e6

    @property
    def microinches(self) -> float:
        return self.compression_mm / 25.4 * 1e6


# --- solvers ---------------------------------------------------------------


def _single(contact: Contact):
    return contact.compression, [contact]


def _sum(*contacts: Contact):
    return sum(c.compression for c in contacts), list(contacts)


def _two_spheres(i):
    c = 1 / i["d1"] + 1 / i["d2"]
    return _single(point_contact("Contact", i["force"], c, c, i["m1"], i["m2"]))


def _sphere_plane(i):
    c = 1 / i["d"]
    return _single(point_contact("Contact", i["force"], c, c, i["m1"], i["m2"]))


def _sphere_two_planes(i):
    c = 1 / i["d"]
    return _sum(
        point_contact("First plane", i["force"], c, c, i["m1"], i["m2"]),
        point_contact("Second plane", i["force"], c, c, i["m1"], i["m3"]),
    )


def _require_smaller_ball(i, surface):
    if i["d1"] >= i["d2"]:
        raise ValueError(f"The ball must be smaller than the {surface}")


def _sphere_internal_sphere(i):
    _require_smaller_ball(i, "internal spherical surface")
    c = 1 / i["d1"] - 1 / i["d2"]
    return _single(point_contact("Contact", i["force"], c, c, i["m1"], i["m2"]))


def _equal_crossed(i):
    c = 1 / i["d"]
    return _single(point_contact("Contact", i["force"], c, c, i["m1"], i["m2"]))


def _unequal_crossed(i):
    return _single(
        point_contact("Contact", i["force"], 1 / i["d1"], 1 / i["d2"], i["m1"], i["m2"])
    )


def _crossed_any_angle(i):
    c1, c2, sine = 1 / i["d1"], 1 / i["d2"], sin(radians(i["angle"]))
    if abs(sine) < 1e-4:
        raise ValueError("The cylinder axes are parallel; use Case 8 instead")
    total = c1 + c2
    # (A - B)^2 = c1^2 + c2^2 + 2 c1 c2 cos(2 theta) = (A + B)^2 - 4 c1 c2 sin^2(theta)
    big = (total + sqrt(max(total**2 - 4 * c1 * c2 * sine**2, 0))) / 2
    small = c1 * c2 * sine**2 / big
    return _single(point_contact("Contact", i["force"], small, big, i["m1"], i["m2"]))


def _parallel_cylinders(i):
    c = 1 / i["d1"] + 1 / i["d2"]
    return _single(line_contact("Contact", i["force"], i["length"], c, i["m1"], i["m2"]))


def _cylinder_plane(i):
    return _single(
        line_contact("Contact", i["force"], i["length"], 1 / i["d"], i["m1"], i["m2"])
    )


def _cylinder_two_planes(i):
    c = 1 / i["d"]
    return _sum(
        line_contact("First plane", i["force"], i["length1"], c, i["m1"], i["m2"]),
        line_contact("Second plane", i["force"], i["length2"], c, i["m1"], i["m3"]),
    )


def _sphere_external_cylinder(i):
    c = 1 / i["d1"]
    return _single(
        point_contact("Contact", i["force"], c, c + 1 / i["d2"], i["m1"], i["m2"])
    )


def _sphere_internal_cylinder(i):
    _require_smaller_ball(i, "internal cylinder")
    c = 1 / i["d1"]
    return _single(
        point_contact("Contact", i["force"], c - 1 / i["d2"], c, i["m1"], i["m2"])
    )


def _vee(i, sphere: bool, t1: float, t2: float, de1: float, de2: float):
    """Sphere or cylinder seated on both flanks of a vee groove cut in a cylinder."""
    t1, t2 = radians(t1), radians(t2)
    c = 1 / i["d1"]
    contacts = []
    for name, this, other, de in (("First flank", t1, t2, de1), ("Second flank", t2, t1, de2)):
        # P / (tan(other) cos(this) + sin(this)), the force normal to the flank
        load = i["force"] * cos(other) / sin(t1 + t2)
        flank = sin(this) / de  # 1 / (DE cosec(theta))
        curv = (c, c + flank) if sphere else (flank, c)
        contacts.append(point_contact(name, load, *curv, i["m1"], i["m2"]))
    first, second = contacts
    total = (first.compression * cos(t2) + second.compression * cos(t1)) / sin(t1 + t2)
    return total, contacts


def _symmetric_vee(sphere):
    return lambda i: _vee(i, sphere, i["angle"], i["angle"], i["d2"], i["d2"])


def _asymmetric_vee(sphere):
    return lambda i: _vee(i, sphere, i["angle1"], i["angle2"], i["d2"], i["d3"])


# --- field helpers ---------------------------------------------------------

_FORCE = Field("force", "Applied force", "force", 4.45)


def _dia(key, label, hint=""):
    return Field(key, label, "length", 25.4, hint)


def _mat(key, label):
    return Field(key, label, "material", DEFAULT_MATERIAL)


_SEMI_ANGLE = "Between the groove flank and the normal to the cylinder axis"
_DE_HINT = "Diameter of the grooved cylinder at the height where contact occurs"

_POINT = "α = (2QP/a)·K,   a³ = (2QP/A)·(−(1/e)·dE/de),   Q = ¾(V₁+V₂),   V = (1−ν²)/(πE)"
_SPHERE = "α = ((3π)^⅔ / 2) · P^⅔ · (V₁+V₂)^⅔ · ({})^⅓,   V = (1−ν²)/(πE)"
_LINE = "α = p(V₁+V₂)·[1 + ln(2L²·C / ((V₁+V₂)p))],   p = P/L,   C = {},   V = (1−ν²)/(πE)"
_VEE = (
    "Normal force on each flank from P and θ; αᵢ = (2QNᵢ/aᵢ)·Kᵢ;\n"
    "α = (α₁cosθ₂ + α₂cosθ₁)·cosec(θ₁+θ₂);   {}"
)

_S, _C, _SC = "Spheres", "Cylinders", "Spheres and Cylinders"

CASES = {
    c.number: c
    for c in (
        Case(1, _S, "Two Spheres in Contact",
             (_FORCE, _dia("d1", "Diameter of first ball"), _dia("d2", "Diameter of second ball"),
              _mat("m1", "Material of first ball"), _mat("m2", "Material of second ball")),
             _SPHERE.format("1/D₁ + 1/D₂"), _two_spheres),
        Case(2, _S, "Sphere in Contact with Plane",
             (_FORCE, _dia("d", "Diameter of ball"),
              _mat("m1", "Material of ball"), _mat("m2", "Material of plane")),
             _SPHERE.format("1/D"), _sphere_plane),
        Case(3, _S, "Sphere Between Two Parallel Planes",
             (_FORCE, _dia("d", "Diameter of ball"), _mat("m1", "Material of ball"),
              _mat("m2", "Material of first plane"), _mat("m3", "Material of second plane")),
             "Sum of two contacts, each:  " + _SPHERE.format("1/D"), _sphere_two_planes),
        Case(4, _S, "Sphere in Contact with Internal Spherical Surface",
             (_FORCE, _dia("d1", "Diameter of ball"),
              Field("d2", "Diameter of internal spherical surface", "length", 50.8,
                    "Must be larger than the ball"),
              _mat("m1", "Material of ball"), _mat("m2", "Material of internal spherical surface")),
             _SPHERE.format("1/D_ball − 1/D_surface"), _sphere_internal_sphere),
        Case(5, _C, "Equal Diameter Cylinders Crossed with Axes at Right Angles",
             (_FORCE, _dia("d", "Diameter of cylinders"),
              _mat("m1", "Material of first cylinder"), _mat("m2", "Material of second cylinder")),
             _SPHERE.format("1/D"), _equal_crossed),
        Case(6, _C, "Unequal Diameter Cylinders Crossed with Axes at Right Angles",
             (_FORCE, _dia("d1", "Diameter of first cylinder"),
              _dia("d2", "Diameter of second cylinder"),
              _mat("m1", "Material of first cylinder"), _mat("m2", "Material of second cylinder")),
             _POINT + "\nA = 1/D_larger,   B = 1/D_smaller", _unequal_crossed),
        Case(7, _C, "Unequal Diameter Cylinders Crossed with Axes at Any Angle",
             (_FORCE, _dia("d1", "Diameter of first cylinder"),
              _dia("d2", "Diameter of second cylinder"),
              _mat("m1", "Material of first cylinder"), _mat("m2", "Material of second cylinder"),
              Field("angle", "Angle between cylinders", "angle", 45.0)),
             _POINT + "\nA+B = 1/D₁ + 1/D₂,   (A−B)² = 1/D₁² + 1/D₂² + 2cos2θ/(D₁D₂)",
             _crossed_any_angle),
        Case(8, _C, "Two Cylinders in Contact with Axes Parallel",
             (_FORCE, _dia("d1", "Diameter of longer cylinder"),
              _dia("d2", "Diameter of shorter cylinder"),
              _mat("m1", "Material of longer cylinder"), _mat("m2", "Material of shorter cylinder"),
              _dia("length", "Length of shorter cylinder", "Length of the line of contact")),
             _LINE.format("1/D₁ + 1/D₂"), _parallel_cylinders),
        Case(9, _C, "Cylinder in Contact with Plane",
             (_FORCE, _dia("d", "Diameter of cylinder"),
              _mat("m1", "Material of cylinder"), _mat("m2", "Material of plane"),
              _dia("length", "Length of contact")),
             _LINE.format("1/D"), _cylinder_plane),
        Case(10, _C, "Cylinder Between Two Parallel Planes",
             (_FORCE, _dia("d", "Diameter of cylinder"), _mat("m1", "Material of cylinder"),
              _mat("m2", "Material of first plane"), _mat("m3", "Material of second plane"),
              _dia("length1", "Length of contact on first plane"),
              _dia("length2", "Length of contact on second plane")),
             "Sum of two contacts, each:  " + _LINE.format("1/D"), _cylinder_two_planes),
        Case(11, _SC, "Sphere in Contact with External Cylinder",
             (_FORCE, _dia("d1", "Diameter of ball"), _dia("d2", "Diameter of cylinder"),
              _mat("m1", "Material of ball"), _mat("m2", "Material of cylinder")),
             _POINT + "\nA = 1/D₁,   B = 1/D₁ + 1/D₂", _sphere_external_cylinder),
        Case(12, _SC, "Sphere in Contact with Internal Cylinder",
             (_FORCE, _dia("d1", "Diameter of ball"),
              Field("d2", "Diameter of internal cylinder", "length", 50.8,
                    "Must be larger than the ball"),
              _mat("m1", "Material of ball"), _mat("m2", "Material of cylinder")),
             _POINT + "\nA = 1/D₁ − 1/D₂,   B = 1/D₁", _sphere_internal_cylinder),
        Case(13, _SC, "Sphere in Contact with Symmetrical Cylindrical Vee Groove",
             (_FORCE, _dia("d1", "Diameter of ball"),
              _mat("m1", "Material of ball"), _mat("m2", "Material of vee groove"),
              Field("angle", "Semi-angle of vee groove", "angle", 45.0, _SEMI_ANGLE),
              _dia("d2", "Diameter of vee cylinder at contact", _DE_HINT)),
             _VEE.format("θ₁ = θ₂ = θ,   A = 1/D,   B = 1/D + sinθ/D_E"), _symmetric_vee(True)),
        Case(14, _SC, "Sphere in Contact with Asymmetrical Cylindrical Vee Groove",
             (_FORCE, _dia("d1", "Diameter of ball"),
              _mat("m1", "Material of ball"), _mat("m2", "Material of vee groove"),
              Field("angle1", "Angle of first (flatter) flank", "angle", 45.0, _SEMI_ANGLE),
              Field("angle2", "Angle of second (steeper) flank", "angle", 45.0, _SEMI_ANGLE),
              _dia("d2", "Vee cylinder diameter at first flank contact", _DE_HINT),
              _dia("d3", "Vee cylinder diameter at second flank contact", _DE_HINT)),
             _VEE.format("Aᵢ = 1/D,   Bᵢ = 1/D + sinθᵢ/D_Eᵢ"), _asymmetric_vee(True)),
        Case(15, _SC, "Cylinder in Contact with Asymmetrical Cylindrical Vee Groove",
             (_FORCE, _dia("d1", "Diameter of cylinder"),
              _mat("m1", "Material of cylinder"), _mat("m2", "Material of vee cylinder"),
              Field("angle1", "Angle of first (flatter) flank", "angle", 45.0, _SEMI_ANGLE),
              Field("angle2", "Angle of second (steeper) flank", "angle", 45.0, _SEMI_ANGLE),
              _dia("d2", "Vee cylinder diameter at first flank contact", _DE_HINT),
              _dia("d3", "Vee cylinder diameter at second flank contact", _DE_HINT)),
             _VEE.format("Aᵢ = sinθᵢ/D_Eᵢ,   Bᵢ = 1/D"), _asymmetric_vee(False)),
        Case(16, _SC, "Cylinder in Contact with Symmetrical Cylindrical Vee Groove",
             (_FORCE, _dia("d1", "Diameter of cylinder"),
              _mat("m1", "Material of cylinder"), _mat("m2", "Material of vee cylinder"),
              Field("angle", "Semi-angle of vee groove", "angle", 45.0, _SEMI_ANGLE),
              _dia("d2", "Diameter of vee cylinder at contact", _DE_HINT)),
             _VEE.format("θ₁ = θ₂ = θ,   A = sinθ/D_E,   B = 1/D"), _symmetric_vee(False)),
    )
}


def _clean(case: Case, inputs: dict) -> dict:
    known = {f.key for f in case.fields}
    if unknown := set(inputs) - known:
        raise ValueError(f"Case {case.number} has no input named {', '.join(sorted(unknown))}")
    values = {}
    for f in case.fields:
        if f.key not in inputs:
            raise ValueError(f"{f.label} is missing")
        value = inputs[f.key]
        if f.kind == "material":
            if isinstance(value, str):
                if value not in MATERIALS:
                    raise ValueError(f"{f.label}: unknown material '{value}'")
                value = MATERIALS[value]
            elif not isinstance(value, Material):
                raise ValueError(f"{f.label} must be a material")
        else:
            value = float(value)
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{f.label} must be greater than 0")
            if f.kind == "angle" and case.number >= 13 and value >= 90:
                raise ValueError(f"{f.label} must be less than 90°")
        values[f.key] = value
    return values


def calculate(case_number: int, **inputs) -> Result:
    """Calculate one case. Forces in N, lengths in mm, angles in degrees.

    Materials are a name from ``MATERIALS`` or a ``Material`` object.
    Raises ValueError with a readable message if an input is not usable.

    >>> round(calculate(1, force=4.45, d1=25.4, d2=25.4,
    ...                 m1="Steel [1% Carbon]", m2="Steel [1% Carbon]").micrometres, 3)
    0.519
    """
    if case_number not in CASES:
        raise ValueError(f"There is no case {case_number}; choose 1 to 16")
    case = CASES[case_number]
    values = _clean(case, inputs)
    compression, contacts = case.solve(values)

    warnings = []
    smallest = min(v for k, v in values.items() if k in ("d", "d1", "d2", "d3"))
    for c in contacts:
        width = c.semi_minor if c.kind == "line" else c.semi_major
        if width > 0.1 * smallest:
            warnings.append(
                f"{c.name}: the contact area is large compared with the smallest diameter, "
                "so Hertz theory is unreliable here."
            )
        if c.kind == "line" and c.semi_minor > 0.1 * c.semi_major:
            warnings.append(
                f"{c.name}: the contact is short compared with its width, "
                "so the line-contact formula is unreliable here."
            )
    return Result(case, compression, tuple(contacts), tuple(warnings))
