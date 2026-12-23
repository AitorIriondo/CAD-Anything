# Open office, from one photo

![Photo and CAD model rendered from the solved camera](out/compare.jpg)

*The photo is shown on the left, and the CAD model is shown on the right, rendered in Blender from the camera that
was solved from the photo.*

| | |
|---|---|
| ![](out/hero_aisle.jpg) | ![](out/hero_top.jpg) |

*These two views were rendered from cameras that the photo never had, and every chair, desk, monitor, column and
planter in them is a separate parametric solid.*

The source is the photo [`source/open-office_photo-by-tiago-ib-machado_Unsplash-IyBA92qZ3_A.jpg`](source/) by
**tiago-ib-machado** on Unsplash (photo id `IyBA92qZ3_A`, taken from the original file name), which is published
under the Unsplash License. The page address was not checked, and the id is given as it came with the file.

## What came out

- The model contains **118 objects and 3,119 parts**, all CadQuery solids in millimetres, which consist of the
  following:
  - The floor consists of 1,484 separate pine boards with a width of 98 mm (measured from the seams in the photo),
    with staggered end joints and a color of its own for each board.
  - The three round pod desks are ring tops with their green sled legs where the legs are seen. Straight desks with
    chairs are placed where monitors stand but no desk top or chair was outlined, and they are marked "guessed",
    since they are implied by the monitors.
  - There are 23 task chairs (17 placed and turned in order to fit their outlines, and 6 implied by monitors) and 16
    monitors on their stands.
  - There are six plants, i.e. two Monstera with split and holed leaves on stalks, three palms with fronds of narrow
    leaflets and a bird of paradise. Each plant is as tall and as wide as its outline, and it stands in a pot turned
    from the photo where the pot is seen.
  - The back wall has 17 steel windows, i.e. 10 from their outlines and 7 that repeat them where the wall continues.
    Each window is an opening with glazing bars and with the sky behind it as a light.
  - The mobile whiteboard is included, as well as the timber columns, the beams, the joists and the boarded deck of
    the ceiling and the round ducts with their hangers.
  - In addition, the model contains 21 pendants, a second whiteboard, the exit sign (without text), the red
    sprinkler riser, three sprinkler runs with heads and two cable trays.
- The three people in the photo are left out of the model on purpose.
- The files `out/open-office.step` (with named and colored parts) and `out/open-office.glb` are made by running
  `build.py`, and the STEP file is 218 MB, since every floor board and every leaf is a solid.
- [Drawings](out/drawings/) were made of a pod desk, a chair and a monitor.
- The file [`out/evidence.md`](out/evidence.md) states how each object is known, and [`out/check.txt`](out/check.txt)
  shows that nothing floats and nothing cuts into anything (the leaves that rest on a desk top are listed as an
  allowed contact).

## How it was measured

1. The room has no grid; however, it has two families of straight lines at right angles, since the floor boards and
   the ceiling joists run in one direction and the big ceiling beams in the other. Their vanishing points were found
   at (13516, 2298) and (630, 2064) by sequential RANSAC on 2,876 line segments
   ([`cadanything.vps`](../../skills/cad-anything/scripts/cadanything/vps.py), CLI [`tools/vps.py`](tools/vps.py)),
   and the vanishing point of the verticals was found at (7696, -307931).
2. The two horizontal vanishing points at a right angle give a focal length of **f = 5364 px** (i.e. a 27.6 mm lens
   on full frame). Since the verticals of the photo were straightened in editing, the principal point is not at the
   image centre (row 2336), and the fit of its row to all three vanishing points places it at **row 2040**. The
   camera has a heading of 28.2°, a pitch of 0.8° and a roll of -1.0°. As a check that was kept out of the fit, the
   verticals of the model point 0.3° from the measured vanishing point of the columns.
3. Lens distortion was looked for and found to be small. The best radial term (k1 = -0.015) lets 2 % more segment
   length agree with three vanishing points than no term at all, and hence the photo is used as it is
   ([`tools/distortion.py`](tools/distortion.py)).
4. In order to obtain the scale, the camera was set at a height of 1, which places the tops of the two near desks
   0.521 and 0.534 camera heights above the glides of their legs. With a typical desk height of 740 mm (700 to 770
   mm), the **camera is 1402 mm ± 2.9 %** high.
5. The following checks were kept out of the scale:
   - Two desks further back (of the same product) come out **717 mm and 748 mm** high, and both of them pass.
   - The monitor at the left desk, whose stand foot is seen, comes out **558 mm wide**, which is a 24 inch class (532
     to 560 mm). However, the class was chosen after a first look, and hence this check is not independent of the measurement.
   - The **chairs**, which are all one model, come out at the same height wherever they stand, since the backrest
     tops of ten fully seen chairs are **991 mm ± 26 mm** (mean and spread). That number then set the height of the
     chair model.
   - The two columns whose feet are seen are **283 and 284 mm** wide, and the other columns are placed at the depth
     where a width of 285 mm fits their width in the image. The underside of the beams is **3910 mm** above the
     floor, which was measured at the top of the column whose foot and top are both seen.
6. The outlines were obtained from text prompts, i.e. SAM 3 was asked for 36 words ("office chair", "computer
   monitor", "table top", "table leg", "wooden column", "lamp shade", "planter"...), which gave 357 detections. The
   outlines are kept in [`data/sam3_outlines.json`](data/), and hence SAM 3 is not needed in order to rebuild the
   model. Since the photo is 7008 × 4672 px and the full-size masks fill the 8 GB GPU, the prompts with many
   detections were run on a half-size copy, and their outlines were scaled back.
7. Each outline was turned into a parametric solid
   ([`cadanything.library.office`](../../skills/cad-anything/scripts/cadanything/library/office.py),
   [`cadanything.fit`](../../skills/cad-anything/scripts/cadanything/fit.py)) in the following ways:
   - For a pod desk, the lower edge of the 25 mm edge band of its top was back-projected onto the plane at 715 mm.
     This edge was then fitted with a circle (radii 1530, 1915 and 1584 mm; rms 10, 13 and 70 mm). The ring has a
     typical depth of 750 mm, and a column that stands in the ring passes through a cut-out.
   - A chair was placed from its five-star base and turned from its backrest, as described in "Chairs, one by one"
     below.
   - For a monitor, the ray through the lower edge of its outline, at a typical 105 mm above the desk, gives its
     place, and its width and height come from the outline at that depth.
   - A planter was turned from its outline where it stands on the floor, and the leaves were sampled over the outline
     of the plant at the depth of the pot. A plant whose pot is hidden gets a planter in the centre of the pod below
     it, since the one pot that is seen stands in the centre of a pod.
   - The floor boards run along the joists with a width of 98 mm, i.e. the mean of four gaps between seams at the
     bottom edge of the photo (96, 100, 110 and 85 mm). The board lengths of 2.1 to 4.2 m and the joints are
     guessed.
   - For the plants, the species was read from the photo (Monstera, palm), and the height and the spread come from
     the outline at the depth of the pot. The leaves and the fronds are modelled as parametric leaves of the package
     (cadanything-style parametric leaves) instead of being traced.
   - Each outlined window was placed on the plane of the back wall and then repeated at the seen spacing where the
     wall continues (guessed). Each window is an opening with steel glazing bars and a bright sky behind it.
   - Each part has one physically based material, with the cast of the light removed
     (`cadanything.colour.Palette` on the white walls and the whiteboard). The honey pine of the floor and the pots
     take their colors from the photo between the reflections. The walls and the desk tops have typical colors
     (white paint, matt slate linoleum), because no surface of one color spans the room in order to divide out how
     strongly each place is lit.

## Chairs, one by one

Each chair was placed from its five-star base and turned from its backrest in the following four steps:

1. The lowest blobs of the SAM 3 outline of the chair are taken as its casters, and the lowest pixel of each caster is
   taken as a point on the floor.
2. When three or more casters are seen, the five-star base (with casters on a 320 mm circle) is fitted to them by
   least squares on the image points (rms in the table), and this fit gives its place and the turn of the star. When
   fewer casters are seen, the place comes from the top edge of the backrest. Where the bottom is hidden behind a
   desk, the place comes from the lowest point of the outline or from its top taken as the backrest top (988 mm).
   Each of these candidates is refined, and the one whose projected chair overlaps the outline best is kept.
3. The top centre of the backrest lies 305 mm behind the base centre at a height of 988 mm, while the measured
   backrest top is 991 mm ± 26 mm. The seat is turned until this point lands on the top of the outline, and the
   remaining error is given in the table. Of the two solutions, the one that faces the desk is kept, since the photo
   shows the backs of the chairs.
4. The overlap of the projected chair (a solid silhouette) with its outline is then maximized, and only what an
   outlined thing nearer to the camera covers is counted as hidden. The search is held near the estimate of the chair
   itself, i.e. within 150 mm and 30 deg of a five-star fit and within 400 mm and 60 deg otherwise. A fit is refused
   when the base centre stands in a column or the backrest stands inside the ring of a desk top. For a chair without
   a base fit, a fit is also refused when the whole projected chair is narrower than its outline or much wider, since
   such a fit has the wrong depth. For example, a chair placed far too near scores well, because most of it falls on
   desk tops that count as hidden. After that, a chair whose backrest would cut into a desk top is moved out radially in 10 mm
   steps until it clears the top, and the table states how far it was moved. The size of the chair is tried at 0.974,
   0.987, 1, 1.013 and 1.026 (the spread of the measured backrest tops), and the size with the best overlap is kept.

| chair | outline box (px) | casters seen | base from | caster fit rms (px) | backrest top error (px) | place x, y (mm) | turn (deg) | scale | overlap before | overlap after | edges: median px, within 8 px |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Chair 1 | 5842-6827 x 2723-4034 | 3 | five-star fit | 17.4 | 8.2 | 4098, 2773 | 142.0 | 0.974 | 0.44 | 0.66 | 12.0, 42 % |
| Chair 2 | 2-857 x 2626-4124 | 3 | five-star fit | 12.6 | 18.0 | -176, 4653 | -170.0 | 1 | 0.69 | 0.72 | 12.0, 39 % |
| Chair 3 | 1567-2391 x 2557-3757 | 4 | five-star fit (moved 30 mm out) | 44.7 | 8.1 | 1083, 4972 | -162.0 | 0.974 | 0.62 | 0.69 | 11.3, 44 % |
| Chair 4 | 4205-5061 x 2570-3880 | 4 | five-star fit | 26.0 | 41.4 | 3169, 3722 | 118.0 | 1.013 | 0.63 | 0.73 | 11.3, 45 % |
| Chair 5 | 3435-3783 x 2352-2886 | 3 | five-star fit (moved 110 mm out) | 16.0 | 4.8 | 4962, 8819 | 159.0 | 0.974 | 0.66 | 0.68 | 5.7, 72 % |
| Chair 6 | 2267-2787 x 2433-3325 | 3 | five-star fit | 12.5 | 4.4 | 2025, 6411 | -57.0 | 0.974 | 0.42 | 0.55 | 5.7, 63 % |
| Chair 7 | 3683-4267 x 2490-3440 | 3 | five-star fit | 11.9 | 5.2 | 3405, 5127 | 80.0 | 1 | 0.47 | 0.55 | 5.7, 63 % |
| Chair 8 | 2916-3041 x 2329-2865 | 0 | backrest top edge |  |  | 3682, 8191 | 26.7 | 1 | 0.42 | 0.42 | 8.0, 57 % |
| Chair 9 | 4106-4250 x 2333-2586 | 0 | outline top as backrest top (moved 170 mm out) |  |  | 7166, 9731 | 151.8 | 1 | 0.35 | 0.25 | 8.9, 50 % |
| Chair 10 | 4538-4609 x 2405-2578 | 0 | lowest point |  |  | 11294, 13737 | 151.8 | 0.974 | 0.19 | 0.20 | >= 25 (cap), 0 % |
| Chair 11 | 2155-2409 x 2390-2581 | 0 | outline top as backrest top |  |  | 1897, 7795 | -140.4 | 0.974 | 0.44 | 0.80 | 6.8, 66 % |
| Chair 12 | 6608-6980 x 2515-3375 | 1 | outline top as backrest top |  |  | 6341, 3504 | -37.3 | 0.987 | 0.50 | 0.65 | 8.0, 58 % |
| Chair 13 | 2685-2828 x 2248-2684 | 0 | outline top as backrest top |  |  | 5618, 14837 | 128.0 | 1 | 0.54 | 0.60 | 5.7, 67 % |
| Chair 14 | 1080-1565 x 2667-3076 | 3 | five-star fit | 20.5 | 152.5 | 862, 8314 | -21.0 | 0.974 | 0.24 | 0.25 | 8.0, 62 % |
| Chair 15 | 6776-7029 x 3099-3621 | 0 | lowest point (moved 110 mm out) |  |  | 5527, 3269 | -129.0 | 0.974 | 0.23 | 0.34 | 12.0, 39 % |
| Chair 16 | 3811-3858 x 2282-2363 | 0 | lowest point |  |  | 16421, 26744 | 151.8 | 0.974 | 0.25 | 0.26 | too small |
| Chair 17 | 5565-5774 x 2746-3196 | 1 | 1 caster |  |  | 5938, 4959 | -57.7 | 1 | 0.11 | 0.11 | 11.3, 46 % |

The overlap is the area that the projected chair and its outline share, divided by the area that they cover
together. After the fit, it lies between 0.11 and 0.80, with a median of 0.55 (0.44 at the measured start) and a
median of 0.67 for the eight chairs with a five-star fit. These numbers are about twice those of the first version of this page (median 0.33), since that
version filled the triangles of the projected model in one even-odd pass. Hence, the overlapping front and back faces
cancelled each other, and about 14,000 of 31,000 pixels of the silhouette of each chair were missing. Every overlap
is now measured against the solid silhouette; however, the model is one generic task chair, and the thin, curved
frames and the mesh of the real chairs do not fill the same pixels. The caster and backrest columns of the table are
the direct checks of place and turn, and the chair-fit sheet [`out/chair_fit.jpg`](out/chair_fit.jpg) draws each
outline (yellow) over the projected model (magenta).

## What the photo shows, and what the model has

The photo was gone through region by region by using six crops with rulers, and the counts in the photo column are
the elements that can be told apart in it.

| element | in the photo | in the model | evidence |
|---|---|---|---|
| timber columns | 11 | 11 | 2 from their feet, 9 from their width (all 285 mm) |
| ceiling beams (dark steel) and timber joists, boarded deck | beams over each column line, joists across | beams over the 11 columns' lines, joists every 600 mm, deck boards 140 mm | joist spacing and board width typical |
| round pod desks | 3 near, more behind | 3 | circle fits of the front edges |
| straight desks behind | several (seen through monitors) | 6 | guessed: implied by outlined monitors |
| task chairs | 17 outlined (SAM 3, score 0.4 and up), more partly hidden | 17 fitted + 6 implied | the table above; implied ones guessed |
| monitors | 18 outlined | 16 | from the lower edge of each outline |
| webcams on the monitors | on most monitors | 16 (one per monitor) | typical 100 x 32 x 30 mm |
| keyboards, mice, phones, desk lamps | not visible (the desk tops are seen past the monitors' backs) | 0 | not in the photo |
| laptop, cables coiled on the desk tops | 1 laptop, several cable coils | 0 | not modelled |
| plants | 3 palms, 2 Monstera, 1 Strelitzia-like, small ones | 6 | species from the photo; size from the outlines |
| pendant lights | 19 linear and 6 drum outlined | 21 | outlines at a guessed 3.0 m |
| pendant cords | on every pendant | 2 per linear, 1 per drum | typical |
| round ducts | 2 insulated flexible, 3 spiral (5 outlined) | 3 | outlines at a guessed 3.65 m |
| duct hangers | straps along the ducts | every 1.5 m | typical |
| sprinkler pipes and heads | white pipes under the joists, heads | 3 runs, heads every 3 m | lines read on the photo; height and spacing typical |
| red sprinkler riser | 1 at the left edge | 1 | guessed place (on the left wall) |
| cable trays (wire) | 2 runs | 2 | lines read on the photo; height guessed 3.3 m |
| exit sign | 1 | 1 (no text) | a typical 300 mm sign sets its depth |
| whiteboards | 2 | 2 | outlines; bottom at a typical 850 mm |
| windows of the back wall | 12 outlined (steel, glazing bars, stone reveals) | 17 (10 from outlines, 7 repeated) | widths and heads measured; sills typical 900 mm |
| right-hand wall section with windows | at the photo's right edge | 0 | not modelled |
| blinds, radiators, doors, bins | none seen | 0 | not in the photo |
| people | 3 (one at the left edge, two at the back) | 0 | left out on purpose |

## How well the model fits the photo

- The edges of the model, drawn from the solved camera ([`out/overlay.jpg`](out/overlay.jpg)), lie a median of
  **12 px** from edges in the photo (full resolution, 7008 × 4672). Of these edges, 42 % lie within 8 px (43 % without
  the room shell and the ceiling). The values per object are in [`out/edges.txt`](out/edges.txt). This fit is looser than
  in the workshop (4 px), since the chairs are a generic model, the leaves and the guessed rows are modelled instead
  of traced, and the pods and the pendants rest on assumptions.
- Daylight comes through the window openings (an area light in each), and the pendants light the desks (an area light
  under each). The light level was calibrated on five matt patches, and on the final render they agree within 1.2
  stops (two white walls -0.64 and +0.78, the floor +0.90, a desk top -1.17 and the big column -0.05).
- The edge distances of the chairs are given in the last column of the chair table, from
  [`out/edges.txt`](out/edges.txt). The median is 5.7 px for chairs 5, 6, 7 and 13, 6.8 px for chair 11, 8.0 to 8.9 px for
  chairs 8, 9, 12 and 14, and 11 to 12 px for chairs 1 to 4, 15 and 17. Chair 10 has 25 px or more, since it is a far chair with few
  edge pixels and 25 px is the cap of the score, while chair 16 is too small to be scored.
- The consistency check ([`out/check.txt`](out/check.txt)) found no penetrations, nothing floating and nothing
  unsupported. The room shell, the floor boards and the ceiling (laid edge to edge by construction) are left out of
  the sampling, since they would otherwise take tens of millions of samples. The 17 windows, the 21 pendants, the 3
  ducts, the 3 sprinkler pipes, the 2 cable trays and the exit sign are left out as well. The 11 columns and the
  sprinkler riser are exempted from the support test, and `check.txt` lists every one of them.

## What is not right yet

- The rows at the back are thinner than in the photo, since only desks implied by an outlined monitor were added (six,
  marked guessed) and the far chairs are one per implied monitor.
- The place of the back wall was guessed at 1.8 m behind the last column, since its foot is hidden. The following
  were guessed as well: the left wall, the hanging height of the lights (3.0 m), the axis of the ducts (3.65 m), the
  board lengths and the window sills (900 mm).
- The pods are full rings by assumption, and only their front arcs are seen in the photo.
- The plants are of the right kind and size; however, their leaves are modelled. Hence, the leaves of the Monstera
  (heart-shaped, with slanted slits and a row of holes on each side of the midrib) are flat and fewer than those of
  the real plant, and the palms are tidier. In the earlier versions, the split leaves were never valid solids, since
  the slits folded back along the edge, and the plants silently got whole leaves; however, the plants now have their
  slits and holes.
- The chairs are one generic task chair at the measured size (backrest top 991 mm), and they do not follow the curves
  of the real model. On the chair-fit sheet, the five-star bases of chairs 1 to 7 sit on their casters. However, the
  backrests of chairs 3, 4 and 6 still lie 20 to 40 px to one side, because the real backrest is curved and narrows at
  the top. The backrest top of chair 14 misses by 153 px, since its outline joins a second chair. Chairs 8, 10, 16 and
  17 are mostly hidden behind desks and monitors, and no candidate place gave the size of the outline. Hence, the
  first estimate (backrest top edge, lowest point or one caster) is kept, and these chairs are the least certain.
  Chairs 9, 11, 12 and 13 take their place from the top of the outline, since the lowest point there lies on a desk
  edge, and they lie 0.4 to 4.8 m from their lowest-point estimate.
- The desk tops and the walls take typical colors, and the right-hand wall with its windows (seen at the right edge of
  the photo) is not modelled.

## Run it

```
python examples/open-office/measure.py          # the photo -> measurements.json (vanishing points, camera, scale)
python examples/open-office/build.py            # the model -> STEP, GLB, evidence, check, drawings
python examples/open-office/render.py --calibrate   # fit the light level (then set GAIN in render.py)
python examples/open-office/render.py --final --hero
```
