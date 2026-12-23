# Side bearing, from a 1919 engineering drawing

![The 1919 drawing next to the same views redrawn from the CAD model](out/compare.jpg)

*Left: the drawing, as scanned. Right: the same view drawn again from the CAD model, at the same size. Every line
on the right is a projection of the solid.*

| | |
|---|---|
| ![](out/render.jpg) | ![](out/render_back.jpg) |

*The model rendered in Blender. Turned over (right), it shows what the drawing only gives in hidden lines and
sections: the two pockets are open at the back, and the middle rib has a curved back edge.*

**Source:** [`source/side-bearing_drawing-by-Ralph-Flagg-Windoes_Commons-93571948.pdf`](source/), Supplementary
Plate 8 of *Shop sketching* by **Ralph Flagg Windoes** (Bruce Publishing, Milwaukee, 1919). The scan is by the
Internet Archive and is kept on
[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Shop_sketching,_a_course_of_problems_for_mechanical_drawing_students_(IA_shopsketchingcou00wind).pdf).
It is in the public domain in the US, because it was published in 1919 (PD-US-expired). The file is kept unchanged,
and the author's name is in its file name.

The part is a cast "car body side bearing for U.P. refrigerator cars": malleable iron, four per car. It is a flange
with four bolt lugs and a curved hollow box. The box is the pad that rests on the truck's bolster when the car body
rolls.

## What came out

- **One CadQuery solid in millimetres** (`out/side_bearing.step`, `out/side_bearing.glb`). It is valid, has a volume
  of 43.36 in³, and has these features:
  - the flange with four lugs, the notches between them, four bosses and four holes;
  - the box, whose upper edge is an arc of 24 in radius;
  - two pockets open at the back, and the middle rib with its 7 in radius back edge;
  - the rounded edges of the bearing face.
- **Every one of the 33 dimensions on the drawing** is in a table. The table gives the view, what the dimension
  measures, the value as written, the length as drawn and the value on the model:
  - [`out/reading.md`](out/reading.md) has the reading;
  - [`out/dimensions.md`](out/dimensions.md) compares drawing and model.
  - **The model matches every written dimension within 0.005 mm.**
- **[`out/evidence.md`](out/evidence.md)** marks each size of the model. Sizes taken from the drawing are "stated",
  with the id of their dimension. Sizes that follow from written ones show the arithmetic. Sizes the drawing leaves
  open are "estimated", read from its lines.
- **[A redrawn A3 sheet](out/drawings/FD-001_side_bearing.pdf)** at 1:2, in the original's views and arrangement:
  - third-angle projection;
  - a front view with hidden lines;
  - a side view cut on the centre line;
  - section A-A below the front view.

  Every dimension appears once, in mm. The lines follow ISO 128: 0.5 mm continuous for visible edges, 0.25 mm
  dashed for hidden edges, 0.25 mm chain for centre lines, 0.25 mm for dimensions and hatching. The title block carries the third-angle symbol. A table on the sheet lists
  the written, drawn and modelled sizes.
- **[`out/overlay.jpg`](out/overlay.jpg)** lays the model's outlines over the scan, and
  [`out/deviation.md`](out/deviation.md) scores them per feature.

## How it was read

1. **Finding the drawing.** A dimensioned drawing that is free to publish is hard to find. Most of the drawings on
   Wikimedia Commons are CC BY-SA, and most textbook plates of the 1910s give sizes as letters with proportion
   rules. *Shop sketching* (1919) is public domain and has working drawings with real fractions. Plate S8 has
   three views, a section, holes, bosses, fillets and three radii.
2. **The views.** The drawing is in **third-angle projection**:
   - the front view looks at the bearing face;
   - the right side view sits to its right. It is cut on the vertical centre plane: its walls are hatched;
   - section A-B sits below the front view. It is a horizontal cut through the lower pocket, seen from below.

   Neither section hatches anything behind the pockets, so **the pockets are open at the back**. The drawing does
   not say so in words.
3. **The dimensions.**
   - All 31 written dimensions were read by eye from ruler crops of the scan (`cadanything.imaging.ruler_crop`).
   - Each one went into `measure.py` with its view and what it measures.
   - Two more are the width and depth that section A-B shows without writing them.
   - Three labels needed a closer look: the "3/4 R" of the bosses, the "1 1/2 R" of the lugs and the "24 R" of the
     box edge (zoomed six times).
4. **The lines.** For each dimension, `measure.py` finds the lines that the dimension refers to:
   - a guess from the crops moves to the centre of the nearest dark line;
   - holes, bosses and lug arcs come from circle fits;
   - the box edge and the rib's back edge come from arc fits.

   The pixel length of every dimension therefore comes from the scan, not from the eye.
5. **The scale** is the least-squares ratio of pixels to written inches over the 20 length dimensions of 1 inch or
   more.
   - The result is **74.17 px per inch**:
     - front view 74.36 (74.16 horizontal, 74.68 vertical);
     - side view 74.08;
     - section 73.97.
   - The sheet states no scale. The printed page is 1:4.04.
   - Drawn at that scale, the 20 long dimensions are within **0.095 in** of what is written (median 0.027 in). The
     draftsman drew to scale, and well.
6. **What the drawing leaves open, and how it was closed:**
   - **The lug arcs.** A 1 1/2 in radius that ends 1 1/4 in past the hole needs its centre 1/4 in toward the box.
     The scan agrees: fitted on three lugs, the centre sits 0.26 in toward the box. The arc is then exactly tangent
     to the straight sides, 1 1/2 in from the holes.
   - **The flat of the bearing face.** The box is 3 3/4 high and is drawn with a second line inside its outline,
     3 1/2 apart. This was read as a 1/8 in round on the face's long edges, and the scan gives 3.79 and 3.55 in.
   - **The lower edge of the box.** Only the upper edge has a radius (24 R). The lower one is made concentric with it
     (20 1/4 R). The scan's fit gives 25.35 and 20.78 in: on an 8 in chord, a radius is the least certain thing on a
     sheet.
   - **The notches between the lugs** are not dimensioned. They are two arcs, tangent to the lugs, that meet at the
     box edge on the centre line (R 1.21 in), which is the curve the drawing shows.
   - **Typical or drawn sizes:**
     - end walls 3/8 in, like the other walls;
     - box corners in plan 3/8 in;
     - pocket corners 1/4 in.

## How well the model fits the drawing

- **The overlay.** The model's outlines are projected onto the scan. The scale is the one from step 5, and each view
  is placed by a single datum:
  - the front view by the centre of the hole pattern;
  - the side view by the back face and the hole centre lines;
  - section A-B by the back face and the end walls.

  For the side view and section A-B, the solid is cut where the drawing cuts it. Nothing is fitted to the lines
  that are then scored.
- **The distance.** Each 1 px step along the model's outlines is measured to the middle of the nearest drawn line.
  The scan's lines are thinned to one pixel for this.
- **The result.** Over all visible outlines, the **median is 0.48 mm** on the part, with 71 % within 1 mm and 87 %
  within 2 mm. By feature:
  - holes, lug arcs, straight sides, back face, bearing face and rib arc: medians of 0.34 mm, 90 % within about
    1 mm;
  - box edges (24 R): median 0.34 mm, 90 % within 2.26 mm;
  - **bosses: median 2.9 mm.** This is the one clear disagreement on the sheet. They are written 3/4 R and drawn
    0.85 R, in both the front view and the side view. The model follows the written size.
  - hidden lines of the pockets: median 0.96 mm. The drawing shows them dashed, so a part of each line has no ink
    to meet.

  All numbers are in [`out/deviation.md`](out/deviation.md).

## What is not right yet

- **Junction fillets are left out.** The drawing shows small fillets where the box meets the flange and inside the
  pockets, and gives no size for them, so the model has sharp inner corners there.
- **The rib's taper.** The side view draws the rib thinner toward its back edge. The model keeps it 3/8 in all the
  way, because that is the only size written for it.
- **The bearing face.** Reading 3 3/4 against 3 1/2 as a 1/8 in round is an interpretation. The other reading, a
  1/8 in step, would make a different casting.
- **Thread, draft and machining allowances** are not on the drawing, and they are not in the model.

## Proposed package additions (not made here; the package belongs to another workstream)

- `gadrawing`: a `projection="third"` option for the title block (here `third_angle()` in `verify.py` paints over
  the first-angle symbol), a cutting-plane helper with letters and viewing arrows, and a section view that cuts and
  hatches in one call.
- `imaging`: `thin()` (Zhang-Suen), the line-centre finder `refine()`, and the robust `fit_circle()` and
  `ring_points()` of `measure.py`.
- A drawing-overlay module. It would project hidden-line outlines onto a scan by one datum per view and score them
  per feature (`mapping()` and `overlay()` in `verify.py`).
- Measurement without a mesh: `ray_hits()` (exact line and face crossings) and an exact bounding box (`build.py`).
- `pypdfium2` (Apache-2.0 / BSD-3) as a dependency, for sources that come as PDF.

## Run it

```
python examples/from-drawing/measure.py   # the PDF -> data/plate_S8.png, measurements.json, out/reading.md
python examples/from-drawing/build.py     # the model -> STEP, GLB, evidence.md, dimensions.md
python examples/from-drawing/verify.py    # overlay.jpg, deviation.md, the redrawn sheet, compare.jpg
python examples/from-drawing/render.py    # Blender stills: render.jpg, render_back.jpg
```

`measure.py` needs `pypdfium2` to read the PDF (`pip install pypdfium2`).
