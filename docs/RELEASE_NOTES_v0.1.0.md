# CAD-Anything v0.1.0

The first release. CAD-Anything is an agent skill and a Python package. It takes a photo, a video, a 2D drawing or a text
description, and returns CAD solids in millimetres (STEP and GLB). Renders and dimensioned drawings are made from the same
model. Every size comes from objects of known size, a stated dimension or a published figure. Some of those objects
are held back as checks, and every part says whether it was measured, stated, estimated, typical or guessed.

## Highlights

### One photo: an open office ([`examples/open-office`](../examples/open-office/))

- The camera comes from three vanishing points: f = 5364 px (a 27.6 mm lens on full frame), with the principal point
  at row 2040 because the photo was straightened.
- The scale comes from the desk tops: the camera is 1402 mm ± 2.9 % high.
- Hold-out checks: desks further back at 717 and 748 mm, a monitor 558 mm wide, columns 283 and 284 mm wide.
- The model has 118 objects and 3,119 parts, including the floor as 1,484 separate boards.
- The chairs are placed from their casters and turned from their backrests. The median overlap of chair and photo
  outline is 0.55, and 0.67 for the eight chairs with a five-star fit.

### A video: a tiny house ([`examples/tiny-house`](../examples/tiny-house/))

- Structure from motion solves all 86 of 86 frames of an 8.6 s clip, with 6,855 points and a 0.74 px mean
  reprojection error.
- The scale comes from the counter, the plates and the glasses: 28.77 mm per unit ± 3.2 %. The interior width, kept
  out as a check, comes out 2413 mm, inside the range of a house on a road trailer.
- The model has 44 objects and 357 parts. Its edges lie a median 5.0 to 9.0 px from the edges of three frames, each
  seen from its own solved camera.

### A 2D drawing: a 1919 side bearing ([`examples/from-drawing`](../examples/from-drawing/))

- The source is a public-domain shop drawing (Windoes, *Shop Sketching*, 1919, plate S8), read view by view.
- The scale is 74.17 px per inch, fitted over 20 written dimensions.
- The model matches every written dimension within 0.005 mm. Its outlines lie a median 0.48 mm from the drawn
  lines on the scan.
- Where the drawn and written sizes disagree (the bosses), the written size is used and the difference is reported.
- The part is redrawn from the CAD model as a CAD drawing: A3, 1:2, millimetres, third angle, ISO 128 line types.

### A text brief: a parking lot ([`examples/parking-lot`](../examples/parking-lot/))

<!-- CAR -->

## Also in this release

- Drawings: `drawing` for parts and `gadrawing` for large curved assemblies. Both follow ISO conventions, so no
  annotation runs over another and no size is given twice.
- Blender renders and animations, with colours corrected for the light of the source.
- `cadanything-doctor` reports what is installed and what is missing.
- Evals: one case per source type, graded by the package's own checks.
- Two secondary examples, a living room and a workshop, with their limits stated.

## Install

In Claude Code:

```
/plugin marketplace add AitorIriondo/CAD-Anything
/plugin install cad-anything@cad-anything
```

For the Python package (Python 3.11 or 3.12):

```bash
pip install "cad-anything[all] @ git+https://github.com/AitorIriondo/CAD-Anything"
cadanything-doctor
```

Blender (for renders) and SAM 3 (for outlines from text prompts) are optional and installed separately.
`cadanything-doctor` says how.

## Known limits

- **Open office:** the back rows are thinner than in the photo. The places of the back and left walls are guessed,
  and the pods are full rings by assumption.
- **Tiny house:** the eave and ridge heights, the rafters and the wall behind the camera are guessed.
- **Side bearing:** the junction fillets and the taper of the rib are left out, because the drawing gives no size
  for them.
- **Workshop:** the tools are rounded outlines, not forged shapes, so they read flat from the side.
- **Plugin evals:** `claude plugin eval` refuses on Windows any run that grants a shell, and these cases need one.
  Run the suite on Linux or macOS, or run the same checks anywhere with `python evals/run_checks.py`.
- **Structure from motion** needs camera movement: a camera on a tripod gives no depth.
