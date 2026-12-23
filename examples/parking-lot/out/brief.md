# What the brief fixed, and what it left open

| parameter | value | evidence | basis | check against known sizes |
|---|---|---|---|---|
| bays | 6 | stated | S1: six bays in one row |  |
| bay_width | 2500 | stated | S2: 2.50 m wide, to line centres | parking_bay_width: typical 2500 (2300-2750), inside the range |
| bay_length | 5000 | stated | S2: 5.00 m long | parking_bay_length: typical 5000 (4800-5500), inside the range |
| access_zone | 1200 | stated | S3: 1.20 m hatched access zone east of bay 1 | access_zone_width: typical 1200 (1200-1500), inside the range |
| aisle_width | 6000 | stated | S4: aisle 6.00 m, two-way | aisle_two_way_90deg: typical 6500 (6000-7000), inside the range |
| line_width | 100 | stated | S5: white thermoplastic lines 100 mm | line_width_bay: typical 100 (75-150), inside the range |
| line_thickness | 3 | typical | thermoplastic_thickness (2-4): thermoplastic road markings |  |
| hatch_angle | 45 | stated | S5: diagonal stripes at 45 deg |  |
| kerb_width | 150 | stated | S6: granite kerb 150 mm wide |  |
| kerb_height | 150 | stated | S6: 150 mm high | kerb_upstand: typical 125 (100-150), inside the range |
| wheel_stop_length | 1800 | stated | S7: wheel stops 1.80 m long | wheel_stop_length: typical 1800 (1500-1830), inside the range |
| wheel_stop_from_kerb | 800 | stated | S7: kerb-side face 0.80 m from the kerb |  |
| wheel_stop_height | 100 | typical | wheel_stop_height (90-150): precast wheel stops |  |
| wheel_stop_depth | 150 | typical | wheel_stop_depth (120-200): precast wheel stops |  |
| planter_size | 1200 | stated | S8: planters 1.20 m square |  |
| planter_height | 600 | stated | S8: 0.60 m high |  |
| lamp_height | 6000 | stated | S9: lamp post 6.0 m, east end of the row, on the verge |  |
| pay_machine_height | 1650 | typical | pay_machine (1500-1800): pay-and-display machines, height |  |
| tyre | 205/55 R16 | stated | S11: 205/55 R16 tyres (tyre catalogues; 205/50 R17 on some trims) |  |
| car_bay | 3 | stated | S11: the car in bay 3, parked backwards against the wheel stop |  |
| car_length | 4275 | stated | S11, manufacturer data (CarExpert, Parkers, CarsGuide); CarsGuide lists 4260 for one variant | c_segment_length: typical 4260 (4150-4400), inside the range |
| car_width | 1773 | stated | S11, manufacturer data (CarExpert, Parkers, CarsGuide), without mirrors | c_segment_width: typical 1800 (1750-1830), inside the range |
| car_height | 1456 | stated | S11, manufacturer data (CarExpert, Parkers, CarsGuide) (1456-1471 by variant) | c_segment_height: typical 1460 (1420-1520), inside the range |
| car_wheelbase | 2608 | stated | S11, manufacturer data (CarExpert, Parkers, CarsGuide): 2608 in every listing | car_wheelbase_compact: typical 2650 (2500-2780), inside the range |
| car_track_front | 1500 | stated | S11, listings differ (1497-1505): 1500 used | c_segment_track: typical 1540 (1480-1600), inside the range |
| car_track_rear | 1505 | stated | S11, listings differ (1501-1510): 1505 used | c_segment_track: typical 1540 (1480-1600), inside the range |
| car_front_overhang | 950 | stated | S11, auto-data.net and automoli.com: front overhang 950, rear 717 (C4 I hatchback, phase II) |  |
| hedge_height | 1000 | stated | S13: clipped hedge 1.0 m high |  |
| hedge_depth | 800 | stated | S13: 0.8 m deep |  |
| facade_from_kerb | 4000 | stated | S14: facade 4.0 m behind the kerb |  |
| facade_height | 7600 | guessed | S14 says two storeys: 2 x 3.4 m + parapet, guessed |  |
| window_size | (1400, 1500) | guessed | S14 says a row of windows per floor: size and count guessed |  |
| asphalt_depth | 60 | guessed | not in the brief (surface course only is modelled) |  |
| verge_width | 1500 | guessed | not in the brief: 'a grass verge' behind the kerb (the hedge stands on its far edge) |  |
| footway_width | 2000 | guessed | not in the brief: the planters 'across the aisle' need somewhere to stand |  |
| tree_height | 3600 | guessed | not in the brief: 'a small tree' |  |
| tree_crown | 2200 | guessed | not in the brief |  |

## Consequences computed from them

- tyre 205/55 R16: outside diameter **631.9 mm** (rim 406.4 mm + 2 x 55 % of 205 mm)
- the rear tyre meets the wheel stop 231 mm behind its axle, so the rear axle stands at y = 3819 mm
- rear bumper to kerb: **464 mm** clear (rear overhang 717 mm)
- front bumper 261 mm inside the bay's front line
- door space beside the car: **314 mm** each side, inside the lines
- row length 16200 mm between the outer line centres
