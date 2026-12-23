# CAD-Anything v0.1.0

This is the first release of CAD-Anything, which is an agent skill and a Python package that takes a photo, a video, a
2D drawing or a text description and returns CAD solids in millimetres (STEP and GLB). Renders and dimensioned
drawings are made from the same model, and every size is obtained from objects of known size, from a stated dimension
or from a published figure. Some of the objects of known size are held back as checks, and every part states whether
it was measured, stated, estimated, typical or guessed.

## Highlights

### Open office from one photo ([`examples/open-office`](../examples/open-office/))

- The camera was obtained from three vanishing points, with f = 5364 px (i.e. a 27.6 mm lens on full frame) and the
  principal point at row 2040, since the photo had been straightened.
- The scale was obtained from the desk tops, which gives a camera height of 1402 mm ± 2.9 %.
- As hold-out checks, the desks further back come out at 717 and 748 mm, a monitor comes out 558 mm wide and the
  columns come out 283 and 284 mm wide.
- The model has 118 objects and 3,119 parts, which include the floor as 1,484 separate boards.
- The chairs are placed from their casters and turned from their backrests, and the median overlap of chair and photo
  outline is 0.55 for all chairs and 0.67 for the eight chairs with a five-star fit.

### Tiny house from a video ([`examples/tiny-house`](../examples/tiny-house/))

- Structure from motion solves all 86 of 86 frames of a clip of 8.6 s, with 6,855 points and a mean reprojection error
  of 0.74 px.
- The scale was obtained from the counter, the plates and the glasses (28.77 mm per unit ± 3.2 %), and the interior
  width, which was kept out as a check, comes out at 2413 mm, inside the range of a house on a road trailer.
- The model has 44 objects and 357 parts, and its edges lie a median of 5.0 to 8.9 px from the edges of three frames,
  each seen from its own solved camera.

### Side bearing from a 2D drawing ([`examples/from-drawing`](../examples/from-drawing/))

- The source is a public-domain shop drawing (Windoes, *Shop sketching*, 1919, plate S8), which was read view by view.
- The scale of 74.17 px per inch was fitted over 20 written dimensions.
- The model matches every written dimension within 0.005 mm, and its outlines lie a median of 0.48 mm from the drawn
  lines on the scan.
- Where the drawn and the written sizes disagree (the bosses), the written size is used and the difference is
  reported.
- The part was redrawn from the CAD model as a CAD drawing on an A3 sheet at 1:2, in millimetres, in third-angle
  projection and with the line types of ISO 128.

### Parking lot from a text brief ([`examples/parking-lot`](../examples/parking-lot/))

- The brief consists of fourteen numbered statements, which become 37 parameters, i.e. 26 stated, 4 typical and 7
  guessed.
- The car that the brief names, a 2009 Citroën C4 five-door, was built from 218 closed solids on design lines that were
  taken from a published blueprint and from photos on Wikimedia Commons.
- In the side view, the model lies a mean of 3.4 mm from the roof line and 1.3 mm from the sill line of the blueprint.
- The car is drawn at 1:25 in the drawing set PL-002 of four sheets, and a video of 19.3 s shows the car reversing
  into bay 3 along a path that a car can drive.

## Also in this release

- Drawings are made by `drawing` for parts and by `gadrawing` for large curved assemblies, and both follow ISO
  conventions, so that no annotation runs over another and no size is given twice.
- Blender renders and animations are included, with colors corrected for the light of the source.
- The command `cadanything-doctor` reports what is installed and what is missing.
- The evals contain one case per source type, and each case is graded by the checks of the package itself.
- Two secondary examples, a living room and a workshop, are included with their limits stated.

## Install

The plugin is installed in Claude Code with the following two commands:

```
/plugin marketplace add AitorIriondo/CAD-Anything
/plugin install cad-anything@cad-anything
```

The Python package is installed with Python 3.11 or 3.12 by using the following commands:

```bash
pip install "cad-anything[all] @ git+https://github.com/AitorIriondo/CAD-Anything"
cadanything-doctor
```

Blender (for renders) and SAM 3 (for outlines from text prompts) are optional and are installed separately, and
`cadanything-doctor` states how to install them.

## Known limits

- In the open office, the back rows are thinner than in the photo, the places of the back and left walls are guessed,
  and the pods are full rings by assumption.
- In the tiny house, the eave and ridge heights, the rafters and the wall behind the camera are guessed.
- In the side bearing, the junction fillets and the taper of the rib are left out, because the drawing gives no size
  for them.
- In the workshop, the tools are rounded outlines instead of forged shapes, and hence they read flat from the side.
- The plugin evals cannot be run on Windows, since `claude plugin eval` refuses there any run that grants a shell, and
  these cases need one. Hence, the suite has to be run on Linux or macOS, or the same checks can be run on any system
  with `python evals/run_checks.py`.
- Structure from motion needs camera movement, since a camera on a tripod gives no depth.
