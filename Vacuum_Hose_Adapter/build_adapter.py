# /// script
# requires-python = ">=3.11"
# dependencies = ["manifold3d", "numpy", "trimesh", "rtree"]
# ///
# %%
"""Custom vacuum hose adapter: 1.77" ID socket to 1.73" ID socket.

Builds two versions from the drawing (4.00" overall when straight); both
socket diameters get --clearance added so the printed holes come out at size:
  - straight: 1.50" deep 1.77" socket, 0.25" stop band, 2.25" deep 1.73"
              socket; prints standing on the 1.77" mouth with no supports
              (the stop lip facing the bed is a cone, not a flat ledge)
  - elbow:    the same two sockets at 90 degrees, built to print standing on
              the 1.73" socket mouth

The elbow turns through two mitered joints (40 then 50 degrees), so every
inside ceiling above the bottom opening slopes 50 degrees and needs no
support; the slicer only supports the inside of the horizontal socket, from
the part itself. A breakaway block under the horizontal arm replaces
supports from the plate. The stop band / middle passage has a slightly
smaller bore, so each hose stops at the end of its socket.
"""

import argparse
from pathlib import Path

import manifold3d
import numpy as np
import trimesh
from manifold3d import Manifold

IN = 25.4

parser = argparse.ArgumentParser()
parser.add_argument("--wall", type=float, default=3.0, help="wall at the 1.77in socket, mm")
parser.add_argument("--clearance", type=float, default=0.3,
                    help="added to each socket diameter for printed-hole shrink and a slip fit, mm")
parser.add_argument("--stop-id", type=float, default=1.60, help="bore of stop band / middle passage, in")
parser.add_argument("--support-gap", type=float, default=0.3,
                    help="gap between the breakaway support and the elbow, mm (keep above layer height)")
parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
args, _ = parser.parse_known_args()

N = 128
A_ID, A_LEN = 1.77 * IN + args.clearance, 1.50 * IN  # first socket (horizontal on the elbow)
B_ID, B_LEN = 1.73 * IN + args.clearance, 2.25 * IN  # second socket (vertical on the elbow)
BAND_LEN = 0.25 * IN
STOP_R = args.stop_id * IN / 2
OUT_R = A_ID / 2 + args.wall
CHAMFER = 1.0  # lead-in at each socket mouth
EPS = 0.01
OVERHANG = 45.0  # slicer overhang threshold, degrees from horizontal


def tube_bore(r, length, chamfer_at_mouth=True):
    """Bore cylinder along +Z from 0 to length; mouth (lead-in) at z=0."""
    bore = Manifold.cylinder(length + 2 * EPS, r, r, N).translate((0, 0, -EPS))
    if chamfer_at_mouth:
        bore += Manifold.cylinder(CHAMFER + EPS, r + CHAMFER, r, N).translate((0, 0, -EPS))
    return bore


STRAIGHT_LIP = 3.0  # cone from socket A down to STOP_R, facing the bed: ~2.3mm over 3mm, steeper than 45


def straight():
    """Print orientation: socket A mouth on the bed, socket B mouth on top."""
    total = A_LEN + BAND_LEN + B_LEN
    body = Manifold.cylinder(total, OUT_R, OUT_R, N)
    bore_a = tube_bore(A_ID / 2, A_LEN - EPS)
    taper = (A_ID / 2 - STOP_R) / STRAIGHT_LIP  # cone starts 0.5mm early so it swallows the bore's top edge
    lip = Manifold.cylinder(STRAIGHT_LIP + 0.5, A_ID / 2 + 0.5 * taper, STOP_R, N).translate((0, 0, A_LEN - 0.5))
    band = Manifold.cylinder(BAND_LEN + 2, STOP_R, STOP_R, N).translate((0, 0, A_LEN - 1))
    bore_b = tube_bore(B_ID / 2, B_LEN).mirror((0, 0, 1)).translate((0, 0, total))
    return body - bore_a - lip - band - bore_b


def straight_overhangs(m):
    """Facets above the first layer flatter than the slicer threshold (must be none)."""
    tm = to_trimesh(m)
    down = (tm.face_normals[:, 2] < -np.cos(np.radians(90 - OVERHANG))) & (tm.triangles_center[:, 2] > 1.5)
    steepest = np.degrees(np.arccos(-tm.face_normals[tm.triangles_center[:, 2] > 1.5, 2].min()))
    print(f"straight: overhang facets above the first mm: {int(down.sum())}, "
          f"flattest downward surface {steepest:.0f} deg from horizontal")


# ---------- elbow, in print orientation (Z up, 1.73in mouth on the bed) ----------
MID_ANGLE = 50.0  # middle leg, degrees above horizontal: its inside ceiling slopes this much
LIP_LEN = 2.0  # cone from socket B bore down to STOP_R: 1.8mm over 2mm, steeper than 45
J1 = np.array([0.0, 0.0, B_LEN + LIP_LEN + 9.0])  # top of the vertical leg (clears the miter dip)
MID_DIR = np.array([-np.cos(np.radians(MID_ANGLE)), 0.0, np.sin(np.radians(MID_ANGLE))])
J2_X = -36.0  # end of the middle leg: horizontal ceilings start clear of the bottom opening
J2 = J1 + MID_DIR * (-J2_X / np.cos(np.radians(MID_ANGLE)))
A_STOP_LEN = 14.0  # horizontal stop passage between the miter and socket A
A_MOUTH_X = J2[0] - A_STOP_LEN - A_LEN
UP, LEFT = np.array([0.0, 0.0, 1.0]), np.array([-1.0, 0.0, 0.0])


def unit(v):
    return v / np.linalg.norm(v)


def orient(m, origin, direction):
    """Move a solid built along +Z so its axis runs from origin along direction."""
    z = unit(direction)
    x = unit(np.cross([0.0, 1.0, 0.0], z)) if abs(z[1]) < 0.9 else unit(np.cross([1.0, 0.0, 0.0], z))
    y = np.cross(z, x)
    return m.transform(np.column_stack([x, y, z, origin]))


def leg(r, start, direction, length, start_cut=None, end_cut=None, overlap=0.0, extend=30.0):
    """Cylinder from start along direction, trimmed by miter planes (normal, point) at each end."""
    pre = extend if start_cut else 0.0
    post = extend if end_cut else 0.0
    m = orient(Manifold.cylinder(length + pre + post, r, r, N).translate((0, 0, -pre)), start, direction)
    if start_cut:
        n, p = start_cut
        m = m.trim_by_plane(tuple(n), float(np.dot(n, p)) - overlap)
    if end_cut:
        n, p = end_cut
        m = m.trim_by_plane(tuple(-n), float(-np.dot(n, p)) - overlap)
    return m


MITER1 = (unit(UP + MID_DIR), J1)
MITER2 = (unit(MID_DIR + LEFT), J2)


def path(r, overshoot=0.0):
    """Solid of radius r along the whole elbow path (vertical, middle, horizontal legs).

    overshoot carries it past the two open ends, so a bore never shares a face with the body.
    """
    legs = [
        (np.array([0, 0, -overshoot]), UP, J1[2] + overshoot, None, MITER1),
        (J1, MID_DIR, np.linalg.norm(J2 - J1), MITER1, MITER2),
        (J2, LEFT, J2[0] - A_MOUTH_X + overshoot, MITER2, None),
    ]
    exact = [leg(r, *spec) for spec in legs]
    padded = [leg(r, *spec, overlap=0.05) for spec in legs]
    # each leg meets the next face to face on the miter plane; a thin slab inside both
    # (their padded overlap) welds them without adding any surface of its own
    bridges = [padded[i] ^ padded[i + 1] for i in range(len(legs) - 1)]
    return Manifold.batch_boolean(exact + bridges, manifold3d.OpType.Add)


def elbow():
    body = path(OUT_R)
    passage = path(STOP_R, overshoot=1.0)
    # socket B: vertical, mouth on the bed, then a cone down to the stop bore
    bore_b = tube_bore(B_ID / 2, B_LEN - EPS)
    taper = (B_ID / 2 - STOP_R) / LIP_LEN  # cone starts 0.5mm early so it swallows the bore's top edge
    lip_b = Manifold.cylinder(LIP_LEN + 0.5, B_ID / 2 + 0.5 * taper, STOP_R, N).translate((0, 0, B_LEN - 0.5))
    # socket A: horizontal, mouth at A_MOUTH_X; its inner end is a flat stop ring
    bore_a = orient(tube_bore(A_ID / 2, A_LEN), np.array([A_MOUTH_X, 0, J2[2]]), -LEFT)
    return body - passage - bore_b - lip_b - bore_a


def breakaway_support():
    """Solid block under the horizontal arm, separated from it by --support-gap."""
    half_w = OUT_R * np.sin(np.radians(OVERHANG)) + 1.0  # past the 45 degree line on the arm sides
    x0, x1 = A_MOUTH_X, J2[0]
    block = Manifold.cube((x1 - x0, 2 * half_w, J2[2])).translate((x0, -half_w, 0))
    return block - path(OUT_R + args.support_gap, overshoot=1.0)


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))


def save(m, name):
    tm = to_trimesh(m)
    tm.export(args.out / name)
    ext = tm.bounds[1] - tm.bounds[0]
    print(f"{name}: watertight={tm.is_watertight} volume={tm.volume / 1000:.1f} cm3 "
          f"extent={ext.round(1)} mm pieces={len(m.decompose())}")
    return tm


def overhang_report(part, support):
    """Classify every facet of the part steeper than the slicer threshold by what is below it."""
    pm, sm = to_trimesh(part), to_trimesh(support)
    both = trimesh.util.concatenate([pm, sm])
    down = np.where((pm.face_normals[:, 2] < -np.cos(np.radians(90 - OVERHANG))) &
                    (pm.triangles_center[:, 2] > 0.5))[0]
    origins = pm.triangles_center[down] - [0, 0, 0.05]
    locs, rays, tris = both.ray.intersects_location(origins, np.tile([0, 0, -1.0], (len(down), 1)))
    first = {}
    for loc, ray, tri in zip(locs, rays, tris):
        d = origins[ray][2] - loc[2]
        if ray not in first or d < first[ray][0]:
            first[ray] = (d, tri >= len(pm.faces))
    on_block = sum(1 for d, is_sup in first.values() if is_sup)
    on_part = sum(1 for d, is_sup in first.values() if not is_sup)
    to_plate = len(down) - len(first)
    plate_pts = np.delete(origins, list(first.keys()), axis=0)
    print(f"overhang facets: {len(down)} -> over the block {on_block}, "
          f"over the part (bore supports) {on_part}, over the bare plate {to_plate}")
    if to_plate:
        zs = np.round(plate_pts[:, 2]).astype(int)
        for z in np.unique(zs):
            pts = plate_pts[zs == z]
            print(f"  bare-plate overhangs near z={z}: {len(pts)} facets, e.g. {pts[0].round(1).tolist()}")


# %%
if __name__ == "__main__":
    straight_part = straight()
    save(straight_part, "vacuum_hose_adapter_straight.stl")
    straight_overhangs(straight_part)
    part, support = elbow(), breakaway_support()
    save(part, "vacuum_hose_adapter_elbow.stl")
    clash = (support ^ path(OUT_R + args.support_gap - 0.05)).volume()
    print(f"support: pieces={[round(p.volume() / 1000, 2) for p in support.decompose()]} cm3, "
          f"clash_with_part={clash:.4f} mm3")
    overhang_report(part, support)
    save(part + support, "vacuum_hose_adapter_elbow_print.stl")

# %%

