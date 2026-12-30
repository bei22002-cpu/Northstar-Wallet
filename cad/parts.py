# Copyright (c) 2026 John Beimfohr. All rights reserved.
"""Solid models for every part in the assembly.

Each public function returns a cadquery.Workplane positioned in the global
assembly frame described in params.py, so the assembly module only has to name
and colour things rather than move them.
"""

from __future__ import annotations

import cadquery as cq

from . import geometry as g
from .params import P

# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------


def _panel(width: float, height: float, thickness: float, r: float,
           z0: float = 0.0, y0: float = 0.0) -> cq.Workplane:
    """A flat soft-goods panel.

    Spans X in [-width/2, width/2], Z in [z0, z0+height], Y in [y0, y0+thickness].
    Built flat on XY then rotated upright so the rounded outline is easy to
    define in its natural plane.
    """
    pts = g.rounded_rect(width, height, r, n=180)
    solid = (
        cq.Workplane("XY")
        .polyline([(x, y) for x, y in pts])
        .close()
        .extrude(thickness)
        .translate((0.0, height / 2.0, 0.0))
        .rotate((0, 0, 0), (1, 0, 0), 90)
    )
    # after the rotation thickness runs -t..0 in Y, so shift it positive
    return solid.translate((0.0, thickness + y0, z0))


def _extrude_polygon_along_x(poly: list[tuple[float, float]],
                             length: float) -> cq.Workplane:
    """Extrude a YZ-plane polygon along X, centred on X=0.

    A roll is prismatic along its own axis, so the spiral cross-section can be
    drawn once and swept straight.
    """
    return (
        cq.Workplane("YZ")
        .polyline(list(poly))
        .close()
        .extrude(length)
        .translate((-length / 2.0, 0.0, 0.0))
    )


def _stadium_wire(width: float, depth: float, r: float, z: float) -> cq.Wire:
    pts = g.rounded_rect(width, depth, r, n=120)
    return cq.Wire.makePolygon([cq.Vector(x, y, z) for x, y in pts], close=True)


# --------------------------------------------------------------------------
# wallet
# --------------------------------------------------------------------------


def wallet_shell() -> cq.Workplane:
    """Part 2: outer shell, the face the strap bar-tacks to."""
    w = P.wallet
    return _panel(w.width, w.height, w.shell_t, w.corner_r, y0=-w.thickness / 2.0)


def wallet_stiffener() -> cq.Workplane:
    """Part 3: HDPE panel. This is what makes the wallet act as the batten."""
    w = P.wallet
    return _panel(
        w.width - 2 * w.stiffener_inset,
        w.height - 2 * w.stiffener_inset,
        w.stiffener_t,
        max(1.0, w.corner_r - w.stiffener_inset),
        z0=w.stiffener_inset,
        y0=-w.thickness / 2.0 + w.shell_t,
    )


def wallet_liner() -> cq.Workplane:
    w = P.wallet
    return _panel(
        w.width, w.height, w.liner_t, w.corner_r,
        y0=-w.thickness / 2.0 + w.shell_t + w.stiffener_t,
    )


def card_slot_film(loaded: bool = False) -> cq.Workplane:
    """Part 4: welded TPU slot film, open along its top edge."""
    w = P.wallet
    gap = card_stack_thickness() if loaded else w.card_gap
    y = -w.thickness / 2.0 + w.shell_t + w.stiffener_t + w.liner_t + gap
    return _panel(
        w.width - 2 * w.slot_inset_x,
        w.slot_height,
        w.slot_film_t,
        max(1.0, w.corner_r - w.slot_inset_x),
        z0=w.slot_bottom_z,
        y0=y,
    )


def card_stack_thickness() -> float:
    return P.card.count * P.card.thickness


def cards() -> cq.Workplane:
    """Reference geometry: an ISO ID-1 stack sitting in the slot."""
    w, c = P.wallet, P.card
    y0 = -w.thickness / 2.0 + w.shell_t + w.stiffener_t + w.liner_t
    z0 = w.slot_bottom_z + 6.0
    stack = None
    for i in range(c.count):
        card = _panel(
            c.width, c.height, c.thickness, c.corner_r,
            z0=z0, y0=y0 + i * c.thickness,
        )
        stack = card if stack is None else stack.union(card)
    return stack


def wallet_block(loaded: bool = False) -> cq.Workplane:
    """Simplified single-solid wallet, used as the core the bag rolls around."""
    w = P.wallet
    t = w.thickness_loaded if loaded else w.thickness
    return _panel(w.width, w.height, t, w.corner_r, y0=-t / 2.0)


# --------------------------------------------------------------------------
# dry bag
# --------------------------------------------------------------------------


def bag_pouch(depth: float, top_z: float = 0.0) -> cq.Workplane:
    """Part 1 as an open tube: shelled, mouth open, bottom welded shut.

    Built as outer minus inner, with the inner solid pushed up through the top
    so the mouth opens while the bottom stays closed.
    """
    b = P.bag
    bot_z = top_z - depth
    t = b.laminate_t

    def solid(scale_w: float, scale_d: float, inset: float) -> cq.Workplane:
        top = _stadium_wire(
            b.panel_w * scale_w - 2 * inset,
            b.depth * scale_d - 2 * inset,
            max(0.5, b.corner_r - inset), top_z,
        )
        bottom = _stadium_wire(
            b.panel_w * scale_w * b.taper - 2 * inset,
            b.depth * scale_d * b.taper - 2 * inset,
            max(0.5, b.corner_r * b.taper - inset), bot_z,
        )
        return cq.Workplane("XY").add(
            cq.Solid.makeLoft([bottom, top], ruled=True)
        )

    outer = solid(1.0, 1.0, 0.0)
    inner = solid(1.0, 1.0, t).translate((0, 0, t))
    return outer.cut(inner)


def bag_deployed() -> cq.Workplane:
    """Fully unrolled: the whole panel length hangs open below the wallet."""
    return bag_pouch(P.bag.panel_l)


def bag_rolled_stowed() -> cq.Workplane:
    """Part 1 rolled into the stowed cylinder under the wallet."""
    r = P.roll
    b = P.bag
    cl = g.archimedean_centerline(r.core_r, r.layer_pitch, b.panel_l, r.pts_per_turn)
    poly = g.ribbon_polygon(cl, b.wall_t)
    roll = _extrude_polygon_along_x(poly, b.panel_w)
    # drop it just below the wallet's bottom edge
    return roll.translate((0.0, 0.0, -g.archimedean_outer_r(
        r.core_r, r.layer_pitch, b.panel_l)))


def _sealed_roll_centerline() -> list[tuple[float, float]]:
    r, b = P.roll, P.bag
    return g.racetrack_spiral_centerline(
        core_w=r.seal_core_w, core_h=r.seal_core_h, core_r=r.seal_core_r,
        pitch=r.layer_pitch, turns=r.seal_turns, pts_per_turn=72,
    )


def sealed_roll_material_length() -> float:
    """Panel length eaten by the closure roll, hence the loss of usable depth."""
    return g.polyline_length(_sealed_roll_centerline())


def sealed_usable_depth() -> float:
    return P.bag.panel_l - sealed_roll_material_length()


def bag_rolled_sealed() -> cq.Workplane:
    """The mouth rolled up against the wallet, sealed state.

    A roll-top folds about a horizontal axis, so the bundle is a flattened
    spiral around the collapsed mouth. The stiffened wallet cannot itself be
    rolled; it is the anchor plate the roll is clamped against.
    """
    cl = _sealed_roll_centerline()
    poly = g.ribbon_polygon(cl, P.bag.wall_t)
    return _extrude_polygon_along_x(poly, P.bag.panel_w)


def batten() -> cq.Workplane:
    """Part 5: semi-rigid TPU rod looped around the mouth."""
    b = P.bag
    z = -b.batten_d
    path = _stadium_wire(
        b.panel_w - b.laminate_t, b.depth - b.laminate_t, b.corner_r, z
    )
    profile = (
        cq.Workplane("XZ")
        .center(b.panel_w / 2.0 - b.laminate_t / 2.0, z)
        .circle(b.batten_d / 2.0)
    )
    return profile.sweep(cq.Workplane("XY").add(path), isFrenet=True)


# --------------------------------------------------------------------------
# strap and buckle
# --------------------------------------------------------------------------


def strap(path_pts: list[tuple[float, float, float]]) -> cq.Workplane:
    """Part 6: webbing swept along a state-specific path.

    The path runs in the YZ plane; the profile is therefore drawn on XY at the
    first point, perpendicular to the initial downward run.
    """
    s = P.strap
    path = cq.Workplane("XY").spline([cq.Vector(*p) for p in path_pts])
    profile = (
        cq.Workplane("XY", origin=path_pts[0])
        .rect(s.width, s.thickness)
    )
    return profile.sweep(path, isFrenet=True, transition="round")


def bartack(z: float, front: bool = True) -> cq.Workplane:
    """The only stitch penetrations in the whole product.

    Both sit high on the wallet, above the roll, so they stay clear of the
    sealed volume's waterline.
    """
    s, w = P.strap, P.wallet
    y0 = (-w.thickness / 2.0 - 0.5) if front else (w.thickness / 2.0)
    return _panel(s.bartack_w, s.bartack_h, 0.5, 1.0, z0=z, y0=y0)


def buckle_female() -> cq.Workplane:
    """Part 7, receiving half: housing with a slot mouth and a webbing bar."""
    k = P.buckle
    body = (
        cq.Workplane("XY")
        .box(k.body_w, k.female_len, k.body_h)
        .edges("|Z").fillet(2.0)
    )
    cavity = (
        cq.Workplane("XY")
        .box(
            k.body_w - 2 * k.wall_t,
            k.female_len - k.wall_t,
            k.body_h - 2 * k.wall_t,
        )
        .translate((0, -k.wall_t / 2.0, 0))
    )
    body = body.cut(cavity)
    # release windows in the side walls
    for sign in (-1, 1):
        win = (
            cq.Workplane("XY")
            .box(2 * k.wall_t + 1.0, 8.0, k.body_h - 2 * k.wall_t - 0.6)
            .translate((sign * k.body_w / 2.0, -1.0, 0))
        )
        body = body.cut(win)
    # webbing slot at the tail
    slot = (
        cq.Workplane("XY")
        .box(k.webbing_w, 1.8, k.body_h)
        .translate((0, k.female_len / 2.0 - 2.4, 0))
    )
    return body.cut(slot)


def buckle_male() -> cq.Workplane:
    """Part 7, insert half: base bar plus two sprung prongs and a centre rib."""
    k = P.buckle
    base = (
        cq.Workplane("XY")
        .box(k.body_w, k.male_base_len, k.body_h)
        .edges("|Z").fillet(2.0)
    )
    slot = (
        cq.Workplane("XY")
        .box(k.webbing_w, 1.8, k.body_h)
        .translate((0, -k.male_base_len / 2.0 + 2.4, 0))
    )
    part = base.cut(slot)

    inner_w = k.body_w - 2 * k.wall_t - 0.4
    for sign in (-1, 1):
        prong = (
            cq.Workplane("XY")
            .box(k.prong_t, k.prong_len, k.body_h - 2 * k.wall_t - 0.8)
            .translate((
                sign * (inner_w / 2.0 - k.prong_t / 2.0),
                k.male_base_len / 2.0 + k.prong_len / 2.0,
                0,
            ))
        )
        tip = (
            cq.Workplane("XY")
            .box(k.prong_t + k.tip_bulge, 3.0, k.body_h - 2 * k.wall_t - 0.8)
            .translate((
                sign * (inner_w / 2.0 - k.prong_t / 2.0 + k.tip_bulge / 2.0),
                k.male_base_len / 2.0 + k.prong_len - 1.5,
                0,
            ))
        )
        part = part.union(prong).union(tip)

    rib = (
        cq.Workplane("XY")
        .box(2.4, k.prong_len - 2.0, 2.0)
        .translate((0, k.male_base_len / 2.0 + (k.prong_len - 2.0) / 2.0, 0))
    )
    return part.union(rib)
