"""Sanity checks on the roll maths, run with: python -m pytest tests -q"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cad import geometry as g
from cad.params import P


def test_rounded_rect_closes_and_sizes():
    pts = g.rounded_rect(100.0, 70.0, 6.0, n=400)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert math.isclose(max(xs) - min(xs), 100.0, abs_tol=0.05)
    assert math.isclose(max(ys) - min(ys), 70.0, abs_tol=0.05)


def test_spiral_consumes_the_right_amount_of_material():
    """The centreline length must equal the flat panel length."""
    cl = g.archimedean_centerline(
        P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l, pts_per_turn=200
    )
    assert math.isclose(g.polyline_length(cl), P.bag.panel_l, rel_tol=2e-3)


def test_stowed_roll_stays_pocketable():
    """The stowed roll sets the pocket bulk; hold it under 13 mm."""
    r = g.archimedean_outer_r(P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l)
    assert 2 * r <= 13.0, f"stowed roll {2 * r:.2f} mm is too bulky"


def test_roll_area_conserves_material():
    """Spiral annulus area must equal flat stock cross-section: L x t."""
    r_out = g.archimedean_outer_r(P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l)
    annulus = math.pi * (r_out**2 - P.roll.core_r**2)
    flat = P.bag.panel_l * P.roll.layer_pitch
    assert math.isclose(annulus, flat, rel_tol=0.12)


def test_ribbon_does_not_self_intersect():
    """Layer pitch must exceed stock thickness or turns collide."""
    assert P.roll.layer_pitch > P.bag.wall_t


def test_ribbon_area_matches_strip_area():
    cl = g.archimedean_centerline(
        P.roll.core_r, P.roll.layer_pitch, P.bag.panel_l, pts_per_turn=200
    )
    poly = g.ribbon_polygon(cl, P.bag.wall_t)
    area = abs(g.polygon_area(poly))
    assert math.isclose(area, P.bag.panel_l * P.bag.wall_t, rel_tol=0.05)


def test_racetrack_spiral_grows_outward():
    cl = g.racetrack_spiral_centerline(
        core_w=12.0, core_h=25.0, core_r=6.0,
        pitch=P.roll.layer_pitch, turns=P.roll.seal_turns,
    )
    # Both ends land at the same point on the perimeter (mid-right), so the
    # growth shows up purely as outward offset along u.
    assert cl[-1][0] > cl[0][0]
    assert math.isclose(
        cl[-1][0] - cl[0][0], P.roll.layer_pitch * P.roll.seal_turns, abs_tol=0.05
    )


def test_wallet_empty_thickness_matches_spec():
    assert math.isclose(P.wallet.thickness, 4.0, abs_tol=0.01)


def test_sealed_roll_leaves_usable_depth():
    """The closure roll must not eat so much panel that the bag is useless."""
    cl = g.racetrack_spiral_centerline(
        core_w=P.roll.seal_core_w, core_h=P.roll.seal_core_h,
        core_r=P.roll.seal_core_r, pitch=P.roll.layer_pitch,
        turns=P.roll.seal_turns, pts_per_turn=72,
    )
    used = g.polyline_length(cl)
    usable = P.bag.panel_l - used
    assert used < P.bag.panel_l
    assert usable > 100.0, f"usable depth only {usable:.0f} mm"


def test_sealed_bundle_is_flatter_than_it_is_tall():
    """A roll-top bundle is a flattened spiral, not a round one."""
    cl = g.racetrack_spiral_centerline(
        core_w=P.roll.seal_core_w, core_h=P.roll.seal_core_h,
        core_r=P.roll.seal_core_r, pitch=P.roll.layer_pitch,
        turns=P.roll.seal_turns, pts_per_turn=72,
    )
    us = [p[0] for p in cl]
    vs = [p[1] for p in cl]
    assert (max(vs) - min(vs)) > (max(us) - min(us))


def test_phone_fits_the_sealed_volume():
    """A 6.9 inch phone is the sizing case: 163 x 78 x 8.5 mm."""
    cl = g.racetrack_spiral_centerline(
        core_w=P.roll.seal_core_w, core_h=P.roll.seal_core_h,
        core_r=P.roll.seal_core_r, pitch=P.roll.layer_pitch,
        turns=P.roll.seal_turns, pts_per_turn=72,
    )
    usable = P.bag.panel_l - g.polyline_length(cl)
    assert usable > 163.0, f"phone does not fit: {usable:.0f} mm of depth"
    assert P.bag.panel_w > 78.0
    assert P.bag.depth > 8.5
