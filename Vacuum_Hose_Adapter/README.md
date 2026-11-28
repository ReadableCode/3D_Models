# Vacuum Hose Adapter

Joins a 1.77" ID socket to a 1.73" ID socket, built from a paper drawing.
Two versions: straight (4.00" overall) and a 90 degree elbow, both oriented
for printing as they load.

![Straight, cut open, and elbow](preview.png)

- `build_adapter.py`: generator (manifold3d), writes all three STLs
- `vacuum_hose_adapter_straight.stl`: 1.50" deep 1.77" socket, 0.25" stop
  band, 2.25" deep 1.73" socket; prints standing on the 1.77" mouth
- `vacuum_hose_adapter_elbow.stl`: the same two sockets at 90 degrees, joined
  by a 50 degree middle leg (two mitered joints, 40 then 50 degrees), standing
  on the 1.73" socket mouth
- `vacuum_hose_adapter_elbow_print.stl`: the elbow plus a breakaway support
  block under the horizontal arm; print this one
- `_deleted/`: the earlier 1.75" / 1.72" outputs, kept for reference

Each socket is printed 0.3 mm larger in diameter than its nominal size
(1.782" and 1.742") to cover printed-hole shrink and give a slip fit. The stop
band and the elbow's middle passage have a 1.60" bore, so each hose stops at
the end of its socket. Outside diameter is 2.02" (3 mm wall at the 1.77"
socket). Each socket mouth has a 1 mm lead-in chamfer.

```bash
uv run build_adapter.py                 # as drawn, 0.3 mm clearance
uv run build_adapter.py --clearance 0.5 # if the hoses fit too tight
```

Other options: `--wall`, `--stop-id`, `--support-gap`. The build prints an
overhang report: the straight one must have no facet above the first layer
flatter than 45 degrees, and on the elbow every such facet is classed by what
lies under it (the support block, the part, or the bare plate); "bare plate"
must be 0.

## Print settings

- PETG or PLA, 0.2 mm layers, 3+ walls
- Straight: print as it loads (1.77" mouth on the bed), supports off. The
  stop lip facing the bed is a 52 degree cone instead of a flat ledge, so
  nothing in it overhangs past 45 degrees.
- Elbow: print `vacuum_hose_adapter_elbow_print.stl` as it loads.
  - Why this shape: inside a smooth bend, the ceiling over the bottom opening
    is nearly flat, so the slicer grows tall trees up from the plate through
    the vertical socket, and those come loose. The middle leg slopes 50
    degrees, so nothing above that opening needs support. The bottom stop lip
    is a cone (48 degrees) instead of a flat ring for the same reason.
  - The orange block is a solid support under the horizontal arm with a
    0.3 mm gap to the part (above a 0.2 mm layer, so they never fuse). Twist
    it off after printing.
  - Slicer supports stay on with the overhang threshold at 45. They only form
    inside the horizontal socket, growing from the part.
  - The block's 38 x 52 mm footprint needs no brim; a brim around the thin
    socket ring on the bed helps.

![Elbow print layout](preview_print.png)
