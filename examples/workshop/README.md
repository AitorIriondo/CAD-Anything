# Workshop wall, from one photo

![Photo and CAD model rendered from the solved camera](out/compare.jpg)

*The photo is shown on the left, and the CAD model is shown on the right, rendered in Blender from the camera that
was solved from the photo.*

| | |
|---|---|
| ![](out/hero_left.jpg) | ![](out/hero_right.jpg) |

*These two views were rendered from cameras that the photo never had. Every hole of the pegboards is a real hole on
its fitted grid, and every tool is a separate solid that can be edited.*

The source is the photo [`source/workshop_photo-by-camera-obscura_Unsplash-v-LAxH7JSzI.jpg`](source/) by
**camera-obscura** on [Unsplash](https://unsplash.com/photos/v-LAxH7JSzI), which is published under the Unsplash
License. The name of the photographer is in the file name, and hence the credit stays with the picture.

## What came out

- The model contains **155 objects and 387 parts**, all CadQuery solids in millimetres, which consist of the
  following:
  - Two pegboards of two plywood panels each have **1,829 holes** on the fitted grids, and their battens are included
    as well.
  - There are 99 things hung on the boards or the wall (pliers, wrenches, clamps, chainrings, blister cards, bins, a
    frame tube), and each one has its own outline from the photo. Each thing is built as a body with rounded edges on
    a peg in front of the board, and the tools are split into their parts, i.e. a thinner steel head and thicker
    plastic handles.
  - The screwdrivers, the cans and the fire extinguisher are turned from their outlines and split into color bands
    (cap, label, body).
  - The workbench is modelled with its drawers, its open niche and its legs.
  - There are 40 things standing on the bench (14), the sink (6), the corner shelf (7) and the table on the right
    (13).
  - The TV, the receiver, the wall pipes, the string lights and the sink with its towel are modelled as well.
  - The saddle on its repair stand in front is lofted from its side profile in the photo, and its width from nose to
    tail comes from a typical saddle plan, while rails are added underneath.
- The files `out/workshop.step` (with named and colored parts) and `out/workshop.glb` are made by running `build.py`,
  and at 302 MB they are not kept in the repository.
- [Drawings](out/drawings/) were made of the workbench, the right pegboard (both panels and every hole), the corner
  shelf and the fire extinguisher.
- The file [`out/evidence.md`](out/evidence.md) states how each object is known, and [`out/check.txt`](out/check.txt)
  shows that nothing floats and nothing cuts into anything, as well as what the check leaves out. The string lights
  are skipped, and 147 of the 154 objects checked are exempted from the support test, i.e. the pegboards and their
  pegs, the TV, the receiver, the shelf, the towel, the fire extinguishers and every numbered item. The numbered items
  include the things on the bench, the sink, the shelf and the right table, and hence the support test is applied to
  only 7 objects of this scene.

## How it was measured

1. The pegboards were used as the ruler of the photo, and the module `cadanything.grid` finds 841 holes and gives each
   hole a column and a row. Each board turned out to be two plywood panels whose hole grids do not line up across the
   seam. Hence, the right board has an error of 3.9 px when it is fitted as one grid, and an error of 1.0 to 1.7 px
   when it is fitted per panel.
2. One camera was fitted for all four panels, i.e. the focal length, the heading and the pitch were fitted together
   with the place and the small rotation of each panel, by using the hole spacing as the unit. The result is a focal
   length of **f = 6787 px** (a 50 mm lens on full frame), with a median error of 1.7 px over 778 holes. The left
   board comes out on the same wall plane as the right one (4487 vs 4505 mm from the camera), although nothing in the
   fit forced that. Since the roll trades against the rotation of the panels themselves, it was set from the vertical
   edges of the room (0.45°) and the front edge of the bench (0.3°).
3. The hole pitch was set from the following two references of known size:
   - The A4 sheet pinned to the right board gives a known length of 297 mm.
   - The chainring on the left board has 50 teeth, which were counted from the brightness around its rim (Fourier peak
     at 50), and hence its outside diameter is 207 mm with the chain pitch of 1/2 in. Since the ring hangs tilted, its
     long axis is used.

   Together, the two references give a hole pitch of **32.0 mm ± 1.5 %**, which is the pitch of the 32 mm system of
   drilled cabinet panels, and hence the boards were most likely drilled on that system.
4. The following checks were kept out of the scale:
   - The fire extinguisher comes out 300 mm high, which is inside the range of 280 to 400 mm of units of 1 to 2 kg.
   - The TV comes out at **50.1 inches**; however, the 50 inch class was chosen after a first measurement, and hence
     the TV check is not independent of the measurement.
5. The top of the bench meets the wall at the left, and its front edge then gives a depth of 597 mm. As a check on the
   camera, the left edge of the bench comes out square to the wall within 2°. Since the floor is not in the picture,
   it is placed one typical bench height (900 mm) below the top, and hence the camera height of 1.64 m is a typical
   value and was not measured.
6. The outlines were obtained from text prompts, i.e. SAM 3 was asked for 94 words ("pliers", "wrench", "spray can",
   "tool"...), and `measure.py` merges the 651 detections into 176 instances with one label each. The outlines are
   kept in [`data/sam3_outlines.json`](data/), and hence SAM 3 is not needed in order to rebuild the model. New
   outlines can be made with [`segment_sam3.py`](../../skills/cad-anything/scripts/segment_sam3.py).
7. Each outline was turned into a solid by `cadanything.frommask`, i.e. what is on the boards is back-projected onto
   its board and extruded, and the following four rules are applied:
   - Where two outlines overlap, the smaller one is placed in front of the larger one.
   - Each tool is carried by a peg in the nearest hole.
   - Round things standing on a top are turned from their width row by row, at the depth where they stand, and a
     thing whose foot is hidden stands at the back.
   - A thing that would cut into another is moved behind it, or in front when there is no room.

## How well the model fits the photo

- The room shell (walls, ceiling, floor) is left out of the edge score, since the photo does not show its corners
  well. The edges of the model then lie a median of **4 px** from edges in the photo (full resolution, 4576 × 3432),
  with **73 %** within 8 px. The values per object are in [`out/edges.txt`](out/edges.txt), and
  [`out/overlay.jpg`](out/overlay.jpg) draws the edges over the photo.
- Each part has one physically based material, i.e. steel where a part of a tool is grey and bright, plastic or
  rubber elsewhere, and matt card for cards and boxes. The color of a part is the median of its pixels, with the
  highlights and the shadows left out, and two things are taken out of the photo first (`cadanything.colour`). The
  first is the warm cast of the bulbs, which was measured on five grey surfaces (concrete and the steel top of the
  bench) and came out the same on all five, i.e. red ×1.4 and blue ×0.6. The second is how strongly each place is
  lit, which was measured on the pegboard (one plywood). No photo pixels are pasted onto the model, and hence no label
  or logo can be read.
- The scene is lit by its own bulbs, and the light level was calibrated on five matt patches. The right wall stays
  about 2.5 stops too dark, because its place is guessed.

## What is not right yet

- The thicknesses are typical values and were not measured (e.g. pliers 14 mm and cards 24 mm), and the depths of the
  boxes on the tables are typical as well.
- The tools are rounded outlines instead of forged shapes, and hence a plier reads from the side as a pill-shaped
  body.
- The printed products are plain color fields, e.g. a blister card has one color.
- The right wall, the ceiling and the height of the cloth-covered table are guessed.
- The depth of the shelf is uncertain by about 100 mm, because the shelf is seen almost edge on.
- Some outlines are wrong or merged, e.g. one clamp sits on a blister card, and some cards are two products in one
  outline.
- The cables, the clutter on the floor and the blue stools in front are not modelled.

## Run it

```
python examples/workshop/measure.py      # the photo -> measurements.json (holes, camera, scale, instances)
python examples/workshop/build.py        # the model -> STEP, GLB, evidence, check, drawings
python examples/workshop/render.py --calibrate   # fit the light level (then set GAIN in render.py)
python examples/workshop/render.py --final --hero   # renders, overlay and edge score
```
