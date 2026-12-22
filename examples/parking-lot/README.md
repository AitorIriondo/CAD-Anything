# Parking lot, from a text description

![The lot from above the south-west corner](out/hero_overview.jpg)

| | |
|---|---|
| ![](out/hero_car.jpg) | ![](out/hero_aisle.jpg) |

*Rendered in Blender (Cycles, 192 samples) under a soft sun and a sky. There is no photo and no drawing: the only
source is the brief in [`description.md`](description.md).*

## The source

A facility manager's brief of fourteen numbered statements (S1 to S14). It gives the following:
- the bays: six of them, 2.50 × 5.00 m, the first one accessible with a 1.20 m hatched zone;
- the 6.00 m aisle and the 100 mm lines;
- a 150 × 150 mm kerb, and wheel stops 1.80 m long set 0.80 m from it;
- three planters 1.20 m square and 0.60 m high;
- a 6.0 m lamp post and a pay machine;
- a hedge 1.0 m high and 0.8 m deep;
- the building's facade, 4.0 m behind the kerb;
- a compact hatchback on 205/55 R16 tyres, parked backwards in bay 3.

It says nothing about the car's size, the trees, the verge, the footway, the building's height or its windows.

## What came out

- **17 objects, 111 parts**, all CadQuery solids in millimetres:
  - **the site:** the asphalt, the lines and the hatching as 3 mm raised solids, chamfered granite kerbs, the verge and
    the footway, six wheel stops;
  - **planting:** planters with soil and a coping; trees with a trunk, five or six branches and about 320 leaf
    clusters each; a hedge of clipped leaf clusters;
  - **street furniture:** a lamp post with its arm and head, and the pay machine;
  - **the building:** a two-storey rendered facade with framed windows and sills;
  - **the car:** a generic five-door hatchback (below). It is not a copy of any make, and no person is modelled.
- `out/parking-lot.step` (107 MB, mostly leaves) and `out/parking-lot.glb` (4 MB). Run `build.py` to make them;
  they are not kept in the repository.
- **[`out/brief.md`](out/brief.md): what the brief fixed and what it left open.** It holds 36 parameters: 19 stated
  (each with its statement number), 10 typical (with the range and source of the known size) and 7 guessed.
- [`out/evidence.md`](out/evidence.md), per object: 10 stated, 2 typical, 5 guessed.
- [`out/check.txt`](out/check.txt): 0 penetrations, 0 floating, 0 unsupported. The trunks rooted in the planters'
  soil are listed as allowed contacts.
- Drawings:
  - [PL-001](out/drawings/PL-001_layout.pdf): the layout at 1:100 on A3. Every stated size is dimensioned and tagged
    with its statement number.
  - [PL-002](out/drawings/PL-002_car.pdf): the car at 1:25. Side, front, rear and top views, with the sizes measured
    on the model.

## The car

The car is built the way a designer blocks a car out: its side profile, plan and front section are drawn as splines,
and the body is their intersection. The glasshouse is built the same way, with its own three views. This gives crisp
creases and flat flanks, and every later cut is reliable. The car's parts:
- **Glasshouse:** the window openings are cut from it, leaving a black roof and A, B and C pillars, with tinted glass in
  the windscreen, the four side windows and the rear screen.
- **Body shell:** a shoulder crease; arches cut as circles with black 20 mm lips; a black lower trim and sills.
- **Front:** a grille and a lower intake set back 12 mm.
- **Lamps:** each has a clear or red lens over a chrome or red housing.
- **Plates:** blank plates in 10 mm recesses.
- **Shut lines:** thin dark beads laid on the surface for the doors, the sills, the bonnet and the tailgate.
- **Mirrors and handles:** mirrors on stalks, and door handles.
- **Wheels:** tyres with a rounded section, five-spoke rims with hub and cap, brake discs and callipers.
- **Paint:** solid red under a clear coat.

Its sizes are typical for the class: length 4260, width 1800, height 1460, wheelbase 2650 and track 1560 mm. The
tyre comes from the stated code. **Measured on the model's tessellation, the car is 4265 mm long, 1800 mm wide
(2310 mm over the mirrors) and 1456 mm high, with the body 140 mm above the ground.** The length is 5 mm over: the
side spline swells past its end points. Wheelbase, track and tyre are exact by construction.

## Ground truth without a photo: the brief against known sizes

A brief can ask for something unusual, so every stated size that the known-size catalogue covers is checked against
it. The check only reports; it never changes a stated size.

| stated | catalogue | result |
|---|---|---|
| bay 2500 wide (S2) | `parking_bay_width` 2300-2750 | inside |
| bay 5000 long (S2) | `parking_bay_length` 4800-5500 | inside |
| access zone 1200 (S3) | 1200-1500 | inside, at the lower limit |
| aisle 6000, two-way (S4) | 6000-7000 for 90° bays | inside, at the lower limit |
| lines 100 (S5) | 75-150 | inside |
| kerb 150 high (S6) | 100-150 | inside, at the upper limit |
| wheel stop 1800 (S7) | 1500-1830 | inside |

## Consequences the brief did not spell out, computed

- **Tyres:** 205/55 R16 → outside diameter **631.9 mm** (406.4 mm rim + 2 × 112.75 mm sidewall).
- **Where the car stands:** backwards against the 100 mm wheel stop, the rear tyre touches the stop's top edge 231 mm
  behind its axle. The rear axle therefore stands 3819 mm from the bays' front line.
- **Rear clearance:** with the typical 730 mm rear overhang, the rear bumper stays **451 mm** clear of the kerb.
- **Front:** the front bumper is 289 mm inside the bay's front line.
- **Door space:** 300 mm each side between the car and the lines (2500 - 100 - 1800 = 600 mm, split in two). That is
  tight for opening doors, which a designer would want to know before choosing 2.50 m bays.
- **The row:** 16.2 m between the outer line centres.

## What is not right yet

- **The car is generic and a little boxy,** because three straight-extruded views give a slab-sided body. A fourth
  view, or lofted sections between them, would round the corners.
- **Leaves and grass:** the leaves are faceted clusters, a stylised look rather than botanical detail. The grass is a
  flat colour.
- **Guessed:** the verge (1.5 m), the footway (2.0 m), the asphalt depth, the hatching pitch, the trees' size, the
  lamp's arm and head, the machine's footprint, and the building's height and windows. The brief does not give them.

## Run it

```
python examples/parking-lot/build.py       # the brief -> brief.md, evidence, check, STEP, GLB, PL-001, PL-002
python examples/parking-lot/render.py      # three views (Blender, sun and sky, 1600 x 1100, 192 samples)
python examples/parking-lot/plan.py        # PL-001 only
python examples/parking-lot/cardrawing.py  # PL-002 only
```

The car is cached in `.cache/` and rebuilt only when `car.py` or its parameters change.
