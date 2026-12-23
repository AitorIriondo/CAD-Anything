---
name: cad-anything
description: Make real CAD (CadQuery solids, STEP, dimensioned drawings, renders, videos) of objects and whole scenes from a photo, several photos or a video, a 2D drawing, or a text description, at true scale, with every size traced to a measurement or a known size and checked against ground truth. Use it whenever someone wants a 3D/CAD model, a STEP file, a dimensioned drawing, a digital twin or a layout "from this photo/video/sketch/drawing/description", wants to know the real size of things in a picture, or wants a CAD scene rendered to look like its source, even if they never say "CAD" or "photogrammetry".
---

# CAD-Anything: sources to CAD, measured

Measure first, model second. A model drawn by eye looks fine on its own and is visibly wrong next to its source.
Every size comes from the source through a measurement, from a size the person or the text states, or from a known
size of an everyday object. The result is then checked against things that were kept out of the measuring.

The loop: **look → known sizes → camera (or brief) → measure → build from parametric parts → check → render from the
source's camera → compare → fix**. Repeat until what is left is small or cannot be settled from the source.

The package is `scripts/cadanything/` (`sys.path.insert(0, "<skill>/scripts")`, or `pip install -e <repo>`).
Every folder in the repository's `examples/` is a complete case that can be run again:
- `measure.py` turns the source into a measurements JSON;
- `build.py` turns the measurements into the model, the evidence, the check, STEP and drawings;
- `render.py` makes the renders, the overlay and the edge score.

Copy the flagship closest to your source and change it. Do not start from an empty file.

## Set up

Python 3.11 or 3.12 in a `.venv` in the person's project, never their system Python:

```
python -m venv .venv
.venv/bin/python -m pip install -r <skill>/requirements.txt   # cadquery, numpy, scipy, pillow, trimesh, matplotlib, opencv
```

On Windows use `.venv\Scripts\python`. These are optional, and each is detected when it is used:
- Blender 4.2+ for photo-real renders and videos (`render_blender.find_blender`);
- `pycolmap` for videos, structure from motion (extra `video`);
- SAM 3 in its own environment with a GPU, for object outlines from text prompts (`scripts/segment_sam3.py`).

Without Blender, `render_fast` still gives check images and overlays. Keep scratch work in a scratch folder and
outputs in `out/`.

## Route by source

Pick the route, then follow the shared steps below. Every route ends with the same deliverables:
- STEP and GLB;
- `evidence.md`, and a `check.txt` that is clean;
- drawings and renders;
- a README with real numbers only.

### One photo: copy `examples/open-office/`

Start with this copy, then edit the photo name and the marks, and keep the calls:

```
cp <skill>/../../examples/open-office/{measure,build,render}.py .        # PowerShell: Copy-Item with the three paths
```

Its `measure.py` runs `vps.find_vps`, then `vps.principal_row_and_focal` and `vps.camera_from_vps`, then
`knownsize.scale_from`. Keep that chain when you change it.

1. **Look.** Open the photo at full size once, then in crops:
   `imaging.ruler_crop(photo, (x0, y0, x1, y1), "scratch/c1.jpg", max_side=1100, marks={"corner": (x, y)})` draws
   rulers in full-image pixels. Keep `max_side` at 1100 and read many crops at once with
   `imaging.contact_sheet(files, "scratch/sheet.jpg", cols=4, width=360)`, so that the images stay within the
   context. List what sets the scale and what is never seen.
2. **Camera from the photo itself.** Run `vps.find_vps(gray, n=6)` first (sequential RANSAC on LSD segments). Take
   two perpendicular horizontal families and the verticals, then `principal_row_and_focal` and `camera_from_vps`.
   - Compare that focal length with the EXIF one (`camera.focal_from_exif(photo)`). When they differ by more than
     2 %, fit the lens distortion with `vps.k1_from_lines(gray)`, undistort the segments and marks with
     `vps.undistort_points`, and solve again before trusting either. Phone main cameras have measurable barrel
     distortion.
   - If the photo was straightened in editing, fit the principal point too.
   - A regular grid in the photo (tiles, pegboard, ceiling grid) is a better ruler. Index its dots with
     `grid.detect_dots` and `grid.fit_grid`, then fit one camera to all of them (`Camera.fit`).
3. **Scale.** Take it from several known sizes and keep at least two out (`knownsize.scale_from`). A joint solve of
   camera, room and objects is allowed, but its references go in as `knownsize.Ref` and through `scale_from`, and
   its hold-outs through `scale_from` or `knownsize.check_holdouts({key: mm}, rel_sigma=...)`. Both give the
   standard pass or fail and the scale table.
4. **Outlines.** Use SAM 3 text prompts (optional) or hand marks in `measure.py`.
5. **Place each object.** Start from where it meets a known plane: feet on the floor, the glides of desk legs, the
   casters of a chair, things on a table top. Then refine its place, turn and size by how well its projected model
   overlaps its outline (see `cadanything.fit`).
6. **Colour.** Pick three to five neutral patches (a white baseboard, a white outlet plate, a grey wall) as
   boxes in photo pixels, build `pal = colour.Palette(photo_rgb, neutral=[(x0, y0, x1, y1), ...])`, and take each
   part's colour from `pal.of(mask)`. Never tune RGB values by hand.
7. **Build and compare.** Build parametric objects (`library.*`) and run the check. Render from the solved camera
   and calibrate the light on matt patches. Score the edges (`overlay.edge_agreement`) and fix the worst objects
   first.

Must pass: the hold-outs, a clean `check`, and an edge score reported per object.

### Several photos or a video: copy `examples/tiny-house/`

1. **Structure from motion.** Take frames (`imaging.frames`, every 2nd to 4th frame) and solve them with `pycolmap`,
   one shared camera (see `cadanything.sfm` and the example's `reconstruct.py`). Report the frames solved, the
   points and the reprojection error.
2. **Up, axes and floor.** Up comes from level surfaces (table and counter tops fitted to their points), the axes from
   the biggest wall, and the floor from the points on it.
3. **Objects from outlines.** Outline objects in a few frames. The 3D points that are the nearest thing inside an
   outline belong to it (a z-buffer of the points). Group the points of one kind into objects by distance. That gives
   each object's place and extent.
4. **Scale.** Measure known sizes on the objects' own points (a plate from its ellipse and depth). Keep one out.
5. **Build and compare.** Build, then render from several of the video's own cameras and compare each frame.

Must pass: the hold-outs, an edge score on at least three frames, and a clean `check`. A camera that only rotates,
or that moves straight at the scene, gives little parallax. Say so and measure less.

### A 2D drawing: copy `examples/from-drawing/`

1. **Read the drawing**: the views, the projection method (the first or third angle symbol), the scale, the title
   block, the dimensions and the notes.
2. **Mark the evidence.**
   - Every dimension written on the drawing is `stated`.
   - A size read off the paper with the drawing's scale is `measured`. Check that scale against two written
     dimensions.
   - Anything not drawn is `typical` or `guessed`.
3. **Build the solid from the views** (profiles extruded, revolved or lofted). Check each written dimension against
   the model's mesh (`gadrawing.mesh_extent` or a section).
4. **Redraw and compare.** Redraw the model in the same views (`drawing.draw` or `gadrawing`) and compare it with
   the source drawing.

Must pass: every written dimension reproduced within its tolerance, and nothing in the model that contradicts a view.

### A text description: copy `examples/parking-lot/`

1. **Number the brief.** Write it as numbered statements in `description.md`, or keep the person's text and number
   it.
2. **Encode each statement as a parameter.** Its evidence is one of three:
   - `stated`, with the statement number;
   - `typical`, with a catalogue entry, its range and its source;
   - `guessed`.

   Check every stated size against the catalogue and report the ones outside its range. Write the table to
   `out/brief.md`.
3. **Named real products.** Search the web for the product before modelling it (see *References from the web*):
   published dimensions, plus pictures from several sides that show its design lines. Cite the URLs in the README.
   Model only the features a source shows or describes, and never badges, logos or lettering.
4. **Consequences.** Compute what the text did not state (clearances, diameters from tyre codes, door space) and
   report it.
5. **Build and deliver.** Build, check, render (a sun and a sky) and draw. Animate if the brief describes motion
   (`render_animation`).

Must pass: a complete `brief.md`, a clean `check`, and every stated number reproduced in the model.

## Shared steps

### References from the web

Any route can name, show or imply a real product: a car model in a brief, a chair brand in a photo, a standard part
on a drawing. When it does, look it up before modelling, as a designer would:

1. **Search** for published dimensions (maker's data sheets, catalogues) and for pictures from several sides:
   orthographic outlines or blueprints, press photos (side, front, rear, three-quarter, top) and open-licence photos.
2. **Keep the pictures out of the repository.** Save them in a scratch folder, use them to measure and to understand
   the shape, and list each one with its URL under "References used for the shape" in the README. Publish only
   pictures whose licence allows it, and credit their authors in the file name.
3. **Turn them into design lines.** Scale each view by a published dimension (the wheelbase, the overall height)
   and check it against a second one. Write the lines as numeric curves with their source: silhouette, belt and
   shoulder lines, plan outline, lamp and opening shapes, shut lines.
4. **Overlay the model on the references** in the same views, and report the deviation per line in mm before
   rendering anything.
5. **Build solids.** Keep the shape simple and crisp: a few well-placed surfaces that follow the lines beat many fitted
   ones. Every part must be a closed, valid solid, panels split at their real gaps, glass and lamps seated in
   pockets. Never use free surfaces or patches laid over another surface.

### Known sizes and hold-outs

Scale never comes from one guess. `knownsize.scale_from(refs, catalogue)` combines references of three kinds:
- standards (tight): A4, bank cards, EUR pallets, ISO containers, number plates, ceiling grids, tyre codes;
- typical sizes (loose, in `data/known_sizes.json`): doors, desk and worktop heights, chair seats, plates, glasses,
  tiles, boards, parking bays. Add entries with a source, and never tighten a range to make a fit look better;
- stated sizes: `Ref(key, measured, label, value=...)`.

How they combine:
- each reference gives a scale with an uncertainty, and the scales are combined on a log scale;
- a reference more than 3 sigma off is an outlier, usually a misidentified object;
- **hold-outs** (`holdout=True`) never set the scale, and they must pass afterwards. Always keep one or two out.

When a scale reference is a named product with close variants (a 15 or 16 in laptop, a 24 or 27 in monitor, a
standard or midsize wall plate), solve once per variant and keep the one the hold-outs prefer. Report the others.

Report the scale with its error, what set it and what checked it.

### Camera and measurement

`camera.Camera(pos, R, f, w, h, cx, cy)` is a pinhole camera in mm; `Camera.look(pos, heading, pitch, f, w, h, roll)`
builds one from angles. Turn marks into points:
- `ground_point(u, v, z)` on a level plane;
- `plane_point(u, v, point, normal)` on any plane;
- `height_at(...)` along a vertical edge.

`Camera.fit` refines a camera on known points and reports the reprojection error. Write every mark into `measure.py`
with a comment that says what it is, and write the results to `measurements.json`.

### Masks (optional, SAM 3)

Run `scripts/segment_sam3.py photo.jpg outlines.json "office chair" "monitor" ... --sam3-repo <path> --checkpoint
<sam3.pt>` (or set `SAM3_REPO` and `SAM3_CHECKPOINT`).
- Give specific words first and general ones last.
- Run large photos at half size, because full-size masks fill the GPU.
- Merge duplicates (a detection mostly inside one already kept).
- Keep the JSON in the example's `data/`, so the build does not need SAM 3.

Masks become solids through `frommask`:
- `rounded_extrusion` for flat things on a wall or board, with holes only where the background shows through;
- `lathe_standing` or `lathe_at_depth` for round things;
- `box_standing` for boxes;
- `bands` for the colour bands of turned things.

### Build

One `build.py` rebuilds everything from the measurements, from scratch:
- **The model.** `model.Model`, then `Model.add(label, shape, material)` and
  `Model.extend(prefix, parts, x, y, z, yaw_deg)`. Units are mm, z is up and the floor is at z = 0. Labels read
  `"Object | part"`.
- **Parametric parts.** Use a builder before writing one from `shapes`. Each returns `[(label, shape, material)]`
  for `Model.extend`. The list below comes from the code:
  - `library.furniture`: sideboard, side_table_cube, round_mirror, planter_shelf, table_lamp, floor_lamp_two_domes,
    wine_glass, cocktail_shaker, round_tray, ovoid_vase, knot_sculpture, u_sculpture, pretzel, pouf_ribbed, channel,
    barrel_armchair, throw_pillow;
  - `library.interior`: plank_wall, floor_boards, window_frame, gable_window, kitchen_run, wall_cabinets,
    undermount_sink, gooseneck_faucet, x_back_chair, peninsula, placemat, plate, bowl, candle, floating_shelf,
    tripod_floor_lamp, picture_frame;
  - `library.office`: office_chair, monitor, ring_desk, sit_stand_desk, linear_pendant, drum_pendant, spiral_duct,
    steel_window, mobile_whiteboard, random_boards;
  - `library.plants`: blade, place_leaf, potted, metal_pot, cylinder_pot, plume, pampas_bunch, string_of_pearls,
    leaf_at, midrib, traced_plant, plume_at, plume_fibres, pot_with_leaves, monstera_leaf, monstera, palm, planter;
  - the car builder is still in `examples/parking-lot/`; `shapes` for the rest.
- **Evidence on every object**: `Model.evidence(obj, status, basis, error_mm)`, with status `measured`, `stated`,
  `estimated`, `typical` or `guessed`. `measured` means a measurement placed it, not that it looks right.
- **Many similar solids**: `parallel.pmap(func, items, workers=None, timeout=60, cache_dir=...)` uses all cores,
  with a time limit for each item and a cache on disk. `func` must live in a module, not in a script.

### Check

- `check.check(model, skip=..., allow=[...], wall_mounted=...)` reports penetrations, floating parts and
  unsupported parts, and lists what it skipped, allowed and exempted.
  - Fix every real finding.
  - List intended overlaps (a plant in its soil) in `allow`.
  - Leave parts that are laid edge to edge by construction (floor boards, a room shell) out with `skip`, because
    they exhaust memory.
  - Exempt from the support test (`wall_mounted`) only objects that hang from a wall or from the underside of a top.
    List every skipped and exempted object in the README.
- `overlay.overlay(model, cam, photo)` and `overlay.edge_agreement(...)` give the median edge distance per object.
- The hold-outs pass.

### Render

`render_blender.render(model, out, camera=..., lights=[...], world=..., floor=...)` renders with Cycles through
Blender's Python API. Pass a `Camera` for the source's view, or `{"az", "el", "lens", "target_mm"}` for a new one.
Lights are `render_blender.Light.area`, `.point` and `.sun`.
- **Light level.** Calibrate it on matt patches (`overlay.exposure_offset`), and use `view_transform="Standard"`
  for photo matching. Light from the real sources.
- **Compare images.** Use `overlay.side_by_side`.
- **Colour: one clean material per part.** Never paste photo pixels on the model, because the light is counted twice
  and print and logos come along. A screen is one emissive colour (`materials.define(name, "screen", rgb,
  strength=...)`), and a poster one or two plain colours. Draw no content on them.
  - `colour.Palette(photo, neutral=[boxes on grey things], field=light_field)` removes the light's cast and strength.
  - `pal.of(mask)` gives a part's albedo, and `pal.light_rgb()` gives the colour of the lamps.
  - Set the exposure from a known white, so that white china comes out white.
- **Large smooth parts** (over 1.5 m) are meshed finer and shaded with the CAD surface normals; `tol` and `ang`
  change the mesh.

### Drawings

- **Parts and furniture** (a desk, a chair, a bracket): use `drawing.draw(model.object_model(name), out.pdf, title,
  number, date=DATE)`. It gives an A3 sheet in first angle, with hidden edges dashed, running dimensions from a
  datum, diameter callouts outside the views, and a parts list with an evidence column.
- **Large curved assemblies** (a car, a machine, a room) use `gadrawing`:
  1. Start with `ds = gadrawing.DrawingSet(title, number, scale, date=DATE)`, then `sh = ds.sheet(title)`.
  2. Place every view of the sheet first: `v = sh.view(title, shape, "left_side" | "front" | "rear" | "top",
     at=(x, y), hidden=True)`. Its views have no hidden lines unless `hidden=True` is given.
  3. Then annotate: `v.dim(p1, p2, side, label)`, `v.centreline`, `v.cross`, `v.ground`, `v.callout`.
  4. Add sections with `section_polygons`, and `sh.table`, `sh.notes` and `sh.scale_bar`.
  5. `ds.save(pdf)` writes every sheet, and a PNG of each.
- **Rules** (ISO 128, 129, 5457 and 7200):
  - hidden edges dashed (ISO 128 type 02) in every view where parts sit behind others;
  - no text, arrow or extension line over another annotation or a view, and a leader is short and never crosses a
    view;
  - no double dimensions: a running dimension does not repeat the overall size;
  - sizes come from the mesh, never from loose B-spline boxes;
  - dimensions stay inside the frame;
  - one standard scale per view, and it is stated;
  - the projection symbol and the title block are complete.

  Give the title-block date as a `DATE` constant of the example (or set `SOURCE_DATE_EPOCH`), so that a rebuild
  writes the same files. Look at every sheet before you deliver it.

### Animation

`render_blender.render_animation(model, out.mp4, tracks={label_prefix: [4x4 per frame]}, camera_path=[...], fps=24)`
renders in one Blender run and then encodes H.264 (imageio-ffmpeg).
- The longest matching label prefix wins, so wheels can roll and steer inside a moving car.
- Plan the motion with a model of the thing (a bicycle model for a car), not by hand.

### Deliver

Show results while you work (renders, overlays, drawings), not only at the end. Then deliver:
- STEP, GLB, drawings and renders;
- `evidence.md`, `check.txt` and the scale table;
- a README with real numbers only, including what is still wrong. Compute and print every number, and never invent
  one. An edge score at the cap of `edge_agreement` is written ">= 25 (cap)" (`overlay.px_text`), never as a measured
  value;
- in the README, the objects that `check` skipped or exempted, with the reason for each.

## Pitfalls we hit

- **Booleans on large lofts can return wrong results that are marked valid.** A cut can grow the body, or an
  intersection can return the tool. Build curved bodies from surfaces that share edges, and add the details as thin
  patches. Check the volume and extents after every boolean.
- **Coarse tessellation crumples smooth lofts in renders.** Big parts need a fine mesh and true normals, which is
  automatic over 1.5 m.
- **Splitting an outline by colour turns print into geometry.** Keep a second colour region only if it is a fifth of
  the object, in at most three pieces. Drop pictures printed on a card (an outline mostly inside a card's).
- **Photo pixels on the model count the light twice** and look like camouflage. Use one colour per part instead.
- **The light's cast must be measured** on things that are grey or white in reality, never guessed.
- **Spline lofts overshoot.** Loft polygon sections (ruled) for rounded edges, and check the extents on the mesh.
- **An outline orientation with the wrong sign** moved every rounding outward. Test new geometry on a synthetic case
  with a known answer.
- **Dimension tiers must stay in the frame**, and views must be placed before their annotations.
- **`check()` on dense floors** (thousands of boards) runs out of memory. Skip the structural parts.
- **SfM needs parallax.** A vertical sweep of the camera gives it on horizontal edges.
- **Roll and a panel's own rotation trade against each other** when a grid is fitted. Set roll from vertical edges.
- **Full-size SAM 3 masks fill the GPU** on large photos. Run at half size, or keep bool masks on the CPU.
- **Matching objects by their outline needs depth.** Get it from a z-buffer of 3D points, or from the depth where the
  object touches a known plane.

## Respect

- Credit every source: the author's name goes into the source file's name and into `CREDITS.md`.
- No logos, badges or lettering on modelled products, and blank number plates. Reduce print to plain colour.
- Leave people out of every model.
- Model real products only from published data, and only as far as the sources describe them. Say so.
- Tell the person what was measured, what was assumed, and what is still wrong.
