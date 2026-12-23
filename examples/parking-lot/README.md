# Parking lot, from a text description

![The lot from above the south-west corner](out/hero_overview.jpg)

| | |
|---|---|
| ![](out/hero_car.jpg) | ![](out/hero_side.jpg) |
| ![](out/hero_rear.jpg) | ![](out/hero_aisle.jpg) |

*Rendered in Blender (Cycles, 192 samples, 1600 × 1100) under a soft sun and a sky. There is no photo and no drawing:
the only source is the brief in [`description.md`](description.md) and the published data of the car it names.*

## The source

A facility manager's brief of fourteen numbered statements (S1 to S14). It gives the following:
- the bays: six of them, 2.50 × 5.00 m, the first one accessible with a 1.20 m hatched zone;
- the 6.00 m aisle and the 100 mm lines;
- a 150 × 150 mm kerb, and wheel stops 1.80 m long set 0.80 m from it;
- three planters 1.20 m square and 0.60 m high;
- a 6.0 m lamp post and a pay machine;
- a hedge 1.0 m high and 0.8 m deep;
- the building's facade, 4.0 m behind the kerb;
- the pool car, **a 2009 Citroën C4 five-door** (first generation, 2008 facelift) on 205/55 R16 tyres, parked
  backwards in bay 3.

It says nothing about the trees, the verge, the footway, the building's height or its windows.

## The car: a compact hatchback modelled on the 2009 Citroën C4 five-door

The car carries no badges or logos: no emblem and no lettering, and the number plates are blank.

### Sizes: stated by the manufacturer's data

| size | used (mm) | source |
|---|---|---|
| length | 4275 | [CarExpert](https://www.carexpert.com.au/citroen/citroen-c4/2009/dimensions), [Parkers](https://www.parkers.co.uk/citroen/c4/hatchback-2004/16hdi-16v-sx-(0908)-5d/specs/). [CarsGuide](https://www.carsguide.com.au/citroen/c4/car-dimensions/2009) lists 4260 for one variant: the spread is 15 mm |
| width, without mirrors | 1773 | the same listings |
| height | 1456 | the same (1456 to 1471 by variant) |
| wheelbase | 2608 | every listing, also [autoevolution](https://www.autoevolution.com/cars/citroen-c4-hatchback-2008.html) |
| track, front / rear | 1500 / 1505 | listings differ (1497 to 1505 front, 1501 to 1510 rear) |
| tyres | 205/55 R16 | tyre catalogues (205/50 R17 on some trims); outside diameter computed: 631.9 |
| overhangs, front / rear | 950 / 717 | [auto-data.net](https://www.auto-data.net/en/citroen-c4-i-hatchback-phase-ii-2008-1.6-hdi-109hp-fap-24729), [automoli.com](https://www.automoli.com/en/vehicles/citroen/c4/c4-i-hatchback-phase-ii-2008-5303/) (an earlier version estimated 917 / 750) |

### References used for the shape

The pictures were looked at and traced on this machine only; they are not copied into the repository or published.

| reference | what it gave |
|---|---|
| [getoutlines.com: 2004 Citroen C4 5-door Hatchback, free blueprint](https://getoutlines.com/blueprints/1114/2004-citroen-c4-5-door-hatchback-blueprints) (side, top, front and rear views) | the silhouettes (traced by machine), the window line and the top of the side glass with the posts, the shoulder crease, the arches, the door, bumper and bonnet shut lines, the headlamp and tail lamp outlines, the tailgate and rear glass. It shows the 2004 car: the body is that of the 2009 car, the front bumper, grille and lamps are not |
| [getoutlines.com: the same five-door, smaller drawing](https://getoutlines.com/blueprints/1112/2004-citroen-c4-5-door-hatchback-blueprints) | a check of the first one |
| [auto-data.net: C4 I Hatchback (phase II, 2008)](https://www.auto-data.net/en/citroen-c4-i-hatchback-phase-ii-2008-1.6-hdi-109hp-fap-24729), [automoli.com](https://www.automoli.com/en/vehicles/citroen/c4/c4-i-hatchback-phase-ii-2008-5303/) | front overhang 950, rear overhang 717 (the blueprint is stretched to them) |
| Wikimedia Commons, phase 2 cars: [front 3/4 and rear 3/4, M 93](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_Facelift_20090620_front.JPG) ([rear](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_Facelift_20090620_rear.JPG)); [front, three-quarters and rear, Jeremy from Sydney](https://commons.wikimedia.org/wiki/File:2009-2011_Citro%C3%ABn_C4_(MY09)_VTi_HDi_hatchback_(23705711389).jpg) ([2](https://commons.wikimedia.org/wiki/File:2009-2011_Citro%C3%ABn_C4_(MY09)_VTi_HDi_hatchback_(23705726329).jpg), [3](https://commons.wikimedia.org/wiki/File:2009-2011_Citro%C3%ABn_C4_(MY09)_VTi_HDi_hatchback_(24047428686).jpg)); [OSX, front and rear](https://commons.wikimedia.org/wiki/File:2010_Citro%C3%ABn_C4_(MY09)_Exclusive_hatchback_(2015-07-09)_01.jpg) ([rear](https://commons.wikimedia.org/wiki/File:2010_Citro%C3%ABn_C4_(MY09)_Exclusive_hatchback_(2015-07-09)_02.jpg)); [Mathys citromania](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_phase_2_berline.jpg) ([2](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_phase_2_berline_Exclusive.jpg), [3](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_phase_2_Exclusive.jpg)); [Damian B Oh, four views](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_Gris_Rhorium_(1).jpg); [ZafiraBeno1999, front and rear](https://commons.wikimedia.org/wiki/File:2010_Citro%C3%ABn_C4_Exclusive_HDi_1.6_Front.jpg) | the phase 2 front: the big trapezoid intake with the plate on it, the two chrome bars of the grille in a V, the black fog lamp pods and the blades above them; the black B pillar and posts; the low black rubbing strips; how the tail lamps run up the rear glass |
| [Wikimedia Commons, side view, Robegian](https://commons.wikimedia.org/wiki/File:CitroenC4-SideView.jpg) | a check of the side view (perspective, so not traced) |
| the earlier primitive C4 of the his-ips-ai skill (`examples/props.py`, `citroen_c4`) | a check of the proportions: its sections are drawn beside the design lines on the check sheet |

### Design lines ([`c4lines.py`](c4lines.py))

All lines are numeric curves in mm in the car's frame, each with its source: the side silhouette (roof, windscreen,
bonnet, nose, tail, sill), the window line and the top of the side glass with the quarter light post, the B pillar and
the C post, the shoulder crease, the plan outline, the front and rear elevations (the tumblehome), the arch circles
(opening and flare), the door, bumper, bonnet and tailgate shut lines, the headlamp and tail lamp outlines in two views,
and the phase 2 front (grille band, intake, fog pods, blades, plates). The blueprint's side view is scaled to the
wheelbase (2608 mm = 437 px, 5.97 mm a pixel) with the overhangs stretched to 950 and 717; its plan and front views
are 2 % wide against the published width and are scaled to 1773. The check sheet
`work/c4ref/lines_check.jpg` (kept out of the repository with the pictures) draws every line on the blueprint views,
the IPS car's sections beside them and the photos below; `work/c4ref/model_check.jpg` adds the built car.

### How it is built ([`c4solid.py`](c4solid.py)): closed solids only

1. **Sections.** At each station the section is the union of the lower body (plan half width, sill and top from the
   silhouette, the widest point on the shoulder crease, a slight lean above it, a rounded top at the belt) and the
   glasshouse (its base on the window line, the side glass leaning in as the front elevation shows, a crisp roof edge;
   at the windscreen and the rear glass the same shape gets lower and rounder). It is sampled at 96 angles and fitted
   by one periodic cubic B-spline with 64 poles and the same knots in every section.
2. **One loft** (`BRepOffsetAPI_ThruSections`, smooth and solid) through 73 sections from the tail to the nose: the
   outer skin, one B-spline face of 67 × 78 poles and two caps a few millimetres across at the very ends (under the
   number plates). The same sections drawn 1, 2.5, 3, 8, 12 and 22 mm inside (or outside) give the other skins. A first
   version interpolated every section with its own knots: the loft then had 7149 poles round, and the booleans grew
   to 30 GB; with shared knots a boolean takes about a second and the whole body under 2 GB.
3. **Cut with flat-sided tools.** The shell (outer skin minus the 12 mm inner skin) is cut by prisms of the outlines
   in c4lines.py, two views intersected for the lamps, one pocket at a time, each checked (valid, and the volume must
   drop). Every panel is the shell inside its tool shrunk by 2 mm, the body shell is what is left outside the tools grown
   by 2 mm: each shut line is a 4 mm gap with the dark inside behind it. Panels: bonnet, front bumper, two front wings,
   four doors (with their window frames), tailgate, rear bumper; roof, pillars, sills and rear quarters stay one body
   shell, as on the car.
4. **Glass** is the 3 to 8 mm layer of the skin inside each opening (5 mm thick, 3 mm under the frame): windscreen,
   front quarter lights, door glasses, rear quarter glasses, rear window. An A pillar is kept between windscreen and
   side glass by taking the side outlines grown by 35 mm off the windscreen's tool. **Lamps**: the headlamp is a clear
   lens (3 to 8 mm) over a light reflector (8 to 12 mm), the tail lamp a red block, both in pockets of the panels.
   **Black inlays** (B pillar, posts) go 8 mm deep, so the door frames behind them stay whole. The grille band, the
   fog pods, the blades and the cowl are dark inlays 3 mm under the paint. The lower intake (an inverted trapezoid) is
   an opening 8 mm deep with four black slats across it. The two chrome bars of the grille follow the V of the bonnet's
   leading edge out to the headlamps and stand 2 mm above the band. The fog lamps are clear lenses in the pods, and the
   tail lamps wrap from the side onto the back.
5. **Parts on the paint** are a simple solid minus the outer skin, so they sit on it: number plates, door handles,
   mirror arms (the housings are ellipsoids clear of the body), the exhaust pipe; the arch lips (2.5 mm proud) and the
   rubbing strips (6 mm) are rings between an outer skin and the paint. The wheel arches are cut through the shell
   and closed by liners (a 6 mm drum and a wall); a headliner lines the roof inside.
6. **The interior** ([`c4_interior.py`](c4_interior.py)) is kept inside the inner skin: a part with a point outside it
   is trimmed to it (the upper dashboard and the floor carpet were trimmed to it, the front door cards to the window line).

No badges, no emblem and no lettering; the plates are blank. The two bars of the grille follow the V of the phase 2
grille (its chevron design), as the brief asks for the chevron grille, without the emblem itself.

**Paint:** satin mid-grey, rgb (95, 97, 101), roughness 0.4, a dielectric with no clear coat. A door seen square in
`hero_side` renders at about (97, 108, 116); seen at a grazing angle in the sun (`hero_rear34`) it reflects the sky and
renders at about 200. **Glass:** a light grey-green tint (140, 155, 160), so the cabin shows through.

**Checks** ([`c4check.py`](c4check.py), [`out/c4check.txt`](out/c4check.txt)): 218 parts, every one valid (BRepCheck) with a positive volume: 218 closed solids, 0 free shells or faces. The body alone (body, glass, lamp, trim, underbody) is 76 parts. Building it takes about 6 minutes and under 2 GB.

Deviation of the built car from the design lines, measured on its surface (points every 6 mm), in mm:

| line | mean | 95 % of points within | largest (where) |
|---|---|---|---|
| side silhouette, top (roof, glass, bonnet, tail) | 3.4 | 9.9 | +35.5 (x = -665, where the tailgate meets the bumper lip) |
| side silhouette, bottom (outside the arches) | 1.3 | 2.2 | -53 (x = -705, the last 12 mm of the tail) |
| plan outline | 3.1 | 13.8 | +61 (x = -715, the tail tip) |
| front elevation, body (z 320 to 920) | 12.2 | 30.2 | +34 (z = 865, the shoulder) |
| rear elevation, body (z 300 to 860) | 16.6 | 30.7 | +36 (z = 855) |
| front elevation, glasshouse (z 1160 to 1440) | 3.0 | 5.1 | -5.7 |
| rear elevation, glasshouse (z 1140 to 1420) | 3.6 | 11.3 | +12.0 |
| window line (lower edge of the side glass) | 0.1 | 0.7 | -1.0 |
| top of the side glass | 1.1 | 2.9 | +3.6 |

Lamps, by their extent in the side view (model / line): headlamp x 2937 to 3454 / 2937 to 3461, z 675 to 850 /
653 to 850; tail lamp x -614 to -119 / -614 to -119, z 824 to 1275 / 815 to 1298; it wraps from the side onto the back, to the
tailgate's edge.

**Measured on the model's mesh** (`build.car_parts()` returns them in `info["measured"]`):

| size | data | model |
|---|---|---|
| length | 4275 | 4277.5 (plate to plate; the body alone 4278 by the loft, 4275 on the lines) |
| width without mirrors | 1773 | 1773.5 |
| height | 1456 | 1457.4 |
| wheelbase / tracks / tyre | 2608 / 1500 / 1505 / 205/55 R16 | exact by construction |
| front / rear overhang | 950 / 717 | 951 / 719 to the plates |

## What came out

- **17 objects, 279 parts**, all CadQuery solids in millimetres:
  - **the site:** asphalt, lines and hatching as 3 mm raised solids, chamfered kerbs, the verge and the footway, six
    wheel stops;
  - **planting:** planters with soil and a coping; trees with branches and about 320 leaf clusters each; a clipped
    hedge;
  - **street furniture:** a lamp post and the pay machine;
  - **the building:** a two-storey facade with framed windows;
  - **the car**, as above.
- **[`out/brief.md`](out/brief.md): what the brief fixed and what it left open.** It holds 37 parameters: 26 stated
  (with their statement number or published source), 4 typical and 7 guessed. Each stated size is checked
  against the known-size catalogue, and all of them, the car's included, fall inside the typical ranges.
- [`out/evidence.md`](out/evidence.md), per object: 11 stated, 1 typical, 5 guessed.
- [`out/check.txt`](out/check.txt): 0 penetrations, 0 floating, 0 unsupported.
- Drawings:
  - [PL-001](out/drawings/PL-001_layout.pdf): the layout at 1:100.
  - [PL-002](out/drawings/PL-002_car.pdf): the car at 1:25, sizes measured on its mesh.
- `out/parking-lot.step` and `.glb`. Run `build.py` to make them; they are not kept in the repository.

## Consequences the brief did not spell out, computed

- **Tyres:** 205/55 R16 → outside diameter **631.9 mm**.
- **Where the car stands:** backwards against the 100 mm wheel stop, the rear tyre touches the stop's top edge 231 mm
  behind its axle. The rear axle therefore stands 3819 mm from the bays' front line.
- **Rear clearance:** the rear bumper (717 mm overhang) stays **464 mm** clear of the kerb.
- **Front:** the front bumper is 261 mm inside the bay's front line.
- **Door space:** **314 mm** each side between the C4 and the lines ((2500 - 100 - 1773) / 2). That is tight for
  opening doors in 2.50 m bays.

## What is not right yet

- **The car:**
  - The blueprint is of the 2004 car: the phase 2 front (bumper, intake, grille bars, fog pods) is placed from photos
    in proportion to the headlamps and the width, not traced from a drawing.
  - The body's front and rear elevations are 12 to 17 mm off on average (30 mm at worst, at the shoulder): one
    section shape cannot give both the shoulder crease and the wing tops of the blueprint exactly.
  - The tail lamp's upper strip stops about 20 mm under the reference.
  - The wheel design, the mirrors' shape, the handles and the interior are typical, not measured on this car.
- **Leaves and grass:** the leaves are stylised facets; the grass is a flat colour.
- **Paint:** there is no metallic flake or clear-coat paint kind, so the grey is a plain satin dielectric.
- **Guessed:** the verge, the footway, the asphalt depth, the hatching pitch, the trees, the lamp's arm and head, the
  machine's footprint, and the building's height and windows.

## Run it

```
python examples/parking-lot/build.py       # brief -> brief.md, evidence, check, STEP, GLB, PL-001, PL-002
python examples/parking-lot/render.py      # five views (Blender)
```

The car's body, wheels and interior are cached separately in `.cache/`, and so is the assembled and measured car;
each is rebuilt only when its source files or its sizes change.

## Video

[`out/parking.mp4`](out/parking.mp4) (19 s, 1280 × 720, 24 fps) shows the manoeuvre of statement S11, rendered from the CAD
model by [`animate.py`](animate.py) through `cadanything.render_blender.render_animation`.
1. The car drives along the aisle past bay 3 and stops.
2. It steers and reverses on an arc of 4800 mm radius (rear axle), so its rear swings into the bay.
3. It straightens the wheels and reverses 2500 mm until the rear tyres meet the wheel stop, the pose of `build.py`.

The path comes from a bicycle model with the stated 2608 mm wheelbase, so it is one a car can drive
([`out/parking_path.png`](out/parking_path.png)). The wheels roll by the distance travelled (tyre diameter 631.9 mm),
and the front wheels steer with Ackermann geometry. The arc radius and the speeds are guessed (a calm manoeuvre).
