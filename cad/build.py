# Copyright (c) 2026 John Beimfohr. All rights reserved.
"""Build and export the CAD package.

    python -m cad.build            # everything
    python -m cad.build --states stowed
    python -m cad.build --no-patterns

Outputs land in export/:
    step/     coloured assemblies plus individual parts (AP214)
    stl/      meshes for viewing and 3D-printed mock-up formers
    gltf/     web-viewable assemblies
    dxf/      flat patterns for cutting soft goods
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import cadquery as cq
from cadquery import exporters

from . import assembly, geometry as g, parts
from .params import MATERIALS, P

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "export"


def _out(sub: str, name: str) -> Path:
    d = EXPORT / sub
    d.mkdir(parents=True, exist_ok=True)
    return d / name


# --------------------------------------------------------------------------
# flat patterns
# --------------------------------------------------------------------------

def _pattern(points: list[tuple[float, float]]) -> cq.Workplane:
    return cq.Workplane("XY").polyline(points).close()


def flat_patterns() -> dict[str, cq.Workplane]:
    """2D cut files. Soft goods are made from flat stock, so these are the
    drawings a factory actually needs; seam allowance is added on top."""
    w, b, c = P.wallet, P.bag, P.card
    sa = b.laminate_t * 0 + 6.0  # 6 mm seam/weld allowance

    return {
        "wallet_shell": _pattern(g.rounded_rect(w.width + 2 * sa, w.height + 2 * sa, w.corner_r)),
        "wallet_liner": _pattern(g.rounded_rect(w.width + 2 * sa, w.height + 2 * sa, w.corner_r)),
        "wallet_stiffener": _pattern(
            g.rounded_rect(w.width - 2 * w.stiffener_inset,
                           w.height - 2 * w.stiffener_inset,
                           max(1.0, w.corner_r - w.stiffener_inset))
        ),
        "card_slot_film": _pattern(
            g.rounded_rect(w.width - 2 * w.slot_inset_x + 2 * sa,
                           w.slot_height + 2 * sa, 4.0)
        ),
        # The bag is one wrapped panel: girth x length, plus weld allowance.
        "bag_panel": _pattern(
            g.rounded_rect(
                2 * (b.panel_w + b.depth) + 2 * sa,
                b.panel_l + 2 * sa,
                8.0,
            )
        ),
        "batten_channel": _pattern(
            g.rounded_rect(2 * (b.panel_w + b.depth) + 2 * sa,
                           b.batten_d * 3.2 + 2 * sa, 2.0)
        ),
        "card_reference_id1": _pattern(
            g.rounded_rect(c.width, c.height, c.corner_r)
        ),
    }


# --------------------------------------------------------------------------
# exporters
# --------------------------------------------------------------------------

def export_states(names: list[str]) -> list[str]:
    log = []
    for name in names:
        assy = assembly.STATES[name]()

        step = _out("step", f"northstar_wallet_{name}.step")
        assy.save(str(step))
        log.append(f"step/{step.name}")

        compound = assy.toCompound()
        stl = _out("stl", f"northstar_wallet_{name}.stl")
        exporters.export(
            compound, str(stl),
            tolerance=P.tol.linear_deflection,
            angularTolerance=P.tol.angular_deflection,
        )
        log.append(f"stl/{stl.name}")

        try:
            gltf = _out("gltf", f"northstar_wallet_{name}.glb")
            assy.save(str(gltf), exportType="GLTF")
            log.append(f"gltf/{gltf.name}")
        except Exception as exc:  # noqa: BLE001
            log.append(f"gltf/{name} SKIPPED ({type(exc).__name__}: {exc})")
    return log


def export_parts() -> list[str]:
    """Individual solids, so each can be dropped into a tech pack on its own."""
    catalogue = {
        "wallet_shell": parts.wallet_shell,
        "wallet_stiffener": parts.wallet_stiffener,
        "wallet_liner": parts.wallet_liner,
        "card_slot_film": parts.card_slot_film,
        "cards": parts.cards,
        "bag_deployed": parts.bag_deployed,
        "bag_rolled_stowed": parts.bag_rolled_stowed,
        "bag_rolled_sealed": parts.bag_rolled_sealed,
        "batten": parts.batten,
        "buckle_female": parts.buckle_female,
        "buckle_male": parts.buckle_male,
    }
    log = []
    for name, fn in catalogue.items():
        path = _out("step/parts", f"{name}.step")
        exporters.export(fn().val(), str(path))
        log.append(f"step/parts/{path.name}")
    return log


def export_patterns() -> list[str]:
    log = []
    for name, wp in flat_patterns().items():
        path = _out("dxf", f"{name}.dxf")
        exporters.exportDXF(wp, str(path))
        log.append(f"dxf/{path.name}")
    return log


def export_bom() -> str:
    """BOM with volumes measured off the solids rather than typed in."""
    rows = []
    measured = {
        "wallet_shell": parts.wallet_shell,
        "wallet_stiffener": parts.wallet_stiffener,
        "wallet_liner": parts.wallet_liner,
        "card_slot": parts.card_slot_film,
        "bag": parts.bag_deployed,
        "batten": parts.batten,
        "buckle": parts.buckle_female,
    }
    for key, (material, _rgb) in MATERIALS.items():
        fn = measured.get(key)
        vol = f"{fn().val().Volume():.1f}" if fn else ""
        rows.append({"part": key, "material": material, "volume_mm3": vol})

    path = _out("", "bom.csv")
    with path.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=["part", "material", "volume_mm3"])
        wr.writeheader()
        wr.writerows(rows)
    return "bom.csv"


def _sealed_volume_ml() -> float:
    """Litres enclosed once sealed.

    Uses the true rounded cross-section area, not width x depth, which
    over-states it by about 5 percent.
    """
    area = abs(g.polygon_area(
        g.rounded_rect(P.bag.panel_w, P.bag.depth, P.bag.corner_r, n=400)
    ))
    return area * parts.sealed_usable_depth() / 1e6


def write_dimension_report() -> str:
    """Derived dimensions, so the spec can be checked against the model."""
    roll_r = g.archimedean_outer_r(P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l)
    turns = g.archimedean_turns(P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l)
    used = parts.sealed_roll_material_length()
    usable = parts.sealed_usable_depth()

    lines = [
        "# Derived dimensions",
        "",
        "Generated by `python -m cad.build`. These are measured from the model,",
        "not typed in, so they are the numbers to trust.",
        "",
        "| Quantity | Value |",
        "| --- | --- |",
        f"| Wallet | {P.wallet.width:.0f} x {P.wallet.height:.0f} mm |",
        f"| Wallet thickness, empty | {P.wallet.thickness:.2f} mm |",
        f"| Wallet thickness, loaded | {P.wallet.thickness_loaded:.2f} mm |",
        f"| Bag flat panel | {P.bag.panel_w:.0f} x {P.bag.panel_l:.0f} mm |",
        f"| Stowed roll diameter | {2 * roll_r:.2f} mm |",
        f"| Stowed roll turns | {turns:.1f} |",
        f"| Stowed envelope | {P.wallet.width:.0f} x "
        f"{P.wallet.height + 2 * roll_r:.0f} x {2 * roll_r:.1f} mm |",
        f"| Material used by sealing roll | {used:.0f} mm |",
        f"| Usable depth when sealed | {usable:.0f} mm |",
        f"| Sealed volume | {_sealed_volume_ml():.2f} L |",
        f"| Roll-downs to seal | {P.roll.seal_turns} |",
    ]
    path = _out("", "derived-dimensions.md")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "derived-dimensions.md"


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the Northstar wallet CAD package")
    ap.add_argument("--states", nargs="*", default=list(assembly.STATES),
                    choices=list(assembly.STATES))
    ap.add_argument("--no-parts", action="store_true")
    ap.add_argument("--no-patterns", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    written: list[str] = []

    print("building states ...")
    written += export_states(args.states)
    if not args.no_parts:
        print("exporting parts ...")
        written += export_parts()
    if not args.no_patterns:
        print("exporting flat patterns ...")
        written += export_patterns()
    written.append(export_bom())
    written.append(write_dimension_report())

    print(f"\nwrote {len(written)} files to {EXPORT} in {time.time() - t0:.1f}s")
    for w in written:
        print(f"  {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
