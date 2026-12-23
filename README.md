# CAD-Anything

**Hand your coding agent a photo, a video, a 1919 drawing or a few sentences. You get back real, editable CAD,
measured from the source, scaled by things of known size, and checked against what it held back.**

![Four sources and the CAD model each became: an office photo, a tiny-house video, a 1919 shop drawing and a written brief](docs/media/hero.jpg)
<!-- CAR: when the new car is ready, rebuild the banner with its render in the fourth column:
     python tools/readme/hero.py --car examples/parking-lot/out/<new car or lot render>.png -->

<p align="center">
  <a href="#four-sources-one-model">Examples</a> ·
  <a href="#checked-not-guessed">How it checks itself</a> ·
  <a href="#real-cad-real-drawings">CAD and drawings</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#limits">Limits</a>
</p>

Every model on this page was built by an agent with one `SKILL.md` and one Python package on CadQuery and
OpenCascade. In the first two columns above, the bottom half is not the photo with a texture on it: it is a scene
of parametric solids in millimetres, rendered in Blender from the camera that was solved from the source.

## Four sources, one model

### One photo → an open office of 118 objects

![A seam sweeps across the office photo and the CAD model rendered from the camera solved from it](docs/media/wipe_office.gif)

No tape measure and no markers. The camera comes from three vanishing points (f = 5364 px, and a principal
point moved to row 2040 because the photo had been straightened). The scale comes from two desk tops at a typical
740 mm, which puts the camera at **1402 mm ± 2.9 %**. Then every chair is placed on its own casters and turned
from its own backrest.

![Camera height 1402 mm ± 2.9 %; hold-out desks 717 and 748 mm; median edge distance 12 px; 0 collisions, 0 floating, 0 unsupported](docs/media/numbers_office.png)

<details><summary>The photo and the model, split at one seam</summary>

![The office photo on the left of a slanted seam, the CAD model on the right](docs/media/split_office.jpg)

118 objects and 3,119 solids: 1,484 floor boards 98 mm wide (measured from the seams), three ring desks fitted as
circles (rms 10, 13 and 70 mm), 17 chairs fitted to their outlines and 6 implied by monitors, 16 monitors, six
plants, 17 steel windows, columns, beams, ducts, sprinklers and 21 pendants. People are left out.
[How it was made →](examples/open-office/)
</details>

### An 8.6 s video → a tiny house, from 86 solved cameras

![The tiny-house video plays, holds on three frames and fades into the CAD model rendered from each frame's own camera](docs/media/video_tiny.gif)

Structure from motion solved **all 86 of 86 frames** (6,855 points, a mean reprojection error of 0.74 px). The
scale comes from the counter, the plates and the glasses together (**28.77 mm per unit ± 3.2 %**), and the
interior width, kept out of the scale, comes out at **2413 mm**: inside the 2200 to 2450 mm of a house on a road
trailer. One model then sits on three different frames, each seen from its own solved camera.

![86 of 86 frames solved; 0.74 px reprojection error; scale ± 3.2 %; hold-out inner width 2413 mm](docs/media/numbers_tiny.png)

<details><summary>Video frame 129 and the model, split at one seam</summary>

![Video frame 129 on the left of a slanted seam, the CAD model from that frame's camera on the right](docs/media/split_tiny.jpg)

| frame | median edge distance | edges within 8 px |
|---|---|---|
| 129 | 5.8 px | 59 % |
| 201 | 5.0 px | 64 % |
| 66 | 9.0 px | 49 % |

At 1280 × 720. [How it was made →](examples/tiny-house/)
</details>

### A drawing from 1919 → one solid and a CAD drawing in mm

<table><tr>
<td width="58%"><img src="docs/media/split_drawing.jpg" alt="The 1919 drawing on the left of a slanted seam; on the right, the same views of our CAD drawing FD-001, in mm, at the same scale"></td>
<td width="42%"><img src="docs/media/bearing_turntable.gif" alt="The rebuilt side bearing turning on a studio backdrop"></td>
</tr></table>

A page from *Shop sketching* (Windoes, 1919, public domain): a cast "car body side bearing for U.P. refrigerator
cars", in third-angle projection with hidden lines and two sections. The agent read 31 written dimensions, fitted
the scan's scale over the 20 longest (74.17 px per inch; the drawn lengths agree with the written ones to a median
0.027 in), rebuilt the part as one solid, and drew it again from the solid: [FD-001](examples/from-drawing/out/drawings/FD-001_side_bearing.pdf),
an A3 sheet at 1:2 in mm, in the original's views, with ISO 128 line types and every dimension once. Where the
draftsman drew one size and wrote another (the bosses: written ¾ R, drawn 0.85 R), the written size wins and the
difference is reported.

![31 of 31 written sizes met; median outline distance 0.48 mm; scan scale 74.17 px/in; the one clear disagreement, written 3/4 R and drawn 0.85 R](docs/media/numbers_drawing.png)

<details><summary>The check: the model's outlines on the scan, median 0.48 mm from the drawn lines</summary>

![The 1919 drawing for a moment, the model's outlines drawn over it in red, then our CAD drawing FD-001 of the same views, then the whole sheet](docs/media/drawing.gif)

The solid's outlines are projected back onto the scan with one datum per view and nothing fitted to them; they lie
a **median 0.48 mm** from the drawn lines ([per feature](examples/from-drawing/out/deviation.md),
[the overlay](examples/from-drawing/out/overlay.jpg)). [How it was made →](examples/from-drawing/)
</details>

### Fourteen sentences → a car park, and a car that parks in it

<!-- CAR: hero image of the new car in the lot goes here, e.g.
     ![A parking lot with six bays and the hatchback reversed into bay 3](examples/parking-lot/out/<new hero>.jpg) -->
<!-- CAR: the parking GIF goes here (made from the new parking.mp4), e.g.
     ![The hatchback reverses into bay 3 along a path a car can drive](docs/media/parking.gif)
     with the video's facts from examples/parking-lot/README.md (length, fps, turn radius, straight). -->

The only source is a facility manager's brief of fourteen numbered statements
([`description.md`](examples/parking-lot/description.md)) and the published data of the car it names. Every
statement becomes a parameter that points back to its sentence, the sizes it leaves open are filled in and marked
as typical, estimated or guessed, and the consequences nobody wrote down are computed: with a 1773 mm car in a
2.50 m bay, **314 mm** are left for the doors on each side.

![14 statements become 37 parameters; 25 stated; 12 filled in and marked; 314 mm of door space each side](docs/media/numbers_text.png)

<!-- CAR: the turntable GIF of the car goes here, e.g. <img src="docs/media/car_turntable.gif" width="60%"> -->

[How it was made →](examples/parking-lot/)

## Checked, not guessed

A model that looks right is not the goal. Every example has to pass checks that could have failed:

| check | what it means | open office | tiny house | 1919 drawing |
|---|---|---|---|---|
| **Hold-outs** | known sizes kept out of the scaling must agree afterwards | desks 717 and 748 mm (typical 700 to 770); 10 backrest tops 991 ± 26 mm | inner width 2413 mm (2200 to 2450) | not needed: the drawing states its sizes, and all 31 are met within 0.005 mm |
| **Edges** | the model's edges, drawn from the solved camera, against the source's edges | median 12 px at 7008 × 4672; 42 % within 8 px | median 5.0 to 9.0 px at 1280 × 720 on three frames | outlines a median 0.48 mm from the drawn lines; 71 % within 1 mm |
| **Consistency** | nothing cuts into anything, nothing floats, everything stands on something | 0 · 0 · 0 | 0 · 0 · 0 | one valid solid |
| **Evidence** | every object marked measured, stated, estimated, typical or guessed | [`evidence.md`](examples/open-office/out/evidence.md) | [`evidence.md`](examples/tiny-house/out/evidence.md) | [`evidence.md`](examples/from-drawing/out/evidence.md) |

When a check fails, the method says so: in the tiny house, the largest plate outlines first made the plates an
outlier (z −4.4), because some outlines joined a plate with its placemat. The plates are now measured from their
ellipses. The chair fits of the office were first scored on silhouettes with holes in them; the fix and the new
numbers are in its [README](examples/open-office/README.md#chairs-one-by-one).

<details><summary>The edge overlays</summary>

| open office | tiny house |
|---|---|
| ![The office model's edges drawn over the photo](examples/open-office/out/overlay.jpg) | ![The tiny-house model's edges drawn over frame 129](examples/tiny-house/out/overlay.jpg) |
</details>

## Real CAD, real drawings

Every model is CadQuery / OpenCascade solids in millimetres, with named, coloured parts, exported to **STEP** (for any CAD
program that reads it) and GLB. Any part can be drawn on an A3 sheet at one standard scale:
views and sections from hidden-line removal, dimensions that never sit on top of each other, a parts list, and an
evidence column. A layout test in the suite fails if any two annotations overlap.

![Crops of two A3 sheets made from the models: the 1919 side bearing redrawn in mm at 1:2, and an office chair at 1:20](docs/media/drawings.jpg)

## Quick start

In Claude Code:

```
/plugin marketplace add AitorIriondo/CAD-Anything
/plugin install cad-anything@cad-anything
```

Then ask, for example:

> Make a CAD model of this room from office.jpg. The desks are 74 cm high. I want a STEP file and a drawing of one desk.

The package also works on its own (Python 3.10+):

```
pip install -e .                # CadQuery, numpy, OpenCV, trimesh ...
pip install -e ".[video]"       # + pycolmap for videos and imageio-ffmpeg for animations; ".[all]" for everything
cadanything-doctor              # what is installed, what is optional, and the one-line fix for what is missing
python evals/run_checks.py --reference    # one graded case per source type: photo, text, drawing, video
```

Blender 4.2+ gives the renders and videos, `pycolmap` the video input and SAM 3 (on a GPU) the outlines from text
prompts. All three are optional; the doctor reports each one. Other agents that read `SKILL.md` folders can use
[`skills/cad-anything`](skills/cad-anything/) directly.

## How it works

![Source, measure, build, check, deliver: four kinds of source are measured, scaled from known sizes with hold-outs, built as parametric solids, checked, and delivered as STEP, drawings, renders and video](docs/media/pipeline.svg)

| example | source | what it shows |
|---|---|---|
| **[open-office](examples/open-office/)** | one photo | a camera from three vanishing points with a fitted principal point; scale from desk tops with hold-out desks, a monitor and the chairs; chairs placed from their casters; a region-by-region list of what the photo shows and what the model has |
| **[tiny-house](examples/tiny-house/)** | an 8.6 s video | structure from motion on every frame; objects placed from SAM 3 outlines and their own 3D points; one model checked on three frames from their own cameras |
| **[from-drawing](examples/from-drawing/)** | a scanned 1919 drawing | views and sections read from the scan; the scale fitted over 20 dimensions; 33 dimensions tabled as written, drawn and modelled; outlines scored per feature; the sheet redrawn in mm |
| **[parking-lot](examples/parking-lot/)** | a text brief | every statement a parameter, checked against a catalogue of sizes; a car modelled on the 2009 Citroën C4 five-door from published dimensions, without badges; consequences computed; a video of the car reversing along a path a car can drive |
| [living-room](examples/living-room/) | one photo | the first example: horizon from floor boards, focal length from a circle and a square, scale from four typical sizes with two hold-outs. *Limits:* the plants' leaves face the camera and read flat from the side |
| [workshop](examples/workshop/) | one photo | a pegboard as the ruler (778 holes fit the camera, median 1.7 px; hole pitch 32.0 mm ± 1.5 %) and 155 objects from SAM 3 outlines, edges a median 4 px from the photo's. *Limits:* the tools are rounded outlines, not forged shapes, so they read flat from the side |

Each example folder rebuilds from its source with `measure.py`, `build.py` and `render.py`, and its README gives the
numbers. The first four are the flagships.

<details><summary>The package</summary>

`skills/cad-anything/scripts/cadanything/`:

| module | what it does |
|---|---|
| `knownsize` + `data/known_sizes.json` | scale from objects of known size, with outliers and hold-out checks |
| `camera`, `vps` | pinhole camera in mm, EXIF focal length, vanishing points, principal point and lens distortion from lines |
| `sfm` | structure from motion through pycolmap, visibility of points, masks to 3D points, planes |
| `fit` | an object's place and turn from its outline (solid silhouettes, hidden parts ignored), five-star bases |
| `grid` | the dots of a regular grid (pegboard holes, tiles) found, indexed and fitted |
| `imaging` | crops with rulers in full-image pixels, frames from videos, colour sampling |
| `frommask` | solids from object masks: extruded, turned, boxes, colour bands, rounded edges |
| `model` | parts with materials and evidence, the evidence table |
| `shapes`, `library/` | CadQuery building blocks; parametric furniture, interiors, office pieces and plants |
| `materials`, `colour` | named finishes; one colour per part from the source, with the light's cast measured and removed |
| `check`, `overlay` | penetration, floating and support checks; the model over the photo, edge agreement |
| `parallel` | many solids at once on all cores, with a time limit each and a cache on disk |
| `render_fast`, `render_blender` | numpy check renders; Blender Cycles renders and animations through its Python API |
| `drawing`, `gadrawing` | A3 drawings of parts; drawing sets of large curved assemblies with collision-free dimensions |
| `mesh` | tessellation and surface normals; STEP, GLB and STL export |
| `doctor` | the environment check |

`scripts/segment_sam3.py` outlines objects from text prompts with SAM 3. Tests: `python -m unittest discover tests`.
The pictures on this page are made by [`tools/readme/`](tools/readme/) from the examples' own files.
</details>

## Limits

- **Hidden things are guessed, and marked so.** A wall behind the camera, the far side of a desk, a cabinet seen edge
  on: the evidence table says "guessed".
- **Generic models.** Chairs, plants and tools are parametric models at the measured size, not the real product's
  curves. In the office, the backrests of three well-seen chairs still lie 20 to 40 px to one side.
- **One photo has no depth beyond its planes.** Objects are placed where they touch a known plane; those whose feet
  are hidden are the least certain.
- **A video needs parallax.** A camera that only turns gives no depth.
- **One colour per part.** Print, labels and fabric patterns come out plain; photo pixels are never pasted on.
- **Typical sizes are not a tape measure.** None of the photo examples had one; each README says how far its scale
  goes.
- **Real products** are modelled only from published data, without logos.

## Credits and licence

The source photos, the video and the drawing are credited in [CREDITS.md](CREDITS.md) and in their file names:
tiago-ib-machado (Unsplash), Sururi Ballıdağ (Pexels), Ralph Flagg Windoes (1919, public domain in the US, scan by
the Internet Archive on Wikimedia Commons), Spacejoy and camera-obscura (Unsplash). People are left out of every
model. The shape of the workflow (measure, build, compare, show the evidence) was influenced by
[blender-anything](https://github.com/tielixir/blender-anything); no code is shared. MIT licence.
