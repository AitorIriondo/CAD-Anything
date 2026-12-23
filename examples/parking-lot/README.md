# Parking lot from a text description

![The lot from above the south-west corner](out/hero_overview.jpg)

| | |
|---|---|
| ![](out/hero_car.jpg) | ![](out/hero_side.jpg) |
| ![](out/hero_rear.jpg) | ![](out/hero_aisle.jpg) |

*The views were rendered in Blender (Cycles, 192 samples, 1600 × 1100) under a soft sun and a sky. No photo or
drawing was used, since the only sources are the brief in [`description.md`](description.md) and the published data
of the car that the brief names.*

## Source

The source is the brief of a facility manager with fourteen numbered statements (S1 to S14), and it gives the
following sizes and objects:
- Six bays of 2.50 × 5.00 m are given, and the first one is an accessible bay with a hatched zone of 1.20 m.
- The aisle is 6.00 m wide, and the lines are 100 mm wide.
- A kerb of 150 × 150 mm is given, and wheel stops of 1.80 m are set 0.80 m from it.
- Three planters are 1.20 m square and 0.60 m high.
- A lamp post of 6.0 m and a pay machine are included.
- A hedge is 1.0 m high and 0.8 m deep.
- The facade of the building stands 4.0 m behind the kerb.
- The pool car is **a 2009 Citroën C4 five-door** (first generation, 2008 facelift) on 205/55 R16 tyres, and it is
  parked backwards in bay 3.

The brief gives no sizes for the trees, the verge, the footway, the height of the building or its windows.

## Car modelled on the 2009 Citroën C4 five-door

The car carries no badges, emblems, logos or lettering, and the number plates are left blank.

### Sizes from the data of the manufacturer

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

The pictures were only looked at and traced locally, and they were neither copied into the repository nor
published.

| reference | what it gave |
|---|---|
| [getoutlines.com: 2004 Citroen C4 5-door Hatchback, free blueprint](https://getoutlines.com/blueprints/1114/2004-citroen-c4-5-door-hatchback-blueprints) (side, top, front and rear views) | the silhouettes (traced by machine), the window line and the top of the side glass with the posts, the shoulder crease, the arches, the door, bumper and bonnet shut lines, the headlamp and tail lamp outlines, the tailgate and rear glass. It shows the 2004 car: the body is that of the 2009 car, the front bumper, grille and lamps are not |
| [getoutlines.com: the same five-door, smaller drawing](https://getoutlines.com/blueprints/1112/2004-citroen-c4-5-door-hatchback-blueprints) | a check of the first one |
| [auto-data.net: C4 I Hatchback (phase II, 2008)](https://www.auto-data.net/en/citroen-c4-i-hatchback-phase-ii-2008-1.6-hdi-109hp-fap-24729), [automoli.com](https://www.automoli.com/en/vehicles/citroen/c4/c4-i-hatchback-phase-ii-2008-5303/) | front overhang 950, rear overhang 717 (the blueprint is stretched to them) |
| Wikimedia Commons, phase 2 cars: [front 3/4 and rear 3/4, M 93](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_Facelift_20090620_front.JPG) ([rear](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_Facelift_20090620_rear.JPG)); [front, three-quarters and rear, Jeremy from Sydney](https://commons.wikimedia.org/wiki/File:2009-2011_Citro%C3%ABn_C4_(MY09)_VTi_HDi_hatchback_(23705711389).jpg) ([2](https://commons.wikimedia.org/wiki/File:2009-2011_Citro%C3%ABn_C4_(MY09)_VTi_HDi_hatchback_(23705726329).jpg), [3](https://commons.wikimedia.org/wiki/File:2009-2011_Citro%C3%ABn_C4_(MY09)_VTi_HDi_hatchback_(24047428686).jpg)); [OSX, front and rear](https://commons.wikimedia.org/wiki/File:2010_Citro%C3%ABn_C4_(MY09)_Exclusive_hatchback_(2015-07-09)_01.jpg) ([rear](https://commons.wikimedia.org/wiki/File:2010_Citro%C3%ABn_C4_(MY09)_Exclusive_hatchback_(2015-07-09)_02.jpg)); [Mathys citromania](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_phase_2_berline.jpg) ([2](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_phase_2_berline_Exclusive.jpg), [3](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_phase_2_Exclusive.jpg)); [Damian B Oh, four views](https://commons.wikimedia.org/wiki/File:Citro%C3%ABn_C4_I_Gris_Rhorium_(1).jpg); [ZafiraBeno1999, front and rear](https://commons.wikimedia.org/wiki/File:2010_Citro%C3%ABn_C4_Exclusive_HDi_1.6_Front.jpg) | the phase 2 front: the big trapezoid intake with the plate on it, the two chrome bars of the grille in a V, the black fog lamp pods and the blades above them; the black B pillar and posts; the low black rubbing strips; how the tail lamps run up the rear glass |
| [Wikimedia Commons, side view, Robegian](https://commons.wikimedia.org/wiki/File:CitroenC4-SideView.jpg) | a check of the side view (perspective, so not traced) |
| the earlier primitive C4 of the his-ips-ai skill (`examples/props.py`, `citroen_c4`) | a check of the proportions: its sections are drawn beside the design lines on the check sheet |

### Design lines ([`c4lines.py`](c4lines.py))

All lines are numeric curves in mm in the frame of the car, and each line is stored with its source. The lines of
the side view are the silhouette (roof, windscreen, bonnet, nose, tail, sill), the window line and the top of the
side glass with the quarter light post, the B pillar and the C post, and the shoulder crease. In addition, the lines
include the plan outline, the front and rear elevations (the tumblehome) and the arch circles (opening and flare).
The other lines are the door, bumper, bonnet and tailgate shut lines, the headlamp and tail lamp outlines in two views, and the phase 2 front
(grille band, intake, fog pods, blades, plates).

The side view of the blueprint was scaled to the wheelbase (2608 mm = 437 px, 5.97 mm a pixel), and the overhangs
were stretched to 950 and 717 mm. The plan and front views of the blueprint are 2 % too wide against the published
width, and they were scaled to 1773 mm. The check sheet `work/c4ref/lines_check.jpg` (kept out of the repository
together with the pictures) draws every line on the views of the blueprint, with the sections of the IPS car beside
them and the photos below, and `work/c4ref/model_check.jpg` adds the built car.

### Body built from closed solids ([`c4solid.py`](c4solid.py))

1. At each station, the section is made as the union of the lower body and the glasshouse. The lower body is given by
   the half width of the plan, the sill and the top from the silhouette, the widest point on the shoulder crease, a
   slight lean above it and a rounded top at the belt. The glasshouse has its base on the window line, with the side
   glass leaning in as the front elevation shows and a crisp roof edge, and at the windscreen and the rear glass the
   same shape becomes lower and rounder. Each section is sampled at 96 angles and fitted by one periodic cubic
   B-spline with 64 poles and the same knots in every section.
2. One loft (`BRepOffsetAPI_ThruSections`, smooth and solid) is made through 73 sections from the tail to the nose.
   It gives the outer skin, which consists of one B-spline face of 67 × 78 poles and two caps a few millimetres across
   at the very ends (under the number plates). The same sections drawn 1, 2.5, 3, 8, 12 and 22 mm inside (or outside)
   give the other skins. A first version interpolated every section with its own knots, and the loft then had 7149
   poles round and the booleans grew to 30 GB. With shared knots, a boolean takes about a second and the whole body
   takes under 2 GB.
3. The shell (the outer skin minus the 12 mm inner skin) is cut with flat-sided tools, i.e. prisms of the outlines in
   c4lines.py, and two views are intersected for the lamps. One pocket is cut at a time, and each cut is checked,
   since the result must be valid and the volume must drop. Every panel is the shell inside its tool shrunk by 2 mm,
   and the body shell is what is left outside the tools grown by 2 mm. Hence, each shut line is a 4 mm gap with the
   dark inside behind it. The panels are the bonnet, the front bumper, two front wings, four doors (with their window
   frames), the tailgate and the rear bumper, while the roof, pillars, sills and rear quarters stay one body shell,
   as on the car.
4. The glass is the 3 to 8 mm layer of the skin inside each opening (5 mm thick, 3 mm under the frame), and it is
   used for the windscreen, the front quarter lights, the door glasses, the rear quarter glasses and the rear window.
   An A pillar is kept between the windscreen and the side glass by taking the side outlines grown by 35 mm off the
   tool of the windscreen. The headlamp is a clear lens (3 to 8 mm) over a light reflector (8 to 12 mm), and the tail
   lamp is a red block, both in pockets of the panels. The black inlays (B pillar, posts) go 8 mm deep, so that the
   door frames behind them stay whole. The grille band, the fog pods, the blades and the cowl are dark inlays 3 mm
   under the paint. The lower intake (an inverted trapezoid) is an opening 8 mm deep with four black slats across it.
   The two chrome bars of the grille follow the V of the leading edge of the bonnet out to the headlamps, and they
   stand 2 mm above the band. The fog lamps are clear lenses in the pods, and the tail lamps wrap from the side onto
   the back.
5. The parts on the paint are made as a simple solid minus the outer skin, so that they sit on it, e.g. the number
   plates, the door handles, the mirror arms (the housings are ellipsoids clear of the body) and the exhaust pipe.
   The arch lips (2.5 mm proud) and the rubbing strips (6 mm) are rings between an outer skin and the paint. The
   wheel arches are cut through the shell and closed by liners (a 6 mm drum and a wall), and a headliner lines the
   roof inside.
6. The interior ([`c4_interior.py`](c4_interior.py)) is kept inside the inner skin, and a part with a point outside
   it is trimmed to it. The upper dashboard and the floor carpet were trimmed in this way, and the front door cards
   were trimmed to the window line.

The two bars of the grille follow the V of the phase 2 grille (its chevron design), and the emblem itself is left
out.

The paint is a satin mid-grey, rgb (95, 97, 101), with a roughness of 0.4, and it is a dielectric with no clear coat.
A door seen square in `hero_side` is rendered at about (97, 108, 116), and seen at a grazing angle in the sun
(`hero_rear34`) it reflects the sky and is rendered at about 200. The glass has a light grey-green tint (140, 155, 160),
so that the cabin shows through.

The checks of [`c4check.py`](c4check.py) are written to [`out/c4check.txt`](out/c4check.txt), and they show that all
218 parts are valid (BRepCheck) with a positive volume, i.e. 218 closed solids and 0 free shells or faces. The body
alone (body, glass, lamp, trim, underbody) consists of 76 parts, and building it takes about 6 minutes and under
2 GB.

The deviation of the built car from the design lines was measured on its surface (points every 6 mm), and the
results in mm are presented in the following table.

| line | mean | 95 % of points within | largest (where) |
|---|---|---|---|
| side silhouette, top (roof, glass, bonnet, tail) | 3.4 | 9.9 | +35.5 (x = -665, where the tailgate meets the bumper lip) |
| side silhouette, bottom (outside the arches) | 1.3 | 2.1 | -53 (x = -705, the last 10 mm of the tail) |
| plan outline | 3.1 | 13.8 | +61 (x = -715, the tail tip) |
| front elevation, body (z 320 to 920) | 12.2 | 30.2 | +34 (z = 865, the shoulder) |
| rear elevation, body (z 300 to 860) | 16.6 | 30.7 | +36 (z = 855) |
| front elevation, glasshouse (z 1160 to 1440) | 3.0 | 5.1 | -5.7 |
| rear elevation, glasshouse (z 1140 to 1420) | 3.6 | 11.3 | +12.0 |
| window line (lower edge of the side glass) | 0.1 | 0.7 | -1.0 |
| top of the side glass | 1.1 | 2.9 | +3.6 |

The extent of the headlamp in the side view (model / line) is x 2937 to 3454 / 2937 to 3461 and z 675 to 850 / 653
to 850. For the tail lamp, the extent is x -614 to -119 / -614 to -119 and z 824 to 1275 / 815 to 1298, and the tail
lamp wraps from the side onto the back, up to the edge of the tailgate.

The sizes in the following table were measured on the mesh of the model, and `build.car_parts()` returns them in
`info["measured"]`.

| size | data | model |
|---|---|---|
| length | 4275 | 4277.5 (plate to plate; the body alone 4278 by the loft, 4275 on the lines) |
| width without mirrors | 1773 | 1773.5 |
| height | 1456 | 1457.4 |
| wheelbase / tracks / tyre | 2608 / 1500 / 1505 / 205/55 R16 | exact by construction |
| front / rear overhang | 950 / 717 | 951 / 719 to the plates |

## Results

- The model consists of **17 objects and 279 parts**, which are all CadQuery solids in millimetres, and it contains
  the following groups:
  - The site consists of the asphalt, the lines and the hatching as 3 mm raised solids, the chamfered kerbs, the
    verge, the footway and six wheel stops.
  - The planting consists of planters with soil and a coping, trees with branches and about 320 leaf clusters each,
    and a clipped hedge.
  - The street furniture consists of a lamp post and the pay machine.
  - The building is a two-storey facade with framed windows.
  - The car is the one described above.
- **[`out/brief.md`](out/brief.md)** lists what the brief fixed and what it left open in 37 parameters, of which 26
  are stated (with their statement number or published source), 4 are typical and 7 are guessed. The stated sizes
  that the catalogue of known sizes holds are checked against it, and all of them, including those of the car, fall
  inside the typical ranges.
- [`out/evidence.md`](out/evidence.md) marks each object, and 11 objects are stated, 1 is typical and 5 are guessed.
- [`out/check.txt`](out/check.txt) reports 0 penetrations, 0 floating objects and 0 unsupported objects.
- Two drawings are made, i.e. [PL-001](out/drawings/PL-001_layout.pdf) with the layout at 1:100 and
  [PL-002](out/drawings/PL-002_car.pdf) with the car at 1:25 and the sizes measured on its mesh.
- The files `out/parking-lot.step` and `.glb` are made by running `build.py`, and they are not kept in the
  repository.

## Consequences that the brief does not state

- The tyres of 205/55 R16 give an outside diameter of **631.9 mm**.
- The car stands backwards against the 100 mm wheel stop, and the rear tyre touches the top edge of the stop 231 mm
  behind its axle. Hence, the rear axle stands 3819 mm from the front line of the bays.
- The rear bumper (717 mm overhang) stays **464 mm** clear of the kerb.
- The front bumper is 261 mm inside the front line of the bay.
- The space for the doors is **314 mm** on each side between the C4 and the lines ((2500 - 100 - 1773) / 2).

## Limits

- The car has the following four limits:
  - The blueprint shows the 2004 car, so the phase 2 front (bumper, intake, grille bars, fog pods) was placed from
    photos in proportion to the headlamps and the width, instead of being traced from a drawing.
  - The front and rear elevations of the body are 12 to 17 mm off on average (30 mm at worst, at the shoulder),
    since one section shape cannot give both the shoulder crease and the wing tops of the blueprint exactly.
  - The upper strip of the tail lamp ends about 20 mm under the reference.
  - The wheel design, the shape of the mirrors, the handles and the interior are typical, and they were not measured
    on this car.
- The leaves are stylized facets, and the grass has a flat color.
- No metallic flake or clear-coat kind of paint is available, so the grey is a plain satin dielectric.
- The verge, the footway, the depth of the asphalt, the pitch of the hatching, the trees, the arm and head of the
  lamp, the footprint of the machine, and the height and windows of the building are guessed.

## Running the example

```
python examples/parking-lot/build.py       # brief -> brief.md, evidence, check, STEP, GLB, PL-001, PL-002
python examples/parking-lot/render.py      # five views (Blender)
```

The body, the wheels and the interior of the car are cached separately in `.cache/`, together with the assembled and
measured car, and each of them is rebuilt only when its source files or its sizes change.

## Video

[`out/parking.mp4`](out/parking.mp4) (19.3 s, 1280 × 720, 24 fps) was rendered from the CAD model by
[`animate.py`](animate.py) through `cadanything.render_blender.render_animation`, and it shows the manoeuvre of
statement S11 in the following three steps:
1. The car drives along the aisle past bay 3 and stops.
2. It steers and reverses on an arc of 4800 mm radius (rear axle), so that its rear moves into the bay.
3. It straightens the wheels and reverses 2500 mm until the rear tyres meet the wheel stop in the pose of `build.py`.

The path was obtained from a bicycle model with the stated wheelbase of 2608 mm, so it is a path that a car can drive
([`out/parking_path.png`](out/parking_path.png)). The wheels roll by the distance travelled (tyre diameter 631.9 mm),
and the front wheels steer with Ackermann geometry. The radius of the arc and the speeds are guessed, in order to give
a calm manoeuvre.
