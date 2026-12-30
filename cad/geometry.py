# Copyright (c) 2026 John Beimfohr. All rights reserved.
"""Pure-maths curve helpers for the roll geometry.

No CAD dependency here on purpose: the spiral maths is the part most likely to
be wrong, so it stays independently testable (see tests/test_geometry.py).

Curves are returned as lists of (u, v) tuples in a local 2D frame. The parts
module maps that frame onto the global YZ plane and extrudes along X, which is
valid because a roll is a prismatic extrusion along its own axis.
"""

from __future__ import annotations

import math

import numpy as np

Pt = tuple[float, float]


# --------------------------------------------------------------------------
# rounded rectangle / stadium
# --------------------------------------------------------------------------

def rounded_rect_perimeter(a: float, b: float, r: float) -> float:
    """Perimeter of a rounded rect with straight runs a, b and corner radius r."""
    return 2.0 * a + 2.0 * b + 2.0 * math.pi * r


def rounded_rect_point(a: float, b: float, r: float, s: float) -> Pt:
    """Point at arc length ``s`` around a rounded rectangle.

    ``a`` and ``b`` are the straight-run lengths (not the overall size), ``r``
    the corner radius. Travel starts mid-right and runs counter-clockwise.
    """
    per = rounded_rect_perimeter(a, b, r)
    s = s % per
    quarter = 0.5 * math.pi * r
    ha, hb = 0.5 * a, 0.5 * b

    # right straight, up
    if s < b:
        return (ha + r, -hb + s)
    s -= b
    if s < quarter:                                    # top-right corner
        t = s / r
        return (ha + r * math.cos(t), hb + r * math.sin(t))
    s -= quarter
    if s < a:                                          # top straight, left
        return (ha - s, hb + r)
    s -= a
    if s < quarter:                                    # top-left corner
        t = s / r + 0.5 * math.pi
        return (-ha + r * math.cos(t), hb + r * math.sin(t))
    s -= quarter
    if s < b:                                          # left straight, down
        return (-ha - r, hb - s)
    s -= b
    if s < quarter:                                    # bottom-left corner
        t = s / r + math.pi
        return (-ha + r * math.cos(t), -hb + r * math.sin(t))
    s -= quarter
    if s < a:                                          # bottom straight, right
        return (-ha + s, -hb - r)
    s -= a
    t = s / r + 1.5 * math.pi                          # bottom-right corner
    return (ha + r * math.cos(t), -hb + r * math.sin(t))


def rounded_rect(width: float, height: float, r: float, n: int = 160) -> list[Pt]:
    """Closed rounded-rectangle outline of overall size ``width`` x ``height``."""
    r = min(r, 0.5 * width - 1e-6, 0.5 * height - 1e-6)
    a, b = width - 2 * r, height - 2 * r
    per = rounded_rect_perimeter(a, b, r)
    return [rounded_rect_point(a, b, r, per * i / n) for i in range(n)]


# --------------------------------------------------------------------------
# archimedean spiral (stowed roll)
# --------------------------------------------------------------------------

def archimedean_theta_for_length(
    core_r: float, pitch: float, length: float, steps: int = 200_000
) -> float:
    """Solve for the sweep angle that consumes ``length`` of material.

    For r(t) = core_r + b*t with b = pitch / 2pi, arc length is
    integral of sqrt(r^2 + b^2) dt. Integrated numerically rather than via the
    closed form, which is fiddly for the offset-origin case.

    The bracket comes from the small-b approximation s ~ core_r*t + b*t^2/2,
    which under-estimates t, so it is padded before the fine integration.
    """
    if pitch <= 0 or length <= 0:
        raise ValueError("pitch and length must be positive")

    b = pitch / (2.0 * math.pi)
    t_hi = (-core_r + math.sqrt(core_r**2 + 2.0 * b * length)) / b
    t_hi *= 1.25

    ts = np.linspace(0.0, t_hi, steps)
    r = core_r + b * ts
    ds = np.hypot(r, b)
    s = np.concatenate([[0.0], np.cumsum(0.5 * (ds[1:] + ds[:-1]) * np.diff(ts))])

    if s[-1] < length:
        raise ValueError(
            f"spiral bracket too small: reached {s[-1]:.1f} of {length} mm"
        )
    return float(np.interp(length, s, ts))


def archimedean_centerline(
    core_r: float, pitch: float, length: float, pts_per_turn: int = 44
) -> list[Pt]:
    """Mid-thickness path of a flat strip rolled into a spiral."""
    t_max = archimedean_theta_for_length(core_r, pitch, length)
    b = pitch / (2.0 * math.pi)
    n = max(24, int(pts_per_turn * t_max / (2.0 * math.pi)))
    ts = np.linspace(0.0, t_max, n)
    return [((core_r + b * t) * math.cos(t), (core_r + b * t) * math.sin(t)) for t in ts]


def archimedean_turns(core_r: float, pitch: float, length: float) -> float:
    return archimedean_theta_for_length(core_r, pitch, length) / (2.0 * math.pi)


def archimedean_outer_r(core_r: float, pitch: float, length: float) -> float:
    t = archimedean_theta_for_length(core_r, pitch, length)
    return core_r + (pitch / (2.0 * math.pi)) * t + 0.5 * pitch


# --------------------------------------------------------------------------
# racetrack spiral (roll-down around the wallet, sealed state)
# --------------------------------------------------------------------------

def racetrack_spiral_centerline(
    core_w: float,
    core_h: float,
    core_r: float,
    pitch: float,
    turns: float,
    pts_per_turn: int = 64,
) -> list[Pt]:
    """Spiral that wraps a flat core, as when the mouth rolls around the wallet.

    Radius grows linearly with turn count while travelling around a rounded
    rectangle of overall size ``core_w`` x ``core_h``.
    """
    core_r = min(core_r, 0.5 * core_w - 1e-6, 0.5 * core_h - 1e-6)
    a, b = core_w - 2 * core_r, core_h - 2 * core_r
    n = max(32, int(pts_per_turn * turns))
    pts: list[Pt] = []
    for i in range(n + 1):
        u = turns * i / n
        r = core_r + pitch * u
        per = rounded_rect_perimeter(a, b, r)
        pts.append(rounded_rect_point(a, b, r, per * (u % 1.0)))
    return pts


# --------------------------------------------------------------------------
# ribbon: give a centreline a thickness
# --------------------------------------------------------------------------

def ribbon_polygon(centerline: list[Pt], thickness: float) -> list[Pt]:
    """Closed polygon of a strip of given thickness centred on ``centerline``.

    Normals come from central differences of the tangent, which keeps the two
    offset curves parallel through the tight inner turns of a roll.
    """
    pts = np.asarray(centerline, dtype=float)
    if len(pts) < 3:
        raise ValueError("centerline needs at least 3 points")

    tang = np.gradient(pts, axis=0)
    norms = np.linalg.norm(tang, axis=1, keepdims=True)
    norms[norms == 0.0] = 1.0
    tang = tang / norms
    normal = np.stack([-tang[:, 1], tang[:, 0]], axis=1)

    half = 0.5 * thickness
    outer = pts + normal * half
    inner = pts - normal * half
    poly = np.vstack([outer, inner[::-1]])
    return [tuple(p) for p in poly]


def polygon_area(poly: list[Pt]) -> float:
    """Signed shoelace area; used by the tests as a sanity check."""
    p = np.asarray(poly, dtype=float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def polyline_length(pts: list[Pt]) -> float:
    p = np.asarray(pts, dtype=float)
    return float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1)))
