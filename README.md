# CAD-Anything

**Give your coding agent a photo, a video, a drawing or a description. It measures what it can and scales the rest
from objects of known size. It checks itself against the sizes it held back, and it builds real CAD: solids you can
edit, STEP files, dimensioned drawings and renders, with every size traced to its evidence.**

## From a photo: an open office

![A photo of an open office and the CAD model rendered from the camera solved from that photo](examples/open-office/out/compare.jpg)

<sub>Left: the photo (tiago-ib-machado, Unsplash). Right: the CAD model of 117 objects and 3,098 solids, rendered
from the camera solved from that photo. [How it was made](examples/open-office/).</sub>

## From a video: a tiny house

![Three frames of a video and the CAD model rendered from the cameras solved for those frames](examples/tiny-house/out/compare.jpg)

<sub>Left: three frames of an 8.6 s video (Sururi Ballıdağ, Pexels). Right: the CAD model of 44 objects, rendered
from the camera solved for each of those frames. [How it was made](examples/tiny-house/).</sub>

## From a text description: a parking lot

![A parking lot with six bays and a compact hatchback, built from a written brief](examples/parking-lot/out/hero_overview.jpg)

<sub>The only source is a brief of fourteen statements and the published data of the car it names. Watch the car
reverse into its bay: [`parking.mp4`](examples/parking-lot/out/parking.mp4). [How it was made](examples/parking-lot/).</sub>

## From a 2D drawing

![The model's outlines over a 1919 shop drawing of a cast side bearing](examples/from-drawing/out/overlay.jpg)

<sub>A public-domain shop drawing from 1919 (Windoes, *Shop Sketching*, plate S8), read view by view and rebuilt as one
solid. The model meets every written dimension, and its outlines (red) lie a median 0.48 mm from the drawn lines. It
is then redrawn in mm at 1:2 from the CAD model ([`FD-001`](examples/from-drawing/out/drawings/FD-001_side_bearing.pdf)).
[How it was made](examples/from-drawing/).</sub>

---

One `SKILL.md` and one Python package, built on CadQuery and OpenCascade. The agent solves the camera, scales the
scene from several objects of known size and holds some of them back as checks. It then builds the scene from
parametric parts and scores the model against its source.

## What you get

| | |
|---|---|
| **Real CAD** | CadQuery / OpenCascade solids in millimetres, exported to STEP with named, coloured parts, and to GLB |
| **True scale** | from several objects of known size (doors, desks, plates, sheets of paper, tiles, boards, tyres...), combined with an error, with outliers flagged |
| **Ground-truth checks** | known sizes kept out of the scaling must agree afterwards, and the model's edges are scored against the source's |
| **The evidence** | every object marked measured, stated, estimated, typical or guessed, with an error in mm |
| **Drawings** | A3 engineering drawings at one standard scale: views, sections, dimensions that never overlap, parts list, evidence column |
| **Renders and video** | Blender (Cycles) renders from the source's own camera, with the light calibrated on the photo, and from any new viewpoint; videos of moving parts and cameras |
| **Consistency** | nothing floats and nothing cuts into anything (checked, not assumed) |

## Quick start

In Claude Code:

```
/plugin marketplace add AitorIriondo/CAD-Anything
/plugin install cad-anything@cad-anything
```

Then ask, for example:

> Make a CAD model of this room from office.jpg. The desks are 74 cm high. I want a STEP file and a drawing of one desk.

The agent installs the Python packages into a `.venv` in your project. You need Python 3.10+. These are optional:
- Blender 4.2+ for photo-real renders and videos;
- `pycolmap` for videos;
- SAM 3 for outlines from text prompts.

Other agents that read `SKILL.md` folders can use `skills/cad-anything` directly.

The package also works on its own:

```
pip install -e .            # or: pip install -e ".[video]"
python -c "import cadanything"
```

## Examples

Each example is a folder that can be rebuilt from its source: `measure.py`, `build.py`, `render.py`, and a README
with the numbers.

| example | source | what it shows |
|---|---|---|
| **[open-office](examples/open-office/)** | one photo | camera from three vanishing points, with the principal point fitted because the photo was straightened; scale from desk tops, with hold-out desks, a monitor and the chairs; 16 chairs placed from their casters and turned from their backrests; pod desks fitted as circles; a region-by-region list of what the photo shows and what the model has |
| **[tiny-house](examples/tiny-house/)** | an 8.6 s video | structure from motion on all 86 frames; objects placed from SAM 3 outlines and their own 3D points; scale from the counter, plates and glasses, with the interior width as a check; one model compared with three frames from their own cameras |
| **[parking-lot](examples/parking-lot/)** | a text brief | every statement as a parameter, marked stated, typical or guessed, and checked against the catalogue; a car modelled on the 2009 Citroën C4 five-door from published dimensions, without badges; consequences the brief left out, computed; a video of the car reversing along a path a car can drive |
| **[from-drawing](examples/from-drawing/)** | a scanned 2D drawing | third-angle views and sections read from a 1919 scan; scale fitted over 20 written dimensions (74.17 px/in); 33 dimensions tabled as written, drawn and modelled; one solid, outlines scored per feature against the scan; where drawn and written sizes disagree (the bosses), the written size wins and the difference is reported |
| [living-room](examples/living-room/) | one photo | the first example: horizon from floor boards, focal length from a circle and a square, scale from four typical sizes with two hold-outs, traced plants. *Limits:* the rug's weave is procedural, and the leaves face the camera, so the plants read flat from the side |
| [workshop](examples/workshop/) | one photo | a pegboard as the ruler (778 holes fit the camera), and 176 objects from SAM 3 outlines. *Limits:* the tools are rounded outlines, not forged shapes, so they read flat from the side; thicknesses are typical; printed cards are plain colour |

The first four are the flagships. The living room and the workshop show the same methods on harder or earlier
cases, and their limits are stated above.

## How well it works

Every number below is copied from the example's README or its `out/` files.

**Open office**, one photo of 7008 × 4672:

| | |
|---|---|
| camera | f = 5364 px (a 27.6 mm lens on full frame), from two vanishing points at a right angle; principal point at row 2040 (the centre is 2336) |
| scale | camera height 1402 mm ± 2.9 %, from two desk tops at a typical 740 mm |
| hold-out checks | two desks further back come out at 717 and 748 mm; a monitor at 558 mm wide (a 24 inch class, a weak check); the backrest tops of ten chairs at 991 mm ± 26 mm |
| pod desks | circle fits with an rms of 10, 13 and 70 mm |
| model edges vs photo edges | median 12 px; 41 % within 8 px (42 % without the room shell and the ceiling) |
| consistency | no penetrations, nothing floating, nothing unsupported |

**Tiny house**, an 8.6 s video at 1280 × 720:

| | |
|---|---|
| structure from motion | 86 of 86 frames solved, 6,855 points, mean reprojection error 0.74 px, f = 741 px (a 22 mm lens) |
| scale | 28.77 mm per unit ± 3.2 %, from the counter (922 mm, −1.2 σ), plates (250 mm, +1.3 σ) and glasses (207 mm, −0.1 σ) |
| hold-out check | interior width 2413 mm, inside the 2200 to 2450 mm of a house on a road trailer |
| model edges vs frame edges | frame 129: median 5.8 px, 59 % within 8 px; frame 201: 5.0 px, 64 %; frame 66: 9.0 px, 49 % |
| consistency | nothing floats, nothing cuts into anything |

**Parking lot**, a brief of fourteen statements:

| | |
|---|---|
| the brief | 37 parameters: 25 stated, 4 typical, 1 estimated and 7 guessed; every stated size falls inside its catalogue range |
| the car | wheelbase 2608 mm, tracks 1500 / 1505 mm and 205/55 R16 tyres (631.9 mm outside diameter) from published data; length, width and height measured on the model's mesh against the published 4275 × 1773 × 1456 mm |
| consequences | 314 mm of door space on each side in a 2.50 m bay; 431 mm from the rear bumper to the kerb |
| video | 19 s at 1280 × 720 and 24 fps; a reversing arc of 4800 mm radius, then 2500 mm straight, from a bicycle model with the stated wheelbase |
| consistency | 0 penetrations, 0 floating, 0 unsupported |

None of the photo examples used a tape measure. Their scale rests on typical sizes, and the README of each example
says how far that goes.

## Limitations

- **Hidden things are guessed.** A wall behind the camera, the far side of a desk or the depth of a cabinet seen
  edge on is guessed, and the evidence table says so.
- **Generic models.** Chairs, plants and tools are parametric models at the measured size, not the real product's
  curves. The office chairs overlap their outlines by a median of 0.33.
- **One photo has no depth beyond its planes.** Things are placed where they touch a known plane. Objects whose feet
  are hidden are the least certain.
- **A video needs parallax.** A camera that only turns gives no depth.
- **No textures from the photo.** Every part has one clean colour, so print, labels and fabric patterns are plain.
- **Real products** are modelled only from published data, without logos, and only as far as the sources describe
  them.
- **Optional tools** decide what you get. Blender gives renders and video, `pycolmap` gives video input, and SAM 3
  (GPU) gives automatic outlines. Without them you can still use hand marks and check renders.

## The package

The package lives in `skills/cad-anything/scripts/cadanything/`:

| module | what it does |
|---|---|
| `knownsize` + `data/known_sizes.json` | scale from objects of known size, with outliers and hold-out checks |
| `camera` | pinhole camera in mm, EXIF focal length, vanishing points, horizon, heights, pose fit |
| `grid` | the dots of a regular grid (pegboard holes, tiles) found, indexed and fitted |
| `imaging` | crops with rulers in full-image pixels, frames from videos, colour sampling |
| `frommask` | solids from object masks: extruded on a plane, turned, boxes, colour bands, rounded edges |
| `model` | parts with materials and evidence, the evidence table |
| `shapes`, `library/` | CadQuery building blocks; parametric furniture, interiors (cladding, kitchens, windows, tableware) and plants |
| `materials`, `colour` | named finishes; one colour per part from the photo, with the light's cast measured and removed |
| `check`, `overlay` | penetration, floating and support checks; the model over the photo, edge agreement, exposure matching |
| `parallel` | many solids at once on all cores, with a time limit each and a cache on disk |
| `render_fast`, `render_blender` | numpy check renders; Blender Cycles renders and animations through its Python API |
| `drawing`, `gadrawing` | A3 drawings of parts; drawing sets of large curved assemblies with views, sections and collision-free dimensions |
| `mesh` | tessellation; STEP, GLB and STL export |

`scripts/segment_sam3.py` outlines objects from text prompts with SAM 3 (optional). Run the tests with
`python -m unittest discover tests`.

## Credits and licence

The source photos and the video are credited in [CREDITS.md](CREDITS.md) and in their file names. People are left
out of every model. The shape of the workflow (measure, build, compare, show the evidence) was influenced by
[blender-anything](https://github.com/tielixir/blender-anything); no code is shared. MIT licence.
