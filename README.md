# Northstar Roll-Top Wallet

A slim card wallet with a waterproof roll-top dry bag permanently welded along
its bottom edge. Stowed, the bag spirals into a 12.4 mm cylinder flush under
the wallet and it reads as an ordinary minimalist wallet. Unrolled, it opens
into a 0.58 L dry bag that seals against the wallet in four roll-downs.

![Deployment sequence](renders/deployment-sequence.png)

## Key dimensions

| | |
| --- | --- |
| Wallet | 100 × 70 × 4.0 mm empty, 7.96 mm with 6 cards and cash |
| Stowed envelope | 100 × 82 × 15.2 mm |
| Bag flat panel | 100 × 280 mm |
| Sealed volume | 0.58 L, 176 mm usable depth |
| Fits | 6.9" phone (163 × 78 × 8.5 mm), keys, cash |
| Target mass | ≤ 85 g |

Every figure is derived from the CAD model rather than estimated —
`export/derived-dimensions.md` is regenerated on each build.

## Contents

| Path | What it is |
| --- | --- |
| [`docs/design-spec.md`](docs/design-spec.md) | Design spec — architecture, materials, BOM, construction, waterproofing test plan |
| [`docs/cad.md`](docs/cad.md) | CAD model: how to build it, how the roll is modelled, known simplifications |
| [`docs/in-depth-interview.md`](docs/in-depth-interview.md) | Separate in-depth interview guide for concept validation |
| `cad/` | Parametric CadQuery model. `params.py` is the single source of truth |
| `tests/` | Geometry checks and a per-part smoke build |
| `tools/` | Preview renderer |
| `renders/` | Concept renders, construction diagram, CAD previews |
| `reference/` | The original hand sketch this is derived from |

## Build the CAD

```bash
pip install -r requirements.txt
python -m cad.build              # STEP, STL, GLB, DXF patterns, BOM
python tools/render_previews.py  # preview PNGs
python -m pytest tests -q
```

Outputs land in `export/` (git-ignored): coloured STEP assemblies for all three
states, 11 individual parts, DXF flat patterns with weld allowance, a measured
BOM, and preview renders.

<p align="center">
  <img src="renders/cad/northstar_wallet_stowed_iso.png" width="32%" />
  <img src="renders/cad/northstar_wallet_deployed_iso.png" width="32%" />
  <img src="renders/cad/northstar_wallet_sealed_iso.png" width="32%" />
</p>

## Status

v0.2 concept. The CAD model is a rigid-body idealisation of a soft product —
no drape or stretch — and the geometry has not been checked against a physical
mock-up. The IPX7 figure in the spec is a design target with a test plan
attached, not a tested rating.
