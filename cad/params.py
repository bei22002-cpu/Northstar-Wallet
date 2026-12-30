# Copyright (c) 2026 John Beimfohr. All rights reserved.
"""Parametric dimensions for the Northstar roll-top wallet.

All units are millimetres. Every downstream module reads from here, so changing
a value in this file propagates through the whole CAD build.

Coordinate convention for the assembly:
    X  wallet width      (the roll axis when the bag is rolled)
    Y  wallet thickness  (front/back)
    Z  wallet height     (up; the bag deploys downward into -Z)

Origin sits at the centre of the wallet's bottom edge, which is the weld line
where the bag joins the wallet.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Card:
    width: float = 85.6   # ISO/IEC 7810 ID-1
    height: float = 54.0
    thickness: float = 0.76
    corner_r: float = 3.18
    count: int = 6


@dataclass(frozen=True)
class Wallet:
    width: float = 100.0
    height: float = 70.0
    corner_r: float = 6.0

    shell_t: float = 0.6          # part 2: X-Pac / 210D TPU-faced outer
    stiffener_t: float = 0.8      # part 3: HDPE, encapsulated
    stiffener_inset: float = 2.0  # held back from the edge so welds can close
    liner_t: float = 0.6
    slot_film_t: float = 0.2      # part 4: welded TPU card slot film

    card_gap: float = 1.8         # clear space for the card stack when empty
    weld_w: float = 10.0          # part 8: 10 mm lap weld

    # card slot pocket
    slot_inset_x: float = 2.0
    slot_height: float = 48.0
    slot_bottom_z: float = 4.0

    cash_allowance: float = 1.2   # folded notes plus fabric loft

    @property
    def _hard_stack(self) -> float:
        return self.shell_t + self.stiffener_t + self.liner_t + self.slot_film_t

    @property
    def thickness(self) -> float:
        """Empty stack thickness. Spec target is 4.0 mm."""
        return self._hard_stack + self.card_gap

    @property
    def thickness_loaded(self) -> float:
        """In-use envelope: derived from the layer stack, not asserted.

        Six ID-1 cards plus a cash allowance. The earlier 12 mm figure in the
        spec was a guess; the layer stack puts it near 8 mm.
        """
        return self._hard_stack + Card().count * Card().thickness + self.cash_allowance


@dataclass(frozen=True)
class Bag:
    # Matches the wallet width exactly: the bag welds to the full bottom edge,
    # so the stowed roll finishes flush instead of overhanging.
    panel_w: float = 100.0
    # Sized backwards from the closure: a 163 mm phone plus 12 mm clearance
    # must survive the ~105 mm the sealing roll consumes. 230 mm did not fit.
    panel_l: float = 280.0     # flat panel length, unrolled
    laminate_t: float = 0.15   # part 1: 70D nylon + 0.10 TPU both faces
    depth: float = 35.0        # deployed cross-section depth when loaded
    taper: float = 0.88        # top cross-section scale vs bottom
    corner_r: float = 14.0

    batten_d: float = 1.5      # part 5: semi-rigid TPU rod
    batten_channel_t: float = 0.15
    fold_len: float = 25.0     # material consumed per roll-down

    @property
    def wall_t(self) -> float:
        """Flat stock thickness: two laminate plies face to face."""
        return 2 * self.laminate_t


@dataclass(frozen=True)
class Roll:
    """Geometry of the bag when rolled up."""

    layer_pitch: float = 0.35   # doubled laminate plus a little air
    core_r: float = 2.2         # stowed roll forms around the wallet edge
    pts_per_turn: int = 44
    seal_turns: int = 4         # spec: 4 roll-downs to seal, publish 5

    # Sealed-state roll. A roll-top closure folds about a horizontal axis, so
    # the bundle is a flattened spiral wrapping the collapsed mouth rather than
    # a round one. The core is the flattened mouth: four plies thick, and as
    # tall as half the fold length.
    seal_core_w: float = 1.2
    seal_core_h: float = 10.0
    seal_core_r: float = 0.6


@dataclass(frozen=True)
class Strap:
    width: float = 15.0         # part 6: 15 mm nylon webbing
    thickness: float = 1.6
    anchor_z: float = 30.0      # bar-tack height, must stay above the waterline
    bartack_w: float = 13.0
    bartack_h: float = 6.0


@dataclass(frozen=True)
class Buckle:
    """Part 7: 15 mm low-profile acetal side-release."""

    webbing_w: float = 15.0
    body_w: float = 20.0
    body_h: float = 8.0
    female_len: float = 22.0
    male_base_len: float = 12.0
    prong_len: float = 16.0
    prong_t: float = 1.8
    wall_t: float = 1.6
    tip_bulge: float = 1.4


@dataclass(frozen=True)
class Tolerance:
    linear_deflection: float = 0.05
    angular_deflection: float = 0.2


@dataclass(frozen=True)
class Params:
    wallet: Wallet = field(default_factory=Wallet)
    card: Card = field(default_factory=Card)
    bag: Bag = field(default_factory=Bag)
    roll: Roll = field(default_factory=Roll)
    strap: Strap = field(default_factory=Strap)
    buckle: Buckle = field(default_factory=Buckle)
    tol: Tolerance = field(default_factory=Tolerance)


P = Params()


# Material and finish metadata, carried into the STEP assembly so parts arrive
# in the receiving CAD package already named and coloured.
#
# Colours are high-contrast for CAD viewing (not the production charcoal /
# ocean colourway). Bright enough to read against a light viewport.
MATERIALS = {
    "wallet_shell": ("X-Pac VX21 / 210D recycled nylon, TPU face", (0.95, 0.55, 0.12)),   # amber
    "wallet_stiffener": ("HDPE sheet 0.8 mm", (0.98, 0.96, 0.88)),                       # cream
    "wallet_liner": ("210D nylon, TPU face", (1.00, 0.78, 0.35)),                        # light amber
    "card_slot": ("TPU film 0.2 mm", (0.55, 0.85, 1.00)),                                # sky
    "cards": ("PVC, ISO/IEC 7810 ID-1", (0.95, 0.95, 0.98)),                             # near-white
    "bag": ("70D nylon, 0.10 mm TPU both faces", (0.15, 0.65, 1.00)),                     # bright blue
    "batten": ("Semi-rigid TPU rod 1.5 mm", (0.20, 0.35, 0.55)),                          # steel blue
    "strap": ("15 mm nylon webbing", (0.95, 0.25, 0.35)),                                # coral red
    "buckle": ("Acetal (POM), side-release", (0.25, 0.85, 0.45)),                         # mint green
}
