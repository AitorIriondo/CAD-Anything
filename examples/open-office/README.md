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

- **110 objects, 2,881 parts**, all CadQuery solids in millimetres:
  - the floor as 1,484 separate pine boards, 98 mm wide (measured from the photo's seams), with staggered
    end joints and their own colour each;
  - three round pod desks (ring tops with their green sled legs where the legs are seen), and straight desks with
    chairs where monitors stand but no desk top or chair was outlined (marked "guessed": implied by the monitors);
  - 23 task chairs (17 placed and turned to fit their outlines, 6 implied by monitors), 17 monitors on their stands;
  - five plants: two Monstera with split, holed leaves on stalks and three palms with fronds of narrow leaflets,
    as tall and as wide as their outlines, in pots turned from the photo where the pots are seen;
  - 17 steel windows in the back wall (10 from their outlines, 7 repeating them where the wall goes on), each an
    opening with glazing bars and the sky behind as a light; the mobile whiteboard;
  - the timber columns, the beams, the joists and the boarded deck of the ceiling, the round ducts, 21 pendants.
- People are left out of the model.
- `out/open-office.step` (named, coloured parts) and `out/open-office.glb`. Run `build.py` to make them (the STEP
  file is 170 MB: every floor board and leaf is a solid).
- [Drawings](out/drawings/) of a pod desk, a chair and a monitor.
- [`out/evidence.md`](out/evidence.md) says how each object is known; [`out/check.txt`](out/check.txt): nothing
  floats, nothing cuts into anything (leaves resting on a desk top are listed as an allowed contact).

## How it was measured

1. **No grid, but two families of straight lines at right angles.** The floor boards and the ceiling joists run
   one way, the big ceiling beams the other. Sequential RANSAC on 2,874 line segments
   ([`tools/vps.py`](tools/vps.py)) finds their vanishing points at (13516, 2298) and (630, 2064), and the
   verticals' at (7696, -307931).
2. **The camera.** The two horizontal vanishing points at a right angle give **f = 5364 px** (a 27.6 mm lens on full
   frame). The photo's verticals were straightened in editing, so the principal point is not at the image centre:
   fitting its row to all three vanishing points puts it at **row 2040** (the centre is 2336). Heading 28.2°,
   pitch 0.8°, roll -1.0°. Kept out as a check: the model's verticals point 1.5° from the measured vanishing point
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
7. **From outline to parametric solid** ([`office_lib.py`](office_lib.py), [`tools/fitpose.py`](tools/fitpose.py)):
   - a pod desk: the front edge of its top, back-projected onto the 740 mm plane, is fitted with a circle (radii
     1475, 1846 and 1526 mm; rms 10, 12 and 67 mm); the ring is a typical 750 mm deep; a column that stands in the
     ring passes through a cut-out;
   - a chair: first placed from its lowest caster, then its place and turn are fitted to its outline by projecting
     the chair model with the solved camera and maximising the overlap;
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

## How well the model fits the photo

- **Edges.** The model's edges, drawn from the solved camera ([`out/overlay.jpg`](out/overlay.jpg)), lie a median
  **12 px** from edges in the photo (full resolution, 7008 × 4672); 41 % lie within 8 px (42 % without the room
  shell and the ceiling). Per object in [`out/edges.txt`](out/edges.txt). This is looser than the workshop (4 px):
  the chairs are a generic model, the leaves and the guessed rows are modelled, not traced, and pods and pendants
  rest on assumptions.
- **Light.** Daylight comes through the window openings (an area light in each) and the pendants light the desks
  (an area light under each). The level was calibrated on five matt patches: on the final render they agree within
  1.1 stops (two white walls -0.66 and +0.78, the floor +0.98, a desk top -1.07, the big column 0.0).
- **Consistency** ([`out/check.txt`](out/check.txt)): no penetrations, nothing floating, nothing unsupported. The
  room shell, the floor boards and the ceiling (laid edge to edge by construction) are left out of the sampling,
  which would otherwise take tens of millions of samples.

## What is not right yet

- The rows at the back are thinner than in the photo: only desks implied by an outlined monitor were added (six,
  marked guessed), and the far chairs are one per implied monitor.
- Guessed: the back wall's place (1.8 m behind the last column: its foot is hidden), the left wall, the lights'
  hanging height (3.0 m), the ducts' axis (3.65 m), the board lengths and the window sills (900 mm).
- Pods are full rings by assumption; only their front arcs are seen.
- Plants are the right kind and size, but their leaves are modelled: the Monstera's leaves are flatter and fewer
  than the real plant's, the palms are tidier.
- The chairs are one generic task chair at the measured size (backrest top 991 mm), not the real model's curves.
- Desk tops and walls take typical colours; the right-hand wall with its windows (seen at the photo's right edge)
  is not modelled.

## Run it

```
python examples/open-office/measure.py          # the photo -> measurements.json (vanishing points, camera, scale)
python examples/open-office/build.py            # the model -> STEP, GLB, evidence, check, drawings
python examples/open-office/render.py --calibrate   # fit the light level (then set GAIN in render.py)
python examples/open-office/render.py --final --hero
```
