# CAD model

A parametric B-rep model of the wallet built with [CadQuery](https://cadquery.readthedocs.io)
on the OpenCascade kernel. Every dimension derives from `cad/params.py`, so
changing one value there rebuilds the whole package consistently.

## Build

```bash
pip install -r requirements.txt
python -m cad.build                      # everything
python -m cad.build --states stowed      # one state
python -m cad.build --no-patterns        # skip DXF
python tools/render_previews.py          # preview PNGs
python -m pytest tests -q                # geometry checks
```

A full build takes about 35 seconds and writes to `export/`.

## Layout

| Module | Role |
| --- | --- |
| `cad/params.py` | Every dimension, material and colour. The single source of truth |
| `cad/geometry.py` | Spiral and rounded-rect maths. No CAD dependency, so it is unit-testable |
| `cad/parts.py` | One function per physical part, positioned in the assembly frame |
| `cad/assembly.py` | The three states, with colours and part names |
| `cad/build.py` | Export and reporting |

## Coordinate frame

```
X  wallet width      (100 mm, and the roll axis)
Y  wallet thickness  (-Y is the front face, where the buckle sits)
Z  wallet height     (up; the bag deploys downward into -Z)
```

The origin is the centre of the wallet's bottom edge — the weld line where the
bag joins the wallet, which is the datum every other feature is measured from.

## The three states

| State | What it shows |
| --- | --- |
| `stowed` | Bag spiralled into a 12.4 mm cylinder under the wallet, strap clamped |
| `deployed` | Bag unrolled to its full 280 mm, mouth open, buckle released |
| `sealed` | Mouth rolled up four turns against the wallet, 176 mm of dry depth below |

## How the roll is modelled

A roll is prismatic along its own axis, so the spiral is drawn once as a 2D
cross-section in the YZ plane and extruded along X. That avoids sweeping a
profile along a 3D helix, which is slow and fragile in OpenCascade at 0.3 mm
wall thickness.

Two spiral types are used:

- **Archimedean** for the stowed roll, where the bag wraps a round core. The
  sweep angle is solved numerically so the centreline length equals the flat
  panel length exactly — material is conserved rather than approximated.
- **Racetrack** for the sealed closure. A roll-top folds about a horizontal
  axis, so the bundle wraps the *collapsed* mouth and comes out flattened, not
  round. Modelling it as a circle would understate how much panel the closure
  consumes.

## Outputs

| Path | Contents |
| --- | --- |
| `export/step/` | Coloured AP214 assemblies, one per state |
| `export/step/parts/` | 11 individual parts for tech-pack use |
| `export/stl/` | Meshes for viewing and printed mock-up formers |
| `export/gltf/` | `.glb` assemblies for web/quick viewing |
| `export/dxf/` | Flat patterns with 6 mm weld allowance — what a cutter needs |
| `export/preview/` | Rendered PNGs, 3 views per state |
| `export/bom.csv` | BOM with volumes measured off the solids |
| `export/derived-dimensions.md` | Key dimensions, regenerated every build |

`export/` is generated and git-ignored; rebuild rather than commit it.

## Tests

`tests/test_geometry.py` checks the maths that the solids depend on:

- the spiral centreline length equals the flat panel length
- the spiral annulus area equals flat stock area (material conservation)
- layer pitch exceeds stock thickness, so turns cannot self-intersect
- the stowed roll stays under 13 mm
- a 163 mm phone fits the sealed depth
- the sealed bundle is flatter than it is tall

`tests/smoke_parts.py` builds all 14 parts in isolation and prints bounding
boxes and volumes, so a geometry fault points at one function rather than
failing the whole assembly.

## Known simplifications

This is a rigid-body idealisation of a soft product. Specifically:

- Fabric is modelled at constant thickness with no drape, stretch or wrinkling.
  The deployed pouch is drawn in its loaded shape; in reality it is limp.
- The spiral uses a constant layer pitch. A real roll tightens toward the core.
- Weld laps are represented by the 6 mm allowance on the DXF patterns, not as
  solid geometry in the assembly.
- The buckle is dimensionally representative, not a licensed Duraflex part.
  Swap in the vendor STEP file before tooling.
