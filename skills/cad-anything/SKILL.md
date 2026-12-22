---
name: cad-anything
description: Make real CAD (CadQuery solids, STEP, drawings) of objects and whole scenes from photos, videos, 2D drawings or a text description, at true scale, with every size traced to a measurement or a known size and checked against ground truth. Use it whenever someone wants a 3D/CAD model, a STEP file, a dimensioned drawing, a digital twin or a layout "from this photo/video/sketch/description", wants to know the real size of things in a picture, or wants a CAD scene rendered to look like a photo, even if they never say "CAD" or "photogrammetry".
---

# CAD-Anything: sources to CAD, measured

Measure first, model second. A model drawn by eye looks fine on its own and is visibly wrong next to its source. So
every size comes from the source through a measurement, or from a known size of an everyday object, and the result
is checked against things that were kept out of the measuring.

The loop: **look → find the known sizes → solve the camera → measure → build from parts → check → render from the
source's camera → compare → fix**, until what is left is small or cannot be settled from the source.

The package is in `scripts/cadanything/` (import it with `sys.path.insert(0, "<skill>/scripts")`). Worked example:
`examples/living-room/` in the repository (one photo to 27 objects, every step).

## Set up

Python 3.10+ in a `.venv` in the person's project (never their system Python):

```
python -m venv .venv
.venv/bin/python -m pip install -r <skill>/requirements.txt     # cadquery, numpy, scipy, pillow, trimesh, matplotlib, opencv
```

Windows: `.venv\Scripts\python`. Blender 4.2+ is optional (photo-real renders); without it, `render_fast` still
gives check images and overlays. Keep scratch work in a scratch folder.

## 1. Look

Open the source at full size and in crops (`imaging.ruler_crop` gives crops with rulers in full-image pixels).
Before marking anything, tell the person in a few sentences: what is in it, what will set the scale, what is never
seen (and will be guessed), and what the source cannot give. Then keep going; add a line when the camera is solved,
when the first comparison is ready, and when something changes the plan. **Show results as they come** (renders,
overlays, drawings): people want to judge the work while it happens.

## 2. Ground truth: known sizes

Scale never comes from one guess. Find several objects of known size in the source and let them vote
(`knownsize.scale_from`):

- standards (tight): A4, bank cards, EUR pallets, ISO containers, number plates, ceiling grids;
- typical sizes (loose): door leaves, desk and worktop heights, chair seats, sideboards, wine glasses, tiles,
  boards, parking bays, wheels (`data/known_sizes.json`; add entries with a source, never tighten a range to make
  a fit look better);
- sizes the person states, or the text gives (`Ref(..., value=...)`).

Each reference gives its own scale with an uncertainty; they are combined on a log scale, a reference that
disagrees by more than 3 sigma is reported as an outlier (usually a misidentified object), and **hold-out
references** (`holdout=True`) never set the scale but must agree afterwards. Always keep one or two out. Report the
scale with its error and say which objects set it and which checked it.

## 3. The camera (photos)

`camera.Camera` is a pinhole camera in mm. Read what the photo gives:

- a **horizon** from lines that recede on the floor, or from rows of equal boards or tiles (`v = v_h + A / (k + c)`);
- **vanishing points** of world-parallel lines (`vp_from_lines`; two perpendicular ones give f, pitch and roll:
  `calibrate_two_vps`; verticals give pitch and roll: `pitch_roll_from_verticals`);
- **focal length** from EXIF (`focal_from_exif`), or from shapes seen at an angle: a horizontal circle's ellipse
  has height / width = (v_centre - v_horizon) / f; a square top, a known depth;
- in a level, straight-on view, every frontal size is known in units of camera height H with no focal length:
  `size = pixels * H / (v_foot - v_horizon)`. Let the known sizes give H.

Then `Camera.look(...)`, and every mark becomes a point: `ground_point(u, v, z)` on a level plane,
`plane_point(u, v, point, normal)` on a wall or table, `height_at` for a vertical edge. `Camera.fit` refines a
camera on known model points and reports the reprojection error.

**A regular grid is the best ruler** (pegboard holes, tiles, a perforated sheet, a calibration board):
`grid.detect_dots` + `grid.fit_grid` index hundreds of points; fit one camera to all of them with each panel's
origin free (`Camera.fit`, or a joint least squares as in `examples/workshop/measure.py`). Fit each panel of a board on
its own (`grid.row_residuals` shows a seam as a jump). Roll and a panel's own rotation trade against each other:
set roll from vertical edges. The grid's pitch in mm still comes from known sizes.

**Many objects at once: masks.** For a cluttered scene, outline objects with a segmenter instead of by hand:
`scripts/segment_sam3.py photo.jpg outlines.json "pliers" "spray can" "tool" ...` (SAM 3, optional, its own
environment and GPU). Ask specific words first, then general ones; merge duplicates (a detection mostly inside one
already kept). Keep the JSON with the example, so the build does not need the segmenter. Then
`frommask.extrude_on_plane` (flat things on a wall or board), `frommask.lathe_standing` / `lathe_at_depth` (round
things standing or hanging) and `frommask.box_standing` turn each mask into a solid at its measured place. Where two
outlines overlap, put the smaller in front; a thing whose foot is hidden stands at the back of its top.

Write every mark into a `measure.py` with a comment saying what it is, and write the results to a JSON file.
Measure plants and soft things too: trace each visible leaf (base, tip, width) and place it at its plant's depth
(`library.plants.traced_plant`).

## 4. Build

One `build.py` that rebuilds the model from the measurements, from scratch, every time:

- `Model`, `Model.extend(name, parts, x, y, z, yaw_deg, evidence=...)`, millimetres, z up, floor at z = 0;
- parts from `library.furniture`, `library.plants` and `shapes` (rounded boxes, lathes, sweeps, cushions,
  capsule channels, leaves, plumes, pattern cuts in one boolean);
- materials named once (`materials.define`, colours sampled with `imaging.sample_rgb` from matt patches);
- **evidence on every object**: `measured`, `stated`, `estimated`, `typical` or `guessed`, with the basis and an
  error in mm. `measured` means a measurement placed it, not that it looks right.

## 5. Check

- `check.check(model)`: penetrations, floating and unsupported objects (things on a rug stand on the rug; a plant
  in its soil is an `allow`ed contact). Fix every real finding.
- `overlay.overlay(model, cam, photo)` draws the model's edges on the photo; `overlay.edge_agreement` gives the
  median distance of model edges to photo edges, per object. Look at the worst objects first.
- Hold-out references from step 2 must pass.

## 6. Render and compare

`render_blender.render(model, out, camera=cam, lights=[...])` renders through Blender's Python API (Cycles,
GPU when there is one) from the source's own camera; `overlay.side_by_side` puts photo and render together.
Calibrate the light level on matt patches (`overlay.exposure_offset`, the median stop difference) instead of by
eye; use the Standard view transform for photo matching. Light from the real sources (shadows show where they are).
Then list what still differs, fix one group of things per round, and say when a change made something worse.

**Colour: one clean material per part.** Do not paste photo pixels onto the model: the light is counted twice and
print and logos come along. Use `colour.Palette(photo, neutral=[boxes on grey things], field=light field)`; then
`pal.of(part_mask)` gives the part's albedo, and `pal.light_rgb()` gives the lamps' colour. Split a tool into parts
(steel head, plastic handle) with `frommask.colour_split`, but keep a second region only if it is a fifth of the thing
in at most three pieces: otherwise it is print. Turned things get colour bands (`frommask.bands`). Flat things get
rounded edges (`frommask.rounded_extrusion`); build many with `parallel.pmap` (all cores, a time limit, a cache).
