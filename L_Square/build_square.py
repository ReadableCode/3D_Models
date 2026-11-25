# /// script
# requires-python = ">=3.11"
# dependencies = ["manifold3d", "numpy", "trimesh"]
# ///
# %%
"""Flat L-shaped square plate with one hole, from Square.pdf.

152.40 mm across the top, 127.00 mm down the right side, both arms 38.10 mm
wide, 3.175 mm (1/8") thick. The 6.35 mm (1/4") hole is centered in the
corner square (19.05 mm in from the top and right edges); the drawing does
not dimension its position, so it was measured off the drawing to scale.
Prints flat on the bed, no supports.
"""

import argparse
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

parser = argparse.ArgumentParser()
parser.add_argument("--thickness", type=float, default=3.175, help="plate thickness, mm")
parser.add_argument("--hole", type=float, default=6.35, help="hole diameter as drawn, mm")
parser.add_argument("--clearance", type=float, default=0.3,
                    help="added to the hole diameter for printed-hole shrink, mm")
parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
args, _ = parser.parse_known_args()

WIDTH = 152.40  # top edge
HEIGHT = 127.00  # right edge
ARM = 38.10  # width of both arms
HOLE_X, HOLE_Y = WIDTH - ARM / 2, HEIGHT - ARM / 2  # origin at the bottom-left of the bounding box


def square():
    outline = CrossSection([[
        (0, HEIGHT), (0, HEIGHT - ARM), (WIDTH - ARM, HEIGHT - ARM),
        (WIDTH - ARM, 0), (WIDTH, 0), (WIDTH, HEIGHT),
    ]])
    hole = CrossSection.circle((args.hole + args.clearance) / 2, 96).translate((HOLE_X, HOLE_Y))
    return (outline - hole).extrude(args.thickness)


def save(m, name):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
    tm.export(args.out / name)
    ext = tm.bounds[1] - tm.bounds[0]
    print(f"{name}: watertight={tm.is_watertight} volume={tm.volume / 1000:.1f} cm3 "
          f"extent={ext.round(2)} mm pieces={len(m.decompose())}")


# %%
if __name__ == "__main__":
    save(square(), "l_square.stl")

# %%

