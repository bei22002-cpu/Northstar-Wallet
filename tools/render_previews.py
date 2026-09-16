"""Offscreen previews of the exported meshes, for eyeballing the model.

    python tools/render_previews.py

Uses matplotlib rather than a GL renderer so it works headless. Output is a
check on geometry, not a marketing image.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path(__file__).resolve().parents[1]
STL = ROOT / "export" / "stl"
OUT = ROOT / "export" / "preview"

VIEWS = {
    "iso": (22, -62),
    "front": (0, -90),
    "side": (0, 0),
}


def _mesh_to_collection(mesh: trimesh.Trimesh, elev: float, azim: float):
    tris = mesh.vertices[mesh.faces]

    # cheap lambert shading against the view direction
    e, a = np.radians(elev), np.radians(azim)
    light = np.array([
        np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e) + 0.55
    ])
    light /= np.linalg.norm(light)
    shade = np.clip(np.abs(mesh.face_normals @ light), 0.18, 1.0)

    base = np.array([0.38, 0.47, 0.62])
    colors = np.clip(base[None, :] * (0.45 + 0.75 * shade)[:, None], 0, 1)

    # painter's algorithm: draw far faces first
    order = np.argsort(mesh.triangles_center @ light)[::-1]
    return Poly3DCollection(
        tris[order], facecolors=colors[order],
        edgecolors=(0, 0, 0, 0.10), linewidths=0.06,
    )


def render(stl_path: Path, view: str) -> Path:
    mesh = trimesh.load(stl_path, force="mesh")
    elev, azim = VIEWS[view]

    fig = plt.figure(figsize=(7, 9), dpi=150)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(_mesh_to_collection(mesh, elev, azim))

    lo, hi = mesh.bounds
    center = (lo + hi) / 2.0
    span = float((hi - lo).max()) / 2.0 * 1.08
    ax.set_xlim(center[0] - span, center[0] + span)
    ax.set_ylim(center[1] - span, center[1] + span)
    ax.set_zlim(center[2] - span, center[2] + span)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(f"{stl_path.stem.replace('northstar_wallet_', '')} - {view}",
                 fontsize=11)

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{stl_path.stem}_{view}.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def main() -> int:
    stls = sorted(STL.glob("*.stl"))
    if not stls:
        print("no STLs found; run python -m cad.build first")
        return 1
    for stl in stls:
        for view in VIEWS:
            print(f"  {render(stl, view).relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
