# Living room, from one photo

![Photo and CAD model rendered from the solved camera](out/compare.jpg)

*The photo is shown on the left, and the CAD model is shown on the right, rendered in Blender from the camera that
was solved from the photo.*

| | |
|---|---|
| ![](out/hero_right.jpg) | ![](out/hero_left.jpg) |

*These two views were rendered from cameras that the photo never had, since the model is a full 3D scene of separate
and editable solids.*

The source is the photo [`source/living-room_photo-by-Spacejoy_Unsplash-IH7wPsjwomc.jpg`](source/) by **Spacejoy**
on [Unsplash](https://unsplash.com/photos/IH7wPsjwomc), which is published under the Unsplash License. The name of
the photographer is in the file name, and hence the credit travels with the picture.

## What came out

- The model contains **27 objects and 395 parts**, all CadQuery solids in millimetres. The objects are the sideboard
  with its brass frame and cane doors, the mirror and its half-moon planter shelf, the table lamp, the stone knot, the
  tray with two wine glasses and a shaker, and the vase with pampas grass. In addition, the model contains five
  plants, the pouf, the channel-tufted armchair and its pillow, the side table with its sculptures, the two-head floor
  lamp, the rug and every floor board.
- The files `out/living-room.step` (with named and colored parts) and `out/living-room.glb` are made by running
  `build.py`, and at 33 MB they are not kept in the repository.
- [Engineering drawings](out/drawings/) were made of six pieces (A3, ISO conventions), with an evidence column in the
  parts list.
- The file [`out/evidence.md`](out/evidence.md) states how every object is known, i.e. whether it was measured,
  estimated, typical or guessed, together with an error.
- The file [`out/check.txt`](out/check.txt) shows that nothing floats and nothing is unsupported; however, one pair of
  objects cuts into each other, since the base of the floor lamp lies 13 mm deep in the pot of the Dieffenbachia.
  Both of them stand at guessed depths (the pot is hidden behind the side table, and so is the base of the lamp), and
  the overlap is not fixed. The check skipped the floor lamp until 2026-12-23, because the skip pattern `^Floor` also
  matched it. The pearls hang from the soil of the planter, which is listed as an allowed contact. The room, the floor
  and the kitchen cabinets are skipped, and the mirror, the planter shelf, its banana plant and the pearls are
  exempted from the support test.

## How it was measured

![What was measured](out/measure_marks.jpg)

The photo is a straight-on view of a wall, and such a view makes it possible to solve the camera and to measure the
room in the following seven steps:

1. The horizon was obtained from the floor boards, where seven joints between board rows were found as dark rows in
   the image and fitted to `v = v_h + A / (k + c)` (equal boards at increasing depth) with an RMS of 0.85 px. Hence,
   the horizon is at row 3965 ± 35, i.e. 35 px above the centre, and the camera is level within 0.25°.
2. The camera faces the wall squarely, since the end joints of the boards, which were found with a line detector,
   have their vanishing point at column 2246.5 of 4500.
3. In a level and straight-on view, every width and height that faces the camera is known in units of the camera
   height H once the row where it stands is read, and no focal length is needed for this. Four typical sizes
   (sideboard height, side table height, wine glasses, table lamp) give a camera height of **H = 1403 mm ± 5.3 %**.
   A fifth size, the round mirror, was kept out as a check, and it comes out at 1064 mm, which is inside the range of
   600 to 1200 mm of such mirrors.
4. The focal length was obtained from shapes seen at an angle. The brass base ring of the pouf is a circle, and its
   lower arc fits an ellipse whose ratio of height to width gives f directly. In addition, the top of the side table
   is square, and the floor boards have the width of laminate. Together, these shapes give **f = 8130 px ± 6.6 %**
   (i.e. 65 mm on a 36 mm sensor). The depth of the sideboard, measured from its front and back feet, was kept out as
   a check, and it comes out at 382 mm against a typical depth of 400 mm.
5. As an independent check on the result, the seat height of the armchair, which was never used in the solve, comes
   out at 435 mm, while the seat of a typical armchair is 430 mm high.
6. Once the camera is complete, every mark becomes a point in millimetres, e.g. the feet on the floor, the things on
   the sideboard top at its measured height and the mirror on the wall plane. The board rows then come out exactly
   217 mm apart, seven times over.
7. The plants were measured as well, since every visible leaf was traced in the photo (base, tip, width) and placed at
   the depth of its plant with its face toward the camera. The traced leaves are 11 banana leaves, 12 Dieffenbachia
   leaves and 12 snake plant blades, together with the shelf plant and the pampas plumes.

All marks are listed in [`measure.py`](measure.py) together with what each one is, and the output of the script is
[`measurements.json`](measurements.json).

## How well the model fits the photo

- The edges of the model, drawn from the solved camera ([`out/overlay.jpg`](out/overlay.jpg)), lie a median of 4 px
  from edges in the photo (full resolution, 4500 × 8000), and 63 % of them lie within 8 px. The values per object are
  in [`out/edges.txt`](out/edges.txt). The weakest fits are the floor lamp (20 px, since its base is hidden and its
  depth is assumed), the armchair (16.5 px, as a soft barrel shape built from channels) and the table lamp (12 px).
- The light level was calibrated so that seven matt patches (wall, floor, pouf, side table, vase) match the photo in
  linear light, and they agree within ±0.4 stops. The colors were sampled from matt patches of the photo.
- The weave of the rug is still a procedural pattern of the right size instead of the real one, and the gold leaf of
  the side table is drawn as patches. The mirror shows guessed kitchen cabinets, which are only seen in the mirror,
  while the leaves face the camera, and hence the plants read flatter than real ones from the side.

## Run it

```
python examples/living-room/measure.py      # the photo -> measurements.json
python examples/living-room/build.py        # the model -> STEP, GLB, evidence, check, drawings
python examples/living-room/render.py --final --hero      # Blender renders, overlay, edge score
python examples/living-room/render.py --calibrate         # re-fit the light level after changing lights
```

The script `render.py` needs Blender 4.2 or newer, while the rest needs only the Python packages that
`pip install -e .` installs from the root of the repository.
