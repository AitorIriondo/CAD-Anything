# CAD-Anything

**CAD-Anything is a skill for coding agents that builds editable CAD models from a photo, a video, a 2D drawing or
a text description. The sizes are measured on the source, the scale is obtained from objects of known size, and the
result is checked against known sizes that were kept out of the scaling.**

![Four sources and the CAD model each became: an office photo, a tiny-house video, a 1919 shop drawing and a written brief](docs/media/hero.jpg)

<p align="center">
  <a href="#four-sources-and-their-models">Examples</a> ·
  <a href="#checks-against-the-source">Checks</a> ·
  <a href="#cad-models-and-drawings">CAD and drawings</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#limits">Limits</a>
</p>

Every model on this page was built by an agent by using one `SKILL.md` and one Python package based on CadQuery and
OpenCascade. In the first two columns of the image above, the lower half is a scene of parametric solids in
millimetres, rendered in Blender from the camera that was solved from the source. The colors of the parts are
measured on the source, and the pixels of the photo are never used as a texture.

## Four sources and their models

### Open office from one photo

![A seam sweeps across the office photo and the CAD model rendered from the camera solved from it](docs/media/wipe_office.gif)

The model was made without a tape measure or markers in the room. The camera was obtained from three vanishing points (i.e. a focal length of
5364 px and a principal point at row 2040, since the photo had been straightened). The scale was obtained from two
desk tops with a typical height of 740 mm, which gives a camera height of **1402 mm ± 2.9 %**. Each chair was then
placed on its own casters and turned by using the top of its own backrest.

![Camera height 1402 mm ± 2.9 %; hold-out desks 717 and 748 mm; median edge distance 12 px; 0 collisions, 0 floating, 0 unsupported](docs/media/numbers_office.png)

<details><summary>Photo and model split at one seam</summary>

![The office photo on the left of a slanted seam, the CAD model on the right](docs/media/split_office.jpg)

The model contains 118 objects and 3,119 solids, e.g. 1,484 floor boards of 98 mm (measured from the seams) and
three ring desks fitted as circles (rms 10, 13 and 70 mm). It also contains 17 chairs fitted to their outlines, 6
chairs implied by monitors, 16 monitors, six plants, 17 steel windows and 21 pendants, as well as columns, beams,
ducts and sprinklers, while the people in the photo are not included in the model. [How it was made](examples/open-office/)
</details>

### Tiny house from a video of 8.6 s

![The tiny-house video plays, holds on three frames and fades into the CAD model rendered from each frame's own camera](docs/media/video_tiny.gif)

Structure from motion solved **all 86 of the 86 frames** (6,855 points, with a mean reprojection error of 0.74 px).
The scale was obtained from the counter, the plates and the glasses together (**28.77 mm per unit ± 3.2 %**). The
interior width was not used for the scaling, and it was measured afterwards as **2413 mm**, which is inside the
range of 2200 to 2450 mm of a tiny house on a road trailer. The same model was then compared with three different
frames, each seen from its own solved camera.

![86 of 86 frames solved; 0.74 px reprojection error; scale ± 3.2 %; hold-out inner width 2413 mm](docs/media/numbers_tiny.png)

<details><summary>Video frame 129 and model split at one seam</summary>

![Video frame 129 on the left of a slanted seam, the CAD model from that frame's camera on the right](docs/media/split_tiny.jpg)

| frame | median edge distance | edges within 8 px |
|---|---|---|
| 129 | 5.8 px | 59 % |
| 201 | 5.0 px | 64 % |
| 66 | 8.9 px | 49 % |

The edge distances were measured on frames of 1280 × 720 px. [How it was made](examples/tiny-house/)
</details>

### Side bearing from a drawing of 1919

<table><tr>
<td width="58%"><img src="docs/media/split_drawing.jpg" alt="The 1919 drawing on the left of a slanted seam; on the right, the same views of our CAD drawing FD-001, in mm, at the same scale"></td>
<td width="42%"><img src="docs/media/bearing_turntable.gif" alt="The rebuilt side bearing turning on a studio backdrop"></td>
</tr></table>

The source is a page of *Shop sketching* (Windoes, 1919, public domain), which presents a cast "car body side
bearing for U.P. refrigerator cars" in third-angle projection with hidden lines and two sections. The agent read 31
written dimensions and fitted the scale of the scan over the 20 longest ones (74.17 px per inch; the drawn lengths
agree with the written ones with a median difference of 0.027 in). The part was then rebuilt as one solid, and the
solid was drawn again as [FD-001](examples/from-drawing/out/drawings/FD-001_side_bearing.pdf), an A3 sheet at 1:2 in
mm with the views of the original, the line types of ISO 128 and every dimension given once. The bosses are drawn
with a radius of 0.85 in, while the radius written on the drawing is ¾ in. In such cases, the written size is used in the model and the
difference is reported.

![31 of 31 written sizes met; median outline distance 0.48 mm; scan scale 74.17 px/in; the one clear disagreement, written 3/4 R and drawn 0.85 R](docs/media/numbers_drawing.png)

<details><summary>Check of the model's outlines on the scan</summary>

![The 1919 drawing for a moment, the model's outlines drawn over it in red, then our CAD drawing FD-001 of the same views, then the whole sheet](docs/media/drawing.gif)

The outlines of the solid were projected onto the scan by using one datum per view, and nothing was fitted to them.
They lie a **median of 0.48 mm** from the drawn lines ([per feature](examples/from-drawing/out/deviation.md),
[the overlay](examples/from-drawing/out/overlay.jpg)). [How it was made](examples/from-drawing/)
</details>

### Car park from a brief of fourteen sentences

![The hatchback reverses into bay 3 along a path that a car can drive](docs/media/parking.gif)

The only sources are a brief of fourteen numbered statements ([`description.md`](examples/parking-lot/description.md))
and the published data of the car that the brief names. Each statement becomes a parameter that refers back to its
sentence, and the sizes that the brief leaves open are filled in and marked as typical, estimated or guessed, and the
consequences that the brief does not state are computed. For example, with a car of 1773 mm in a bay of 2.50 m,
**314 mm** are left for the doors on each side.

![14 statements become 37 parameters; 26 stated; 11 filled in and marked; 314 mm of door space each side](docs/media/numbers_text.png)

The car that the brief names is a 2009 Citroën C4 five-door. Its design lines were taken from a published
blueprint and from photos on Wikimedia Commons, scaled by the published wheelbase of 2608 mm, and the car was built
from 218 closed solids with real gaps between the panels. In the side view, the model lies a mean of 3.4 mm from the
roof line and 1.3 mm from the sill line of the blueprint. The video of 19.3 s
([`parking.mp4`](examples/parking-lot/out/parking.mp4)) shows the car reversing into bay 3 along an arc with a radius
of 4800 mm and a straight of 2500 mm, which is a path that a car can drive.

<table><tr>
<td width="50%"><img src="examples/parking-lot/out/hero_rear34.jpg" alt="The hatchback reversed into bay 3 against the wheel stop, seen from the rear"></td>
<td width="50%"><img src="examples/parking-lot/out/drawings/PL-002_car_1.png" alt="Drawing PL-002-1: general arrangement of the car at 1:25 with its main dimensions"></td>
</tr></table>

[How it was made](examples/parking-lot/)

## Checks against the source

Every example has to pass checks that could have failed, as presented in the table below.

| check | what it means | open office | tiny house | 1919 drawing |
|---|---|---|---|---|
| **Hold-outs** | known sizes kept out of the scaling must agree afterwards | desks 717 and 748 mm (typical 700 to 770); 10 backrest tops 991 ± 26 mm | inner width 2413 mm (2200 to 2450) | not needed, since the drawing states its sizes; all 31 are met within 0.005 mm |
| **Edges** | the model's edges, drawn from the solved camera, against the edges of the source | median 12 px at 7008 × 4672; 42 % within 8 px | median 5.0 to 8.9 px at 1280 × 720 on three frames | outlines a median 0.48 mm from the drawn lines; 71 % within 1 mm |
| **Consistency** | no part cuts into another, floats or stands on nothing | 0 · 0 · 0 | 0 · 0 · 0 | one valid solid |
| **Evidence** | every object marked measured, stated, estimated, typical or guessed | [`evidence.md`](examples/open-office/out/evidence.md) | [`evidence.md`](examples/tiny-house/out/evidence.md) | [`evidence.md`](examples/from-drawing/out/evidence.md) |

When a check fails, the reason is reported and the method is corrected. In the tiny house, the largest plate outlines first made the plates an
outlier (z −4.4), because some outlines joined a plate with its placemat; hence, the plates are now measured from
their ellipses. In the office, the chair fits were first scored on silhouettes with holes in them, and the
correction and the new results are presented in its [README](examples/open-office/README.md#chairs-one-by-one).

<details><summary>Edge overlays</summary>

| open office | tiny house |
|---|---|
| ![The office model's edges drawn over the photo](examples/open-office/out/overlay.jpg) | ![The tiny-house model's edges drawn over frame 129](examples/tiny-house/out/overlay.jpg) |
</details>

## CAD models and drawings

Every model consists of CadQuery and OpenCascade solids in millimetres, with named and colored parts, and it is
exported to **STEP** (for any CAD program that reads it) and GLB. Any part can be drawn on an A3 sheet at one
standard scale, with views and sections from hidden-line removal, dimensions that do not overlap, a parts list and
an evidence column. In addition, a layout test in the suite fails if two annotations of a drawing overlap.

![Crops of two A3 sheets made from the models: the 1919 side bearing redrawn in mm at 1:2, and an office chair at 1:20](docs/media/drawings.jpg)

## Quick start

The plugin is installed in Claude Code with the following two commands:

```
/plugin marketplace add AitorIriondo/CAD-Anything
/plugin install cad-anything@cad-anything
```

The agent can then be given a request such as the following one:

> Make a CAD model of this room from office.jpg. The desks are 74 cm high. I want a STEP file and a drawing of one desk.

The package can also be used on its own with Python 3.11 or 3.12, by using the following commands:

```
pip install -e .                # CadQuery, numpy, OpenCV, trimesh ...
pip install -e ".[video]"       # + pycolmap for videos and imageio-ffmpeg for animations; ".[all]" for everything
cadanything-doctor              # what is installed, what is optional, and the one-line fix for what is missing
python evals/run_checks.py --reference    # one graded case per source type: photo, text, drawing, video
```

Blender 4.2 or later is used for the renders and videos, `pycolmap` for the video input and SAM 3 (on a GPU) for the
outlines from text prompts. All three are optional, and `cadanything-doctor` reports which of them are installed.
Other agents that read `SKILL.md` folders can use [`skills/cad-anything`](skills/cad-anything/) directly.

## How it works

![Source, measure, build, check, deliver: four kinds of source are measured, scaled from known sizes with hold-outs, built as parametric solids, checked, and delivered as STEP, drawings, renders and video](docs/media/pipeline.svg)

| example | source | what it shows |
|---|---|---|
| **[open-office](examples/open-office/)** | one photo | a camera from three vanishing points with a fitted principal point; scale from desk tops with hold-out desks, a monitor and the chairs; chairs placed from their casters; a region-by-region list of what the photo shows and what the model has |
| **[tiny-house](examples/tiny-house/)** | a video of 8.6 s | structure from motion on every frame; objects placed from SAM 3 outlines and their own 3D points; one model checked on three frames from their own cameras |
| **[from-drawing](examples/from-drawing/)** | a scanned drawing of 1919 | views and sections read from the scan; the scale fitted over 20 dimensions; 33 dimensions tabled as written, drawn and modelled; outlines scored per feature; the sheet redrawn in mm |
| **[parking-lot](examples/parking-lot/)** | a text brief | every statement a parameter, checked against a catalogue of sizes; a car modelled on the 2009 Citroën C4 five-door from published dimensions and references, without badges; consequences computed; a video of the car reversing along a path a car can drive |
| [living-room](examples/living-room/) | one photo | the first example: horizon from floor boards, focal length from a circle and a square, scale from four typical sizes with two hold-outs; the leaves of the plants face the camera and read flat from the side |
| [workshop](examples/workshop/) | one photo | a pegboard as the ruler (778 holes fit the camera, median 1.7 px; hole pitch 32.0 mm ± 1.5 %) and 155 objects from SAM 3 outlines, with edges a median 4 px from those of the photo; the tools are rounded outlines instead of forged shapes, so they read flat from the side |

Each example folder is rebuilt from its source with `measure.py`, `build.py` and `render.py`, and its README presents
the numbers. The first four examples are the main examples of the repository, and the last two are earlier
examples with the limits stated in the table.

<details><summary>Modules of the package</summary>

The package is in `skills/cad-anything/scripts/cadanything/`, and it contains the following modules:

| module | what it does |
|---|---|
| `knownsize` + `data/known_sizes.json` | scale from objects of known size, with outliers and hold-out checks |
| `camera`, `vps` | pinhole camera in mm, EXIF focal length, vanishing points, principal point and lens distortion from lines |
| `sfm` | structure from motion through pycolmap, visibility of points, masks to 3D points, planes |
| `fit` | the place and turn of an object from its outline (solid silhouettes, hidden parts ignored), five-star bases |
| `grid` | the dots of a regular grid (pegboard holes, tiles) found, indexed and fitted |
| `imaging` | crops with rulers in full-image pixels, frames from videos, color sampling |
| `frommask` | solids from object masks: extruded, turned, boxes, color bands, rounded edges |
| `model` | parts with materials and evidence, the evidence table |
| `shapes`, `library/` | CadQuery building blocks; parametric furniture, interiors, office pieces and plants |
| `materials`, `colour` | named finishes; one color per part from the source, with the cast of the light measured and removed |
| `check`, `overlay` | penetration, floating and support checks; the model over the photo, edge agreement |
| `parallel` | many solids at once on all cores, with a time limit each and a cache on disk |
| `render_fast`, `render_blender` | numpy check renders; Blender Cycles renders and animations through its Python API |
| `drawing`, `gadrawing` | A3 drawings of parts; drawing sets of large curved assemblies with dimensions that do not overlap |
| `mesh` | tessellation and surface normals; STEP, GLB and STL export |
| `doctor` | the environment check |

The script `scripts/segment_sam3.py` outlines objects from text prompts by using SAM 3. The tests of the package are run
with `python -m unittest discover tests`. The pictures on this page are made by [`tools/readme/`](tools/readme/) from the
files of the examples.
</details>

## Limits

- **Hidden things are guessed and marked as guessed.** For example, a wall behind the camera, the far side of a desk
  or a cabinet seen edge on is marked "guessed" in the evidence table.
- **Chairs, plants and tools are generic models.** They are parametric models at the measured size, and they do not
  follow the curves of the real product. In the office, the backrests of three well-seen chairs still lie 20 to
  40 px to one side.
- **One photo gives no depth beyond its planes.** Objects are placed where they touch a known plane, and the objects
  whose feet are hidden are the least certain.
- **A video needs parallax.** A camera that only turns gives no depth.
- **Each part has one color.** Print, labels and fabric patterns come out plain, since the pixels of the photo are
  never used as textures.
- **Typical sizes do not replace a tape measure.** None of the photo examples had one, and each README states how far
  its scale can be trusted.
- **Real products are modelled only from published data and references.** Logos, badges and lettering are left out.

## Credits and licence

The source photos, the video and the drawing are credited in [CREDITS.md](CREDITS.md) and in their file names, i.e.
tiago-ib-machado (Unsplash), Sururi Ballıdağ (Pexels), Ralph Flagg Windoes (1919, public domain in the US, scanned
by the Internet Archive and published on Wikimedia Commons), Spacejoy and camera-obscura (Unsplash). People are not
included in any model. The workflow (measure, build, compare and present the evidence) was influenced by
[blender-anything](https://github.com/tielixir/blender-anything); however, no code is shared. The code is published
under the MIT licence.
