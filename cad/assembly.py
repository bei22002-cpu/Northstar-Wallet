# Copyright (c) 2026 John Beimfohr. All rights reserved.
"""The three product states, built as coloured, named CadQuery assemblies.

States
    stowed    bag rolled into its cylinder under the wallet, strap clamped
    deployed  bag unrolled and open, buckle released
    sealed    wallet fully enclosed in the dry bag, roll-top sealed above it
"""

from __future__ import annotations

import cadquery as cq

from . import parts
from .params import MATERIALS, P


def _col(key: str) -> cq.Color:
    r, g, b = MATERIALS[key][1]
    return cq.Color(r, g, b)


def _place_buckle(part: cq.Workplane, z: float) -> cq.Workplane:
    """Stand a buckle upright: body length along Z, thickness along Y."""
    return part.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, z))


def _add_wallet(
    assy: cq.Assembly,
    loaded: bool,
    *,
    z_shift: float = 0.0,
    with_bartacks: bool = True,
) -> cq.Assembly:
    """Add the wallet stack. ``z_shift`` moves the whole stack (used when the
    wallet rides inside the sealed bag)."""
    t = (0, 0, z_shift)

    def add(solid: cq.Workplane, name: str, key: str) -> None:
        assy.add(solid.translate(t) if z_shift else solid, name=name, color=_col(key))

    add(parts.wallet_shell(), "wallet_shell", "wallet_shell")
    add(parts.wallet_stiffener(), "wallet_stiffener", "wallet_stiffener")
    add(parts.wallet_liner(), "wallet_liner", "wallet_liner")
    add(parts.card_slot_film(loaded=loaded), "card_slot", "card_slot")
    if loaded:
        add(parts.cards(), "cards", "cards")
    if with_bartacks:
        add(parts.bartack(P.strap.anchor_z, front=False), "bartack_strap", "strap")
        add(
            parts.bartack(_FEMALE_Z + P.buckle.female_len / 2.0 + 13.0, front=True),
            "bartack_tab",
            "strap",
        )
    return assy


# --------------------------------------------------------------------------
# strap routing, per state
# --------------------------------------------------------------------------

def _strap_over_roll(roll_r: float) -> list[tuple[float, float, float]]:
    """Back anchor, down and under the roll, up the front to the buckle."""
    w = P.wallet
    y_back = w.thickness / 2.0 + P.strap.thickness / 2.0
    clear = roll_r + P.bag.wall_t + P.strap.thickness / 2.0
    return [
        (0.0, y_back, P.strap.anchor_z),
        (0.0, y_back + 0.4, 6.0),
        (0.0, clear * 0.92, -roll_r * 0.55),
        (0.0, 0.0, -clear),
        (0.0, -clear * 0.92, -roll_r * 0.55),
        (0.0, -clear * 0.75, 4.0),
    ]


def _strap_loose() -> list[tuple[float, float, float]]:
    """Unclipped: the tail hangs down the back of the open bag."""
    w = P.wallet
    y_back = w.thickness / 2.0 + P.strap.thickness / 2.0
    return [
        (0.0, y_back, P.strap.anchor_z),
        (0.0, y_back + 1.0, 2.0),
        (0.0, y_back + 4.0, -14.0),
        (0.0, y_back + 7.0, -30.0),
    ]


def _tab_points(female_top_z: float) -> list[tuple[float, float, float]]:
    """Short front tab carrying the mating buckle half."""
    w = P.wallet
    y_front = -(w.thickness / 2.0 + P.strap.thickness / 2.0)
    return [
        (0.0, y_front, female_top_z + 13.0),
        (0.0, y_front - 1.4, female_top_z + 6.0),
        (0.0, y_front - 2.8, female_top_z),
    ]


def _strap_over_top_roll(roll_r: float, roll_z: float) -> list[tuple[float, float, float]]:
    """Clamp strap wrapping the sealed roll at the top of the bag."""
    clear = roll_r + P.bag.wall_t + P.strap.thickness / 2.0
    z0 = roll_z
    return [
        (0.0, clear * 0.85, z0 + clear * 0.55),
        (0.0, 0.0, z0 + clear),
        (0.0, -clear * 0.85, z0 + clear * 0.55),
        (0.0, -clear * 0.55, z0 - clear * 0.2),
        (0.0, clear * 0.55, z0 - clear * 0.2),
        (0.0, clear * 0.85, z0 + clear * 0.2),
    ]


# The buckle rides on the wallet's front face rather than below the roll, so
# the stowed envelope stays wallet height plus roll diameter and nothing more.
_MALE_Z = 6.0
_FEMALE_Z = 34.0


def _add_closure(assy: cq.Assembly, roll_r: float, clipped: bool) -> cq.Assembly:
    female_z = _FEMALE_Z
    if clipped:
        assy.add(parts.strap(_strap_over_roll(roll_r)), name="strap",
                 color=_col("strap"))
        male_z = _MALE_Z
    else:
        assy.add(parts.strap(_strap_loose()), name="strap", color=_col("strap"))
        male_z = -38.0

    female_top = female_z + P.buckle.female_len / 2.0
    assy.add(parts.strap(_tab_points(female_top)), name="buckle_tab",
             color=_col("strap"))
    assy.add(_place_buckle(parts.buckle_female(), female_z),
             name="buckle_female", color=_col("buckle"))
    assy.add(_place_buckle(parts.buckle_male(), male_z),
             name="buckle_male", color=_col("buckle"))
    return assy


def _add_top_closure(assy: cq.Assembly, roll_r: float, roll_z: float) -> cq.Assembly:
    """Closure for the sealed state: buckle sits on the roll at the bag mouth."""
    assy.add(
        parts.strap(_strap_over_top_roll(roll_r, roll_z)),
        name="strap",
        color=_col("strap"),
    )
    male_z = roll_z - 2.0
    female_z = roll_z + 18.0
    female_top = female_z + P.buckle.female_len / 2.0
    assy.add(
        parts.strap([
            (0.0, -(roll_r + 3.0), female_top + 8.0),
            (0.0, -(roll_r + 2.0), female_top + 2.0),
            (0.0, -(roll_r + 1.5), female_z),
        ]),
        name="buckle_tab",
        color=_col("strap"),
    )
    assy.add(_place_buckle(parts.buckle_female(), female_z),
             name="buckle_female", color=_col("buckle"))
    assy.add(_place_buckle(parts.buckle_male(), male_z),
             name="buckle_male", color=_col("buckle"))
    return assy


# --------------------------------------------------------------------------
# states
# --------------------------------------------------------------------------

def stowed() -> cq.Assembly:
    from . import geometry as g

    roll_r = g.archimedean_outer_r(
        P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l
    )
    assy = cq.Assembly(name="northstar_wallet_stowed")
    _add_wallet(assy, loaded=True)
    assy.add(parts.bag_rolled_stowed(), name="bag_rolled", color=_col("bag"))
    _add_closure(assy, roll_r, clipped=True)
    return assy


def deployed() -> cq.Assembly:
    assy = cq.Assembly(name="northstar_wallet_deployed")
    _add_wallet(assy, loaded=True)
    assy.add(parts.bag_deployed(), name="bag", color=_col("bag"))
    assy.add(parts.batten(), name="batten", color=_col("batten"))
    _add_closure(assy, roll_r=6.0, clipped=False)
    return assy


def sealed() -> cq.Assembly:
    """Wallet fully enclosed: pouch around it, roll-top sealed above.

    Layout (Z up):
        roll-top + buckle   at the mouth
        open pouch          hanging below
        wallet + cards      fully inside the pouch, clear of the seal
    """
    roll = parts.bag_rolled_sealed()
    bb = roll.val().BoundingBox()
    roll_half_h = (bb.zmax - bb.zmin) / 2.0
    roll_half_d = (bb.ymax - bb.ymin) / 2.0
    roll_r = max(roll_half_d, roll_half_h)

    # Mouth of the bag is the seal plane. Roll sits above it; pouch below.
    pouch_top = 0.0
    roll_z = roll_half_h + 0.5
    usable = parts.sealed_usable_depth()

    # Drop the wallet fully inside, with clearance under the seal and above
    # the pouch floor so nothing straddles the waterline.
    headroom = 18.0
    wallet_top = pouch_top - headroom
    wallet_z_shift = wallet_top - P.wallet.height
    wallet_bottom = wallet_z_shift
    if wallet_bottom <= pouch_top - usable + 5.0:
        raise RuntimeError(
            f"wallet does not fit inside sealed pouch "
            f"(bottom={wallet_bottom:.1f}, floor={pouch_top - usable:.1f})"
        )

    assy = cq.Assembly(name="northstar_wallet_sealed")
    _add_wallet(assy, loaded=True, z_shift=wallet_z_shift, with_bartacks=False)
    assy.add(
        parts.bag_pouch(usable, top_z=pouch_top),
        name="bag_pouch",
        color=_col("bag"),
    )
    assy.add(roll.translate((0, 0, roll_z)), name="bag_roll", color=_col("bag"))
    assy.add(
        parts.batten().translate((0, 0, pouch_top - P.bag.batten_d)),
        name="batten",
        color=_col("batten"),
    )
    _add_top_closure(assy, roll_r, roll_z)
    return assy


STATES = {
    "stowed": stowed,
    "deployed": deployed,
    "sealed": sealed,
}
