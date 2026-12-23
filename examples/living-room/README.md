# Living room, from one photo

![Photo and CAD model rendered from the solved camera](out/compare.jpg)

*Left: the photo. Right: the CAD model, rendered in Blender from the camera that was solved from the photo.*

| | |
|---|---|
| ![](out/hero_right.jpg) | ![](out/hero_left.jpg) |

*Views the photo never had: the model is a full 3D scene of separate, editable solids.*

**Source:** [`source/living-room_photo-by-Spacejoy_Unsplash-IH7wPsjwomc.jpg`](source/), photo by
**Spacejoy** on [Unsplash](https://unsplash.com/photos/IH7wPsjwomc), under the Unsplash License. The photographer's
name is in the file name, so it travels with the picture.

## What came out

- **27 objects, 395 parts**, all CadQuery solids in millimetres: the sideboard with its brass frame and cane doors,
  the mirror and its half-moon planter shelf, the table lamp, the stone knot, the tray with two wine glasses and a
  shaker, the vase with pampas grass, five plants, the pouf, the channel-tufted armchair and its pillow, the side
  table with its sculptures, the two-head floor lamp, the rug and every floor board.
- `out/living-room.step` (named, coloured parts) and `out/living-room.glb`. Run `build.py` to make them: at 33 MB
  they are not kept in the repository.
- [Engineering drawings](out/drawings/) of six pieces (A3, ISO conventions, with an evidence column in the parts
  list).
- [`out/evidence.md`](out/evidence.md): how every object is known: measured, estimated, typical or guessed, with an
  error.
- [`out/check.txt`](out/check.txt): nothing floats and nothing is unsupported, but one pair cuts into each other.
  The base of the floor lamp lies 13 mm deep in the pot of the Dieffenbachia. Both stand at guessed depths (the pot
  is hidden behind the side table, and so is the lamp's base), and the overlap is not fixed. The check skipped the
  floor lamp until 2026-12-23, because the skip pattern `^Floor` also matched it. The pearls hang from the planter's
  soil, which is listed as an allowed contact. The room, the floor and the kitchen cabinets are skipped, and the
  mirror, the planter shelf, its banana plant and the pearls are exempted from the support test.

## How it was measured

![What was measured](out/measure_marks.jpg)

The photo is a straight-on view of a wall. That shape of photo gives a lot away:

1. **Horizon, from the floor boards.** Seven joints between board rows, found as dark rows in the image, fit
   `v = v_h + A / (k + c)` (equal boards at increasing depth) with an RMS of 0.85 px: the horizon is at row
   3965 ± 35, 35 px above the centre, so the camera is level within 0.25°.
2. **The camera faces the wall squarely.** The end joints of the boards were found with a line detector; their
   vanishing point lies at column 2246.5 of 4500.
3. **Camera height from typical sizes.** In a level, straight-on view every width and height that faces the camera is
   known in units of the camera height H once the row where it stands is read, with no focal length needed. Four
   typical sizes (sideboard height, side table height, wine glasses, table lamp) give **H = 1403 mm ± 5.3 %**. A
   fifth, the round mirror, was kept out as a check: it comes out 1064 mm, inside the 600 to 1200 mm range of such
   mirrors.
4. **Focal length from shapes seen at an angle.** The pouf's brass base ring is a circle: its lower arc fits an
   ellipse whose height to width ratio gives f directly. The side table's top is square. The floor boards are
   laminate width. Together: **f = 8130 px ± 6.6 %** (65 mm on a 36 mm sensor). The sideboard's depth, measured from
   its front and back feet, was kept out as a check: 382 mm, typical 400.
5. **An independent check on the result:** the armchair's seat height, never used in the solve, comes out 435 mm;
   the typical armchair seat is 430.
6. **Everything else in millimetres.** With the camera complete, every mark becomes a point: feet on the floor,
   things on the sideboard top at its measured height, the mirror on the wall plane. The board rows come out exactly
   217 mm apart, seven times over.
7. **Plants are measured too.** Every visible leaf was traced in the photo (base, tip, width) and placed at its
   plant's depth, its face toward the camera: 11 banana leaves, 12 Dieffenbachia leaves, 12 snake plant blades, the
   shelf plant and the pampas plumes.

All marks, with what each one is, are in [`measure.py`](measure.py); its output is
[`measurements.json`](measurements.json).

## How well the model fits the photo

- **Edges.** The model's edges, drawn from the solved camera ([`out/overlay.jpg`](out/overlay.jpg)), lie a median
  4 px from edges in the photo (full resolution, 4500 × 8000); 63 % lie within 8 px. Per object in
  [`out/edges.txt`](out/edges.txt). The weakest fits are the floor lamp (20 px: its base is hidden, so its depth is
  assumed), the armchair (16 px: a soft barrel shape built from channels) and the table lamp (12 px).
- **Light.** The light level was calibrated so that seven matt patches (wall, floor, pouf, side table, vase) match the
  photo in linear light; they agree within ±0.4 stops. Colours were sampled from matt patches of the photo.
- **What is not right yet:** the rug's weave is a procedural pattern of the right size, not the real one; the side
  table's gold leaf is drawn as patches; the mirror shows guessed kitchen cabinets (only seen in the mirror); leaves
  face the camera, so from the side the plants read flatter than real ones.

## Run it

```
python examples/living-room/measure.py      # the photo -> measurements.json
python examples/living-room/build.py        # the model -> STEP, GLB, evidence, check, drawings
python examples/living-room/render.py --final --hero      # Blender renders, overlay, edge score
python examples/living-room/render.py --calibrate         # re-fit the light level after changing lights
```

`render.py` needs Blender 4.2 or newer; the rest needs only the Python packages that `pip install -e .` installs from the repository root.
