# Workshop wall, from one photo

![Photo and CAD model rendered from the solved camera](out/compare.jpg)

*Left: the photo. Right: the CAD model, rendered in Blender from the camera that was solved from the photo.*

| | |
|---|---|
| ![](out/hero_left.jpg) | ![](out/hero_right.jpg) |

*Views the photo never had. Every hole of the pegboards is a real hole on its fitted grid, and every tool is a
separate solid that you can edit.*

**Source:** [`source/workshop_photo-by-camera-obscura_Unsplash-v-LAxH7JSzI.jpg`](source/), photo by **camera-obscura**
on [Unsplash](https://unsplash.com/photos/v-LAxH7JSzI), under the Unsplash License. The photographer's name is in the
file name, so the credit stays with the picture.

## What came out

- **155 objects, 387 parts**, all CadQuery solids in millimetres:
  - two pegboards of two plywood panels each, with **1,829 holes** on the fitted grids, plus their battens;
  - 99 things hung on the boards or the wall (pliers, wrenches, clamps, chainrings, blister cards, bins, a frame
    tube), each one its own outline from the photo, built as a body with rounded edges in front of the board on a
    peg. Tools are split into their parts: a thinner steel head and thicker plastic handles;
  - screwdrivers, cans and the fire extinguisher, turned from their outlines and split into colour bands (cap, label,
    body);
  - the workbench with its drawers, open niche and legs;
  - 40 things standing on the bench (14), the sink (6), the corner shelf (7) and the table on the right (13);
  - the TV, the receiver, the wall pipes, the string lights, and the sink with its towel;
  - the saddle on its repair stand in front. It is lofted from its side profile in the photo, and its width from nose
    to tail comes from a typical saddle plan. Rails are added underneath.
- `out/workshop.step` (named, coloured parts) and `out/workshop.glb`. Run `build.py` to make them. At 302 MB they are
  not kept in the repository.
- [Drawings](out/drawings/) of the workbench, the right pegboard (both panels and every hole), the corner shelf and the
  fire extinguisher.
- [`out/evidence.md`](out/evidence.md) says how each object is known, and [`out/check.txt`](out/check.txt) shows that
  nothing floats and nothing cuts into anything. It also lists what the check leaves out. The string lights are
  skipped, and 147 of the 154 objects checked are exempted from the support test: the pegboards and their pegs, the
  TV, the receiver, the shelf, the towel, the fire extinguishers, and every numbered item, which includes the things
  on the bench, the sink, the shelf and the right table. For this scene the support test therefore says little.

## How it was measured

1. **The pegboards are the ruler.**
   - `cadanything.grid` finds 841 holes and gives each one a column and a row.
   - Each board turned out to be two plywood panels whose hole grids do not line up across the seam. Fitted as one
     grid, the right board has an error of 3.9 px. Fitted per panel, it is 1.0 to 1.7 px.
2. **One camera for all four panels.** The focal length, heading and pitch were fitted together with each panel's
   place and small rotation, using the hole spacing as the unit.
   - Result: **f = 6787 px** (a 50 mm lens on full frame), median error 1.7 px over 778 holes.
   - The left board comes out on the same wall plane as the right one (4487 vs 4505 mm from the camera),
     although nothing in the fit forced that.
   - Roll trades against the panels' own rotation, so it was set from the room's vertical edges (0.45°) and the
     bench's front edge (0.3°).
3. **The hole pitch from known sizes.** Two references set the pitch:
   - the A4 sheet pinned to the right board (297 mm);
   - the chainring on the left board. Its 50 teeth were counted from the brightness around its rim (Fourier peak at
     50), so with the 1/2 in chain pitch its outside diameter is 207 mm. The ring hangs tilted, so its long axis is
     used.

   Together: **32.0 mm ± 1.5 %**. That is the 32 mm system of drilled cabinet panels, so the boards were most likely
   drilled on it.
4. **Checks kept out of the scale:**
   - The fire extinguisher comes out 300 mm high, inside the 280 to 400 mm of 1 to 2 kg units.
   - The TV comes out **50.1 inches**. The TV check is weaker than it looks: the 50 inch class was chosen after a
     first measurement, and the README says so.
5. **The bench.** Its top meets the wall at the left. Its front edge then gives a depth of 597 mm. The left edge
   comes out square to the wall within 2°, which is a check on the camera.
   - The floor is not in the picture. It is one typical bench height (900 mm) below the top, so the camera height
     (1.64 m) is typical, not measured.
6. **Outlines from text prompts.**
   - SAM 3 was asked for 94 words ("pliers", "wrench", "spray can", "tool"...). `measure.py` merges the 651
     detections into 176 instances, one label each.
   - The outlines are kept in [`data/sam3_outlines.json`](data/), so SAM 3 is not needed to rebuild. To make your own,
     use [`segment_sam3.py`](../../skills/cad-anything/scripts/segment_sam3.py).
7. **From outline to solid (`cadanything.frommask`).** What is on the boards is back-projected onto its board and
   extruded:
   - Where two outlines overlap, the smaller one hangs in front.
   - A peg in the nearest hole carries each tool.
   - Round things standing on a top are turned from their width row by row, at the depth where they stand. A thing
     whose foot is hidden stands at the back.
   - A thing that would cut into another is moved behind it, or in front when there is no room.

## How well the model fits the photo

- **Edges.** The room shell (walls, ceiling, floor) is left out of this score, since the photo does not show its
  corners well. The model's edges then lie a median **4 px** from edges in the photo (full resolution, 4576 × 3432),
  with **73 %** within 8 px.

  Per object in [`out/edges.txt`](out/edges.txt); [`out/overlay.jpg`](out/overlay.jpg) draws them over the photo.
- **Colour.** Each part has one physically based material:
  - **steel and plastic:** steel where a tool's part is grey and bright, plastic or rubber elsewhere;
  - **matt card:** for cards and boxes.

  Its colour is the median of the part's pixels, with highlights and shadows left out. Two things are taken out of
  the photo first (`cadanything.colour`):
  - **the warm cast of the bulbs,** measured on five grey surfaces (concrete and the bench's steel top). It came out
    the same on all five: red ×1.4, blue ×0.6;
  - **how strongly each place is lit,** measured on the pegboard (one plywood).

  No photo pixels are pasted onto the model, so no label or logo can be read.
- **Light.** The scene is lit by its own bulbs. The level was calibrated on five matt patches. The right wall stays
  about 2.5 stops too dark because its place is guessed.

## What is not right yet

- **Thicknesses are typical,** not measured: pliers 14 mm, cards 24 mm, and so on. Box depths on the tables are
  typical too.
- **Tools are rounded outlines, not forged shapes.** From the side, a plier reads as a pill-shaped body, not as the
  real tool.
- **Printed products are plain colour fields.** A blister card is one colour.
- **Guessed:** the right wall, the ceiling and the height of the cloth-covered table.
- **The shelf's depth is uncertain by about 100 mm,** because it is seen almost edge on.
- **Some outlines are wrong or merged.** One clamp sits on a blister card, and some cards are two products in one
  outline.
- **Not modelled:** the cables, the clutter on the floor and the blue stools in front.

## Run it

```
python examples/workshop/measure.py      # the photo -> measurements.json (holes, camera, scale, instances)
python examples/workshop/build.py        # the model -> STEP, GLB, evidence, check, drawings
python examples/workshop/render.py --calibrate   # fit the light level (then set GAIN in render.py)
python examples/workshop/render.py --final --hero   # renders, overlay and edge score
```
