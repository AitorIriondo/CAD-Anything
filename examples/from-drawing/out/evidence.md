# Evidence for every size

| size | inch | mm | status | basis |
|---|---|---|---|---|
| width | 8.0000 | 203.20 | stated | F5 8 |
| hole_x | 2.5000 | 63.50 | stated | F2/F3 2 1/2 from the centre line (and F1/F4 1 1/2 to the edges) |
| hole_y | 3.3125 | 84.14 | stated | F6/F7 3 5/16 from the centre line |
| hole_d | 0.6875 | 17.46 | stated | note ALL HOLES 11/16 D |
| boss_r | 0.7500 | 19.05 | stated | F12 3/4 R |
| flange_t | 0.3750 | 9.52 | stated | S7 3/8 |
| boss_t | 0.5000 | 12.70 | stated | S8 1/2 |
| lobe_r | 1.5000 | 38.10 | stated | F13 1 1/2 R |
| lobe_end | 1.2500 | 31.75 | stated | F8/F9 1 1/4 from the hole centre to the end |
| depth | 2.5000 | 63.50 | stated | S6 2 1/2 |
| box_h | 3.7500 | 95.25 | stated | F10 3 3/4 |
| face_h | 3.5000 | 88.90 | stated | F11 3 1/2, read as the flat of the bearing face |
| r_top | 24.0000 | 609.60 | stated | F14 24 R |
| wall | 0.3750 | 9.52 | stated | S9, S10, S11, A1 3/8 |
| rib_t | 0.3750 | 9.52 | stated | S12 3/8 |
| rib_back | 1.0000 | 25.40 | stated | A2 1 from the inside of the front wall |
| rib_r | 7.0000 | 177.80 | stated | A3 7 R |
| corner_r | 0.3750 | 9.52 | stated | A4 3/8 R, the outer corners of the box in plan |
| end_wall | 0.3750 | 9.52 | estimated | the end walls of the box are not dimensioned; drawn as thick as the others (0.40 in in A-B) |
| box_y | 0.0000 | 0.00 | estimated | the box is not located in y; drawn centred on the centre line (0.03 in off) |
| plan_r | 0.3750 | 9.52 | estimated | corners of the box in the front view are not dimensioned; drawn about 0.3 in |
| pocket_r | 0.2500 | 6.35 | estimated | corners of the pockets (hidden lines) are not dimensioned |
| bot_concentric |  |  | estimated | only the upper edge has a radius; the lower edge is drawn concentric with it (20 3/4 R drawn) |
| open_back |  |  | estimated | no plate behind the pockets: the back is not hatched in either section |

Derived from the written sizes:

- `lobe_shift` = 0.2500 in (6.35 mm): lobe arc centre toward the box (1 1/2 R - 1 1/4)
- `side_check` = 0.0000 in (0.00 mm): hole x + lobe R - half width: 0 means the lobe arc is tangent to the straight side
- `edge_r` = 0.1250 in (3.17 mm): round on the bearing face's long edges ((3 3/4 - 3 1/2) / 2)
- `r_bot` = 20.2500 in (514.35 mm): radius of the box's lower edge (24 - 3 3/4)
- `notch_r` = 1.2051 in (30.61 mm): radius of the notch arcs (tangent to the lobes, meeting at the box edge on the centre line)
- `rib_back_z` = 1.1250 in (28.57 mm): z of the rib's back edge on the centre line
