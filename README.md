# Elastic Compression Calculator

Calculates how much spheres, cylinders and planes compress elastically where they touch.
It covers the 16 geometry cases of the
[NIST Elastic Compression Calculator](https://emtoolbox.nist.gov/Elastic/GeometryCases.asp).

## Download

Get `ElasticCompression.exe` from the
[latest release](https://github.com/mendip-defender/elastic-geometry/releases/latest).
It is a single file for 64-bit Windows and does not need Python. It is not code-signed, so
Windows SmartScreen may warn you the first time you open it.

## Use from source

This needs Python 3.10 or newer, with no extra packages.

| To do this | Run |
| --- | --- |
| Open the window | `python app.py` |
| Run the tests | `python -m unittest discover tests` |
| Build `dist\ElasticCompression.exe` | `.\build_exe.ps1` (downloads PyInstaller) |

From your own code:

```python
from elastic_compression import calculate, Material, to_base

r = calculate(2, force=to_base(2, "force", "lbf"), d=5,
              m1="Ruby [Synthetic Sapphire]", m2=Material("My alloy", 70, 0.33))
print(r.micrometres, r.contacts[0].max_pressure, r.warnings)
```

Forces are in N, lengths in mm, angles in degrees and Young's modulus in GPa.
`CASES[n].fields` lists the inputs each case needs.

To publish a new version, change `__version__` in `elastic_compression/__init__.py`, commit, then
push an annotated tag with the same number (`git tag -a v1.0.1`). GitHub Actions tests the code,
builds the `.exe` and publishes the release, using the tag's message as the release notes.

## Files

| File | Contents |
| --- | --- |
| `elastic_compression/hertz.py` | Point-contact and line-contact formulas |
| `elastic_compression/cases.py` | The 16 cases, their inputs, and `calculate()` |
| `elastic_compression/materials.py` | NIST's 24 materials |
| `elastic_compression/units.py` | Unit conversion |
| `elastic_compression/gui.py` | The window |

## Sources

- Formulas: M. J. Puttock and E. G. Thwaite, *Elastic Compression of Spheres and Cylinders at
  Point and Line Contact*, National Standards Laboratory Technical Paper No. 25, CSIRO, 1969.
  This is the paper NIST cites; the NIST pages do not print the formulas.
- Material values: read from the NIST calculator in December 2026.

This is not a NIST product and NIST has not endorsed it.

## Agreement with NIST

Every case except Case 7 agrees with NIST's calculator to within 0.04 % (40 comparisons,
plus all 24 materials).

**Case 7 (cylinders crossed at any angle) differs on purpose.** NIST's result is up to 2.6 % lower
in the comparisons made. At 90° Case 7 is the same geometry as Case 6, but NIST gives different
answers for the two: 8.616 µm and 8.726 µm for 400 N on 40 mm and 10 mm steel cylinders. This code
follows the published formula, which gives 8.727 µm for both.

## Limits

- The formulas assume smooth, frictionless, homogeneous surfaces within their elastic limit.
  The program shows the maximum contact pressure but does not check it against a material limit.
- Material values are approximate. NIST notes that alloys can vary by 10 % or more.
- A warning appears when the contact area is too large for the theory to be reliable.

## Licence

Free to use, change and share, including commercially, under the [MIT licence](LICENSE).
