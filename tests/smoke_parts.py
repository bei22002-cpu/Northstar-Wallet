"""Build every part in isolation and report bbox/volume, so a geometry fault
points at one function instead of failing the whole assembly."""

import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cad import parts

CASES = [
    ("wallet_shell", lambda: parts.wallet_shell()),
    ("wallet_stiffener", lambda: parts.wallet_stiffener()),
    ("wallet_liner", lambda: parts.wallet_liner()),
    ("card_slot_film", lambda: parts.card_slot_film()),
    ("cards", lambda: parts.cards()),
    ("wallet_block", lambda: parts.wallet_block()),
    ("bag_deployed", lambda: parts.bag_deployed()),
    ("bag_rolled_stowed", lambda: parts.bag_rolled_stowed()),
    ("bag_rolled_sealed", lambda: parts.bag_rolled_sealed()),
    ("batten", lambda: parts.batten()),
    ("buckle_female", lambda: parts.buckle_female()),
    ("buckle_male", lambda: parts.buckle_male()),
    ("strap", lambda: parts.strap([(0, -3, 30), (0, -8, 0), (0, -6, -12), (0, 4, -16)])),
    ("bartack", lambda: parts.bartack(30.0)),
]


def main() -> int:
    failures = 0
    for name, fn in CASES:
        try:
            wp = fn()
            solid = wp.val()
            bb = solid.BoundingBox()
            vol = solid.Volume()
            print(
                f"  OK   {name:<20} "
                f"bbox X[{bb.xmin:8.2f},{bb.xmax:8.2f}] "
                f"Y[{bb.ymin:7.2f},{bb.ymax:7.2f}] "
                f"Z[{bb.zmin:8.2f},{bb.zmax:8.2f}]  vol={vol:10.1f} mm3"
            )
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"  FAIL {name:<20} {type(exc).__name__}: {exc}")
            traceback.print_exc()
    print(f"\n{len(CASES) - failures}/{len(CASES)} parts built")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
