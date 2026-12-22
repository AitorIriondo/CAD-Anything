# CAD-Anything

**Give your coding agent a photo, a video, a drawing or a description. It measures what it can, scales the rest from
objects of known size, checks itself against what it held back, and builds real CAD: solids you can edit, STEP files,
dimensioned drawings and photo-real renders, with every size traced to its evidence.**

![A photo and the CAD model rendered from the camera solved from that photo](examples/living-room/out/compare.jpg)

<sub>Left: the photo (Spacejoy, Unsplash). Right: the CAD model built from it, rendered from the camera solved from the
same photo. 27 objects, 395 CadQuery solids, every one placed by a measurement; the model's edges lie a median 4 px from
the photo's edges at 4500 × 8000. [How it was made](examples/living-room/).</sub>

## What you get

| | |
|---|---|
| **Real CAD** | CadQuery / OpenCascade solids in millimetres, exported to STEP with named, coloured parts, and to GLB |
| **True scale** | from several objects of known size (doors, desks, sheets of paper, pallets, tiles, boards...), combined with an error, outliers flagged |
| **Ground truth checks** | known sizes kept out of the scaling must agree afterwards; the model's edges are scored against the photo's |
| **The evidence** | every object marked measured, stated, estimated, typical or guessed, with an error in mm |
| **Drawings** | A3 engineering drawings at one standard scale, with sections, details, parts list and evidence column |
| **Renders** | Blender (Cycles) from the source's own camera, light calibrated on the photo, and from any new viewpoint; videos of moving parts and cameras (`render_animation`) |
| **Consistency** | nothing floats, nothing cuts into anything (checked, not assumed) |

## Quick start

In Claude Code:

```
/plugin marketplace add AitorIriondo/CAD-Anything
/plugin install cad-anything@cad-anything
```

Then ask, for example:

> Make a CAD model of this room from living-room.jpg. The desk is 75 cm high. I want a STEP file and a drawing of the sideboard.

The agent installs the Python packages into a `.venv` in your project. You need Python 3.10+; Blender 4.2+ is
optional (photo-real renders). Other agents that read `SKILL.md` folders can use `skills/cad-anything` directly.

The package also works on its own: `pip install -e .`, then `import cadanything`.

## How it works

```mermaid
flowchart LR
    S[Photo / video / drawing / text] --> K[Known sizes]
    S --> C[Camera solve]
    K --> C
    C --> M[Measure: every mark to mm]
    M --> B[Build from parametric parts]
    B --> X[Check: overlaps, support, hold-outs]
    X --> R[Render from the source camera]
    R --> O[Overlay + edge score]
    O -. fix and repeat .-> B
    B --> D[STEP, GLB, drawings, evidence]
```

1. **Look**, and say what will set the scale and what was never seen.
2. **Known sizes.** Several everyday objects of known size each give a scale; they are combined with their
   uncertainties, outliers are reported, and some are held out to check the result.
3. **Camera.** Horizon from receding lines or rows of boards, vanishing points, focal length from circles and squares
   seen at an angle, EXIF when there is one.
4. **Measure.** Every mark becomes a point in millimetres: on the floor, on a table top, on a wall. Leaves are traced
   one by one.
5. **Build** from a library of parametric furniture, plants and shapes, every object tagged with its evidence.
6. **Check** for overlaps and floating objects, draw the model over the photo, score the edges, fix, repeat.
7. **Deliver** STEP, GLB, drawings, renders and the evidence table, and say what is still wrong.

## Examples

| example | source | what it shows |
|---|---|---|
| [living-room](examples/living-room/) | one photo | single-view metrology: horizon from floor boards, focal length from a circle and a square, scale from four typical sizes with two hold-out checks, traced plants, light calibrated on matt patches |
| [workshop](examples/workshop/) | one photo | a pegboard as the ruler: 778 holes fit the camera to 1.7 px, A4 and a 50-tooth chainring give the 32 mm hole pitch, the TV comes out 50.1 in; 176 objects outlined by SAM 3 text prompts and turned into solids with rounded edges, parts and colour bands; one clean material per part, with the bulbs' colour cast measured and removed |

| [tiny-house](examples/tiny-house/) | an 8.6 s video | structure from motion (all 86 frames, 0.74 px), objects placed from SAM 3 outlines and their 3D points, scale from the counter, plates and glasses with the interior width (2413 mm) as a check; renders compared with three frames from their own cameras |
| [parking-lot](examples/parking-lot/) | a text brief | every statement of a written brief as a parameter, marked stated, typical or guessed; stated sizes checked against the catalogue; a car modelled on the 2009 Citroën C4 five-door (published dimensions, no badges), trees and a site; a video of the car reversing into its bay along a drivable path |

| [open-office](examples/open-office/) | one photo | three vanishing points (the verticals were straightened in editing, so the principal point is fitted too), camera height from desk tops with hold-out desks and a monitor, chairs fitted to their SAM 3 outlines, parametric ring desks, task chairs, pendants, plants and 1,484 floor boards |

## How well it works

Living room, one photo of 4500 × 8000:

| | |
|---|---|
| camera height | 1404 mm ± 5.3 % from four typical sizes; hold-out mirror diameter passes |
| focal length | 8130 px ± 6.6 % from a circle, a square and the floor boards; hold-out sideboard depth passes |
| independent check | armchair seat height comes out 435 mm (typical 430), never used in the solve |
| board rows | 218 mm apart, seven times over |
| model edges vs photo edges | median 4 px; 63 % within 8 px |
| light | seven matt patches within ±0.4 stops after calibration |

Workshop, one photo of 4576 × 3432:

| | |
|---|---|
| camera | f = 6787 px (a 50 mm lens) from 778 pegboard holes on four panels, median error 1.7 px |
| hole pitch | 32.0 mm ± 1.5 % from an A4 sheet and a 50-tooth chainring (teeth counted in the photo) |
| hold-out checks | TV 50.1 in; fire extinguisher 300 mm (1-2 kg units: 280-400) |
| model edges vs photo edges | median 4 px; 73 % within 8 px (80 % for the boards and what hangs on them) |

These numbers come from one photo with no tape measure: the scale rests on typical sizes, and the README of each example
says how far that goes.

## The package

`skills/cad-anything/scripts/cadanything/`:

| module | what it does |
|---|---|
| `knownsize` + `data/known_sizes.json` | scale from objects of known size, with outliers and hold-out checks |
| `camera` | pinhole camera in mm, EXIF focal length, vanishing points, horizon, heights, pose fit |
| `imaging` | crops with rulers in full-image pixels, frames from videos, colour sampling |
| `model` | parts with materials and evidence, the evidence table |
| `shapes`, `library/` | CadQuery building blocks; parametric furniture and plants (including leaves traced from a photo) |
| `materials` | named finishes used by every renderer and exporter |
| `check` | penetration, floating and support checks |
| `overlay` | the model over the photo, edge agreement, exposure matching |
| `grid` | dots of a regular grid (pegboard holes, tiles) found, indexed and fitted |
| `frommask` | solids from object masks: extruded on a plane, turned, boxes, at their measured place |
| `colour` | one colour per part from the photo: the light's cast (measured on grey things) and its strength taken out |
| `phototex` | the light field from a surface of one colour; optional photo textures with print reduced to colour patches |
| `parallel` | many solids at once on all cores, with a time limit each and a cache on disk |
| `render_fast`, `render_blender` | numpy check renders; Blender Cycles renders through its Python API |
| `drawing` | A3 engineering drawings from the solids |
| `mesh` | tessellation; STEP, GLB, STL export |

Tests: `python -m unittest discover tests`. `scripts/segment_sam3.py` outlines objects from text prompts with SAM 3
(optional).

## Credits and licence

Source photos are credited in [CREDITS.md](CREDITS.md) and in their file names. The workflow's shape (measure, build,
compare, show the evidence) was influenced by [blender-anything](https://github.com/tielixir/blender-anything); no code
is shared. MIT licence.
