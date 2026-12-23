# Side bearing from a 1919 engineering drawing

![The 1919 drawing next to the same views redrawn from the CAD model](out/compare.jpg)

*The drawing is shown on the left as it was scanned, and the same view, drawn again from the CAD model at the same
size, is shown on the right, where every line is a projection of the solid.*

| | |
|---|---|
| ![](out/render.jpg) | ![](out/render_back.jpg) |

*The model was rendered in Blender, and turned over (right) it shows what the drawing gives only in hidden lines and
sections, i.e. the two pockets are open at the back and the middle rib has a curved back edge.*

The source is [`source/side-bearing_drawing-by-Ralph-Flagg-Windoes_Commons-93571948.pdf`](source/), i.e.
Supplementary Plate 8 of *Shop sketching* by **Ralph Flagg Windoes** (Bruce Publishing, Milwaukee, 1919). The scan
was made by the Internet Archive and is kept on
[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Shop_sketching,_a_course_of_problems_for_mechanical_drawing_students_(IA_shopsketchingcou00wind).pdf).
It is in the public domain in the US, because it was published in 1919 (PD-US-expired). The file is kept unchanged,
and the name of the author is in its file name.

The part is a cast "car body side bearing for U.P. refrigerator cars", made of malleable iron, with four bearings per
car. It is a flange with four bolt lugs and a curved hollow box, and the box is the pad that rests on the bolster of
the truck when the car body rolls.

## Results

- The model is **one CadQuery solid in millimetres** (`out/side_bearing.step`, `out/side_bearing.glb`), which is
  valid and has a volume of 43.36 in³, and it has the following four features:
  - The flange has four lugs, the notches between them, four bosses and four holes.
  - The upper edge of the box is an arc of 24 in radius.
  - Two pockets are open at the back, and the middle rib has a back edge of 7 in radius.
  - The edges of the bearing face are rounded.
- **Every one of the 33 dimensions on the drawing** is presented in a table that gives the view, what the dimension
  measures, the value as written, the length as drawn and the value on the model. The reading is in
  [`out/reading.md`](out/reading.md), and the comparison of the drawing and the model is in
  [`out/dimensions.md`](out/dimensions.md), where **the model matches every written dimension within 0.005 mm**.
- **[`out/evidence.md`](out/evidence.md)** marks each size of the model, and the sizes taken from the drawing are
  marked "stated" with the id of their dimension. The sizes that follow from written ones are given with the
  arithmetic, and the sizes that the drawing leaves open are marked "estimated" and read from its lines.
- **[A redrawn A3 sheet](out/drawings/FD-001_side_bearing.pdf)** at 1:2 uses the views and the arrangement of the
  original, i.e. third-angle projection, a front view with hidden lines, a side view cut on the centre line and
  section A-A below the front view. Every dimension appears once and in mm, and the lines follow ISO 128 with 0.5 mm
  continuous lines for visible edges, 0.25 mm dashed lines for hidden edges, 0.25 mm chain lines for centre lines
  and 0.25 mm lines for dimensions and hatching. The title block carries the third-angle symbol, and a table on the
  sheet lists the written, drawn and modelled sizes.
- **[`out/overlay.jpg`](out/overlay.jpg)** lays the outlines of the model over the scan, and
  [`out/deviation.md`](out/deviation.md) scores them per feature.

## Reading of the drawing

1. A dimensioned drawing that is free to publish was hard to find, since most of the drawings on Wikimedia Commons
   are CC BY-SA and most textbook plates of the 1910s give sizes as letters with proportion rules. *Shop sketching*
   (1919) is in the public domain and has working drawings with real fractions, and Plate S8 has three views, a
   section, holes, bosses, fillets and three radii.
2. The drawing is in **third-angle projection**, and it has the following three views:
   - The front view looks at the bearing face.
   - The right side view sits to the right of the front view, and it is cut on the vertical centre plane, so its
     walls are hatched.
   - Section A-B sits below the front view, and it is a horizontal cut through the lower pocket, seen from below.

   Neither section hatches anything behind the pockets, so **the pockets are open at the back**, although the drawing
   does not say so in words.
3. All 31 written dimensions were read by eye from ruler crops of the scan (`cadanything.imaging.ruler_crop`), and
   each one was entered into `measure.py` with its view and what it measures. Two more dimensions are the width and
   the depth that section A-B shows without writing them. Three labels needed a closer look: the "3/4 R" of the
   bosses, the "1 1/2 R" of the lugs and the "24 R" of the box edge (zoomed six times).
4. For each dimension, `measure.py` finds the lines that the dimension refers to in the following three ways:
   - A guess from the crops is moved to the centre of the nearest dark line.
   - The holes, the bosses and the lug arcs are obtained from circle fits.
   - The box edge and the back edge of the rib are obtained from arc fits.

   Hence, the pixel length of every dimension is obtained from the scan instead of from the eye.
5. The scale was obtained as the least-squares ratio of pixels to written inches over the 20 length dimensions of
   1 inch or more. The result is **74.17 px per inch** (front view 74.36, i.e. 74.16 horizontal and 74.68
   vertical, side view 74.08 and section 73.97). The sheet states no scale, and the printed page is at 1:4.04. Drawn
   at that scale, the 20 long dimensions are within **0.095 in** of what is written (median 0.027 in).
6. The drawing leaves the following five things open, and each of them was closed as follows:
   - The lug arcs have a radius of 1 1/2 in that ends 1 1/4 in past the hole, which needs a centre 1/4 in toward the
     box. The scan agrees with this, since the centre fitted on three lugs sits 0.26 in toward the box. The arc is
     then exactly tangent to the straight sides, 1 1/2 in from the holes.
   - For the flat of the bearing face, the box is 3 3/4 in high and is drawn with a second line inside its outline
     3 1/2 in apart, which was read as a 1/8 in round on the long edges of the face (the scan gives 3.79 and 3.55 in).
   - Only the upper edge of the box has a radius (24 R), so the lower edge is made concentric with it (20 1/4 R).
     The fit on the scan gives 25.35 and 20.78 in; however, on an 8 in chord a radius is the least certain size on a
     sheet.
   - The notches between the lugs are not dimensioned, and they are made as two arcs that are tangent to the lugs
     and meet at the box edge on the centre line (R 1.21 in), as the drawing shows them.
   - The end walls (3/8 in, like the other walls), the box corners in plan (3/8 in) and the pocket corners (1/4 in)
     are typical or drawn sizes.

## Fit of the model to the drawing

- For the overlay, the outlines of the model are projected onto the scan with the scale of step 5, and each view is
  placed by a single datum in the following way:
  - The front view is placed by the centre of the hole pattern.
  - The side view is placed by the back face and the centre lines of the holes.
  - Section A-B is placed by the back face and the end walls.

  For the side view and section A-B, the solid is cut where the drawing cuts it, and nothing is fitted to the lines
  that are scored afterwards.
- The distance is measured from each 1 px step along the outlines of the model to the middle of the nearest drawn
  line, and the lines of the scan are thinned to one pixel for this purpose.
- Over all visible outlines, the **median is 0.48 mm** on the part, with 71 % within 1 mm and 87 % within 2 mm, and
  the results by feature are the following:
  - The holes, lug arcs, straight sides, back face, bearing face and rib arc have medians of 0.34 mm, with 90 % within
    about 1 mm.
  - The box edges (24 R) have a median of 0.34 mm, with 90 % within 2.26 mm.
  - **The bosses have a median of 2.9 mm**, which is the one clear disagreement on the sheet, since they are written
    3/4 R and drawn 0.85 R in both the front view and the side view, and the model follows the written size.
  - The hidden lines of the pockets have a median of 0.96 mm, since the drawing shows them dashed and a part of each
    line has no ink to meet.

  All the numbers are presented in [`out/deviation.md`](out/deviation.md).

## Limits

- The junction fillets are left out, since the drawing shows small fillets where the box meets the flange and inside
  the pockets without giving a size for them, and hence the model has sharp inner corners there.
- The side view draws the rib thinner toward its back edge; however, the model keeps it 3/8 in all the way, because
  that is the only size written for it.
- The reading of 3 3/4 against 3 1/2 on the bearing face as a 1/8 in round is an interpretation, and the other
  reading, i.e. a 1/8 in step, would give a different casting.
- Threads, draft and machining allowances are not on the drawing, and they are not included in the model.

## Proposed additions to the package

The additions were not made here, since the package belongs to another workstream, and the following four are
proposed:
- The `gadrawing` module could get a `projection="third"` option for the title block (here `third_angle()` in
  `verify.py` paints over the first-angle symbol), a cutting-plane helper with letters and viewing arrows, and a
  section view that cuts and hatches in one call.
- The `imaging` module could get `thin()` (Zhang-Suen), the line-centre finder `refine()`, and the
  `fit_circle()` and `ring_points()` of `measure.py`.
- A drawing-overlay module could project hidden-line outlines onto a scan by one datum per view and score them per
  feature (`mapping()` and `overlay()` in `verify.py`).
- Measurement without a mesh could be added by `ray_hits()` (exact line and face crossings) and an exact bounding box
  (`build.py`).

## Running the example

```
python examples/from-drawing/measure.py   # the PDF -> data/plate_S8.png, measurements.json, out/reading.md
python examples/from-drawing/build.py     # the model -> STEP, GLB, evidence.md, dimensions.md
python examples/from-drawing/verify.py    # overlay.jpg, deviation.md, the redrawn sheet, compare.jpg
python examples/from-drawing/render.py    # Blender stills: render.jpg, render_back.jpg
```

The script `measure.py` needs `pypdfium2` in order to read the PDF, and `pypdfium2` comes with the `pdf` extra
(`pip install -e ".[pdf]"`), which `.[all]` includes.
