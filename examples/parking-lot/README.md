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

The car carries no badges or logos: no emblem, no chevron-shaped grille bars, no lettering, and blank number plates.

### Sizes: stated by the manufacturer's data

| size | used (mm) | source |
|---|---|---|
| length | 4275 | [CarExpert](https://www.carexpert.com.au/citroen/citroen-c4/2009/dimensions), [Parkers](https://www.parkers.co.uk/citroen/c4/hatchback-2004/16hdi-16v-sx-(0908)-5d/specs/). [CarsGuide](https://www.carsguide.com.au/citroen/c4/car-dimensions/2009) lists 4260 for one variant: the spread is 15 mm |
| width, without mirrors | 1773 | the same listings |
| height | 1456 | the same (1456 to 1471 by variant) |
| wheelbase | 2608 | every listing, also [autoevolution](https://www.autoevolution.com/cars/citroen-c4-hatchback-2008.html) |
| track, front / rear | 1500 / 1505 | listings differ (1497 to 1505 front, 1501 to 1510 rear) |
| tyres | 205/55 R16 | tyre catalogues (205/50 R17 on some trims); outside diameter computed: 631.9 |
| overhangs, front / rear | 917 / 750 | **estimated**: their sum (1667) is known, the split is not published |

### Shape: what is modelled, and where each feature comes from

The shape follows only what the sources describe. Anything else is the generic three-view construction.

| feature | source |
|---|---|
| the five-door's own tail, redesigned for it (not the coupé's) | [Wikipedia](https://en.wikipedia.org/wiki/Citroen_C4), [Auto & Design](https://autodesignmagazine.com/en/2004/12/citroen-c4-nella-cultura-citroen/) |
| a roofline that is "a long, high curve", rounded at the back like the C3's | [Fleet News](https://www.fleetnews.co.uk/cars/reviews/citroen/c4/hatchback-2004/2004/34205/), [GoAuto](https://new.goauto.com.au/future-models/citroen/c4/first-look-c4-is-citroen-rsquo-s-new-golf-beater/2004-03-22/15307.html) |
| swept, boomerang-like headlamps flanking the nose | GoAuto (2004). The 2008 lamps were restyled to echo the C5 ([Parkers](https://parkers.co.uk/citroen/c4/hatchback-2004/used-review)), so the outline is an approximation |
| the 2008 facelift's larger trapezoid grille with a "mouth" below it (drawn **without** the chevrons) | [Wikipedia](https://en.wikipedia.org/wiki/Citroen_C4), [Auto Bild](https://www.autobild.de/artikel/facelift-citroen-c4-2008--734801.html) |
| the front number plate in the new lower bumper | [Autoblog](https://www.autoblog.com/2008/09/18/new-look-citroen-c4-gets-cleaner-petrol-and-diesel-options/) |
| rear lamps: a lower part across the body, an upper part running along the rear window up to the lip of the tailgate | Citroën's description, quoted by [Citroënet](https://www.citroenet.org.uk/passenger-cars/psa/c4/c4-data/c4-07.html) |

Not sourced, so kept generic: the exact window outlines, the slight rise of the waistline toward the rear, the
mirrors, the wheel design (five spokes), and the profile curves between the sourced points.

### How it is built ([`c4.py`](c4.py))

**Body:** its side profile, plan and front section are drawn as splines, and the body is their intersection. The
glasshouse is built the same way. This gives crisp creases and reliable cuts; every boolean is checked and retried.
The car's parts:
- **Glasshouse:** window openings cut from it leave a black roof and pillars. Dark tinted glass fills the windscreen,
  the four side windows, the two quarter windows and the rear screen.
- **Body shell:** a shoulder crease; arches with black lips; a black lower trim.
- **Front:** the trapezoid grille, and the mouth set back 14 mm.
- **Lamps:** clear headlamp lenses over chrome housings. Red rear lamps reach from the body up the side of the rear
  window.
- **Plates:** blank plates in recesses.
- **Shut lines:** dark beads on the surface.
- **Mirrors and handles:** lofted mirror housings on stalks, and door handles.
- **Wheels:** 205/55 R16 tyres with a rounded section, five-spoke rims, brake discs and callipers.
- **Paint:** metallic dark red.

**Measured on the model's tessellation:** length 4280 (5 over the data: the side spline swells at the nose), width
**1773**, height 1453 (3 under), body 135 above the ground. Wheelbase, tracks and tyre are exact by construction.

## What came out

- **17 objects, about 115 parts**, all CadQuery solids in millimetres:
  - **the site:** asphalt, lines and hatching as 3 mm raised solids, chamfered kerbs, the verge and the footway, six
    wheel stops;
  - **planting:** planters with soil and a coping; trees with branches and about 320 leaf clusters each; a clipped
    hedge;
  - **street furniture:** a lamp post and the pay machine;
  - **the building:** a two-storey facade with framed windows;
  - **the car**, as above.
- **[`out/brief.md`](out/brief.md): what the brief fixed and what it left open.** It holds 37 parameters: 25 stated
  (with their statement number or published source), 4 typical, 1 estimated and 7 guessed. Each stated size is checked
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
- **Rear clearance:** the rear bumper (750 mm overhang, estimated) stays **431 mm** clear of the kerb.
- **Front:** the front bumper is 294 mm inside the bay's front line.
- **Door space:** **314 mm** each side between the C4 and the lines ((2500 - 100 - 1773) / 2). That is tight for
  opening doors in 2.50 m bays.

## What is not right yet

- **The car is still a block-out.** Three extruded views cannot give the C4's soft, double-curved surfaces, and the
  window outlines and wheel design are not sourced.
- **Leaves and grass:** the leaves are stylised facets; the grass is a flat colour.
- **Paint:** there is no clear-coat paint kind yet, so the metallic paint is the metal kind at low roughness.
- **Guessed:** the verge, the footway, the asphalt depth, the hatching pitch, the trees, the lamp's arm and head, the
  machine's footprint, and the building's height and windows.

## Run it

```
python examples/parking-lot/build.py       # brief -> brief.md, evidence, check, STEP, GLB, PL-001, PL-002
python examples/parking-lot/render.py      # five views (Blender)
```

The car is cached in `.cache/` and rebuilt only when `c4.py`, `car.py` or its sizes change.

## Video

[`out/parking.mp4`](out/parking.mp4) (19 s, 1280 × 720, 24 fps) shows the manoeuvre of statement S11, rendered from the CAD
model by [`animate.py`](animate.py) through `cadanything.render_blender.render_animation`.
1. The car drives along the aisle past bay 3 and stops.
2. It steers and reverses on an arc of 4800 mm radius (rear axle), so its rear swings into the bay.
3. It straightens the wheels and reverses 2500 mm until the rear tyres meet the wheel stop, the pose of `build.py`.

The path comes from a bicycle model with the stated 2608 mm wheelbase, so it is one a car can drive
([`out/parking_path.png`](out/parking_path.png)). The wheels roll by the distance travelled (tyre diameter 631.9 mm),
and the front wheels steer with Ackermann geometry. The arc radius and the speeds are guessed (a calm manoeuvre).
