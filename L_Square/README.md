# L Square

Flat L-shaped plate with one 1/4" hole, built from the drawing in
`Square.pdf`.

- `build_square.py`: generator (manifold3d), writes the STL
- `l_square.stl`: print file, already flat on the bed
- `Square.pdf`: the source drawing

Dimensions: 152.40 mm (6") across the top, 127.00 mm (5") down the right
side, both arms 38.10 mm (1.5") wide, 3.175 mm (1/8") thick. The 6.35 mm
hole is centered in the corner square, 19.05 mm in from the top and right
edges; the drawing does not dimension the hole position, so that was measured
off the drawing to scale.

The hole prints 0.3 mm larger in diameter (6.65 mm) to cover printed-hole
shrink.

```bash
uv run build_square.py                  # as drawn, 0.3 mm hole clearance
uv run build_square.py --clearance 0.5  # if a 1/4" bolt fits too tight
```

## Print settings

- PLA or PETG, 0.2 mm layers, supports off
- 1/8" is thin for a 6" arm; use 100% infill or 4+ walls if it has to stay
  stiff, or `--thickness 4.8` for a stiffer part if the 1/8" is not a fit
  requirement
