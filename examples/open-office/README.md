# Open office, from one photo

![Photo and CAD model rendered from the solved camera](out/compare.jpg)

*Left: the photo. Right: the CAD model, rendered in Blender from the camera that was solved from the photo.*

| | |
|---|---|
| ![](out/hero_aisle.jpg) | ![](out/hero_top.jpg) |

*Views the photo never had: every chair, desk, monitor, column and planter is a separate parametric solid.*

**Source:** [`source/open-office_photo-by-tiago-ib-machado_Unsplash-IyBA92qZ3_A.jpg`](source/), photo by
**tiago-ib-machado** on Unsplash (photo id `IyBA92qZ3_A`, from the original file name), under the Unsplash License.
The page address was not checked; the id is as it came with the file.

## What came out

- **118 objects, 3,119 parts**, all CadQuery solids in millimetres:
  - the floor as 1,484 separate pine boards, 98 mm wide (measured from the photo's seams), with staggered
    end joints and their own colour each;
  - three round pod desks (ring tops with their green sled legs where the legs are seen), and straight desks with
    chairs where monitors stand but no desk top or chair was outlined (marked "guessed": implied by the monitors);
  - 23 task chairs (17 placed and turned to fit their outlines, 6 implied by monitors), 16 monitors on their stands;
  - six plants: two Monstera with split, holed leaves on stalks, three palms with fronds of narrow leaflets and a
    bird of paradise,
    as tall and as wide as their outlines, in pots turned from the photo where the pots are seen;
  - 17 steel windows in the back wall (10 from their outlines, 7 repeating them where the wall goes on), each an
    opening with glazing bars and the sky behind as a light; the mobile whiteboard;
  - the timber columns, the beams, the joists and the boarded deck of the ceiling, the round ducts with hangers,
    21 pendants, a second whiteboard, the exit sign (no text), the red sprinkler riser, three sprinkler runs with
    heads and two cable trays.
- People are left out of the model.
- `out/open-office.step` (named, coloured parts) and `out/open-office.glb`. Run `build.py` to make them (the STEP
  file is 218 MB: every floor board and leaf is a solid).
- [Drawings](out/drawings/) of a pod desk, a chair and a monitor.
- [`out/evidence.md`](out/evidence.md) says how each object is known; [`out/check.txt`](out/check.txt): nothing
  floats, nothing cuts into anything (leaves resting on a desk top are listed as an allowed contact).

## How it was measured

1. **No grid, but two families of straight lines at right angles.** The floor boards and the ceiling joists run
   one way, the big ceiling beams the other. Sequential RANSAC on 2,876 line segments
   ([`cadanything.vps`](../../skills/cad-anything/scripts/cadanything/vps.py), CLI [`tools/vps.py`](tools/vps.py)) finds their vanishing points at (13516, 2298) and (630, 2064), and the
   verticals' at (7696, -307931).
2. **The camera.** The two horizontal vanishing points at a right angle give **f = 5364 px** (a 27.6 mm lens on full
   frame). The photo's verticals were straightened in editing, so the principal point is not at the image centre:
   fitting its row to all three vanishing points puts it at **row 2040** (the centre is 2336). Heading 28.2°,
   pitch 0.8°, roll -1.0°. Kept out as a check: the model's verticals point 0.3° from the measured vanishing point
   of the columns.
3. **Lens distortion was looked for and is small**: the best radial term (k1 = -0.015) lets 2 % more segment length
   agree with three vanishing points than none at all, so the photo is used as it is
   ([`tools/distortion.py`](tools/distortion.py)).
4. **Scale from the desks.** With the camera at height 1, the two near desks' tops stand 0.521 and 0.534 camera
   heights above the glides of their legs; at a typical 740 mm (700 to 770) the **camera is 1402 mm ± 2.9 %** high.
5. **Checks kept out of the scale:**
   - two desks further back (same product) come out **717 mm and 748 mm** high: both pass;
   - the monitor at the left desk, whose stand foot is seen, comes out **558 mm wide**, a 24 inch class
     (532 to 560 mm). The class was chosen after a first look, so this check is weaker than it looks;
   - the **chairs**, all one model, come out the same height wherever they stand: the backrest tops of ten fully
     seen chairs are **991 mm ± 26 mm** (mean and spread). That number then set the chair model's height;
   - the two columns whose feet are seen are **283 and 284 mm** wide; the other columns are placed at the depth
     where 285 mm fits their width in the image. The beams' underside is **3910 mm** above the floor (the top of
     the column whose foot and top are both seen).
6. **Outlines from text prompts.** SAM 3 was asked for 36 words (357 detections) ("office chair", "computer monitor", "table top",
   "table leg", "wooden column", "lamp shade", "planter"...); the outlines are kept in
   [`data/sam3_outlines.json`](data/), so SAM 3 is not needed to rebuild. The photo is 7008 × 4672; prompts with many
   detections ran on a half-size copy (the full-size masks fill the 8 GB GPU), their outlines scaled back.
7. **From outline to parametric solid** ([`cadanything.library.office`](../../skills/cad-anything/scripts/cadanything/library/office.py), [`cadanything.fit`](../../skills/cad-anything/scripts/cadanything/fit.py)):
   - a pod desk: the lower edge of its top's 25 mm edge band, back-projected onto the 715 mm plane, is fitted with a
     circle (radii 1530, 1915 and 1584 mm; rms 10, 13 and 70 mm); the ring is a typical 750 mm deep; a column that stands in the
     ring passes through a cut-out;
   - a chair: placed from its five-star base and turned from its backrest (see "Chairs, one by one" below);
   - a monitor: the ray through the lower edge of its outline, at a typical 105 mm above the desk, gives its place;
     its width and height come from the outline at that depth;
   - a planter: turned from its outline where it stands on the floor; leaves are sampled over the plant's outline at
     the pot's depth. A plant whose pot is hidden gets a planter in the centre of the pod below it (the one pot that
     is seen stands in a pod's centre).
   - the floor: boards along the joists, 98 mm wide (the mean of four gaps between seams at the photo's bottom edge:
     96, 100, 110 and 85 mm); lengths 2.1 to 4.2 m and the joints are guessed;
   - plants: the species is read from the photo (Monstera, palm); height and spread come from the outline at the
     pot's depth; the leaves and fronds are modelled (cadanything-style parametric leaves), not traced;
   - windows: each outlined window on the back wall plane, then repeated at the seen spacing where the wall goes on
     (guessed), each an opening with steel glazing bars and a bright sky behind;
   - colours: one physically based material per part, the light's cast removed (cadanything.colour.Palette on the
     white walls and the whiteboard). The floor's honey pine and the pots come from the photo between the
     reflections; walls and desk tops are typical (white paint, matt slate linoleum), because no surface of one colour
     spans the room to divide out how strongly each place is lit.

## Chairs, one by one

Each chair is placed from its five-star base and turned from its backrest:

1. **Casters.** The lowest blobs of the chair's SAM 3 outline are its casters; the lowest pixel of each is a point on
   the floor.
2. **Base.** With three or more casters seen, the five-star base (casters on a 320 mm circle) is fitted to them,
   place and the star's own turn, by least squares on the image points (rms in the table). With fewer, the place comes
   from the backrest's top edge, or, where the bottom is hidden behind a desk, from the outline's lowest point or
   from its top taken as the backrest top (988 mm): each is refined and the one whose projected chair overlaps the
   outline best is kept.
3. **Seat turn.** The backrest's top centre lies 305 mm behind the base centre at 988 mm (the measured backrest top
   is 991 mm ± 26 mm): the seat is turned until it lands on the top of the outline (the error in the table); of the two
   solutions the one facing the desk is kept (the photo shows the chairs' backs).
4. **Refinement and clearance.** The overlap of the projected chair (a solid silhouette) with its outline is then
   maximised, counting as hidden only what an outlined thing nearer to the camera covers. The search is held near
   the chair's own estimate: within 150 mm and 30 deg of a five-star fit, within 400 mm and 60 deg otherwise. A fit
   is refused when the base centre stands in a column or the backrest inside a desk top's ring, and, for a chair
   without a base fit, when the whole projected chair is narrower than its outline or much wider (the wrong depth:
   a chair placed far too near scores well because most of it falls on desk tops that count as hidden). Last, a
   chair whose backrest would cut into a desk top is moved out radially in 10 mm steps until it clears (the table
   says how far). The chair's size is tried at 0.974, 0.987, 1, 1.013 and 1.026 (the spread of the measured
   backrest tops) and kept where the overlap is best.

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

The overlap (intersection over union of the projected chair with its outline) is between 0.11 and 0.80 after the fit,
median 0.55 (0.44 at the measured start), and 0.67 for the eight chairs with a five-star fit. These numbers are
about twice those of the first version of this page (median 0.33): that version filled the projected model's
triangles in one even-odd pass, so overlapping front and back faces cancelled and about 14,000 of 31,000 pixels of
each chair's silhouette were missing. Every overlap is now measured against the solid silhouette. The model
is one generic task chair, and the real chairs' thin, curved frames and mesh do not fill the same pixels. The
caster and backrest columns are the direct checks of place and turn; the chair-fit sheet
[`out/chair_fit.jpg`](out/chair_fit.jpg) draws each outline (yellow) over the projected model (magenta).

## What the photo shows, and what the model has

The photo was gone through region by region (six ruler crops). Counts in the photo are what can be told apart in it.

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

- **Edges.** The model's edges, drawn from the solved camera ([`out/overlay.jpg`](out/overlay.jpg)), lie a median
  **12 px** from edges in the photo (full resolution, 7008 × 4672); 42 % lie within 8 px (43 % without the room
  shell and the ceiling). Per object in [`out/edges.txt`](out/edges.txt). This is looser than the workshop (4 px):
  the chairs are a generic model, the leaves and the guessed rows are modelled, not traced, and pods and pendants
  rest on assumptions.
- **Light.** Daylight comes through the window openings (an area light in each) and the pendants light the desks
  (an area light under each). The level was calibrated on five matt patches: on the final render they agree within
  1.2 stops (two white walls -0.64 and +0.78, the floor +0.90, a desk top -1.17, the big column -0.05).
- **Chairs, per object** (the last column of the chair table, from [`out/edges.txt`](out/edges.txt)): median edge
  distance 5.7 px for chairs 5, 6, 7 and 13, 7 to 9 px for chairs 8, 9, 11, 12 and 14, 11 to 12 px for chairs 1 to
  4, 15 and 17, and 25 px or more for chair 10 (a far chair with few edge pixels; 25 px is the cap of the score).
  Chair 16 is too small to score.
- **Consistency** ([`out/check.txt`](out/check.txt)): no penetrations, nothing floating, nothing unsupported. The
  room shell, the floor boards and the ceiling (laid edge to edge by construction) are left out of the sampling,
  which would otherwise take tens of millions of samples. The 17 windows, the 21 pendants, the 3 ducts, the 3
  sprinkler pipes, the 2 cable trays and the exit sign are left out as well, and the 11 columns and the sprinkler
  riser are exempted from the support test. `check.txt` lists every one of them.

## What is not right yet

- The rows at the back are thinner than in the photo: only desks implied by an outlined monitor were added (six,
  marked guessed), and the far chairs are one per implied monitor.
- Guessed: the back wall's place (1.8 m behind the last column: its foot is hidden), the left wall, the lights'
  hanging height (3.0 m), the ducts' axis (3.65 m), the board lengths and the window sills (900 mm).
- Pods are full rings by assumption; only their front arcs are seen.
- Plants are the right kind and size, but their leaves are modelled: the Monstera's leaves (heart-shaped, with
  slanted slits and a row of holes on each side of the midrib) are flat and fewer than the real plant's, the palms
  are tidier. Until this round the split leaves were never valid solids (the slits folded back along the edge) and
  the plants silently got whole leaves; they now have their slits and holes.
- The chairs are one generic task chair at the measured size (backrest top 991 mm), not the real model's curves.
  On the chair-fit sheet the five-star bases of chairs 1 to 7 sit on their casters, while the backrests of chairs
  3, 4 and 6 still lie 20 to 40 px to one side: the real backrest is curved and narrows at the top. Chair 14's
  backrest top misses by 153 px (its outline joins a second chair). Chairs 8, 10, 16 and 17 are mostly hidden
  behind desks and monitors: no candidate place gave the outline's size, so the first estimate (backrest top edge,
  lowest point or one caster) is kept, and they are the least certain. Chairs 9, 11, 12 and 13 take the place from the outline's top
  (the lowest point there is a desk edge, not the floor), 0.4 to 4.8 m from their lowest-point estimate.
- Desk tops and walls take typical colours; the right-hand wall with its windows (seen at the photo's right edge)
  is not modelled.

## Run it

```
python examples/open-office/measure.py          # the photo -> measurements.json (vanishing points, camera, scale)
python examples/open-office/build.py            # the model -> STEP, GLB, evidence, check, drawings
python examples/open-office/render.py --calibrate   # fit the light level (then set GAIN in render.py)
python examples/open-office/render.py --final --hero
```
