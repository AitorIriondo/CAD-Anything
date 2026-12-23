# Tiny house, from an 8.6 second video

![Three frames of the video and the model rendered from the same solved cameras](out/compare.jpg)

*Left: three frames of the video (66, 129, 201). Right: the CAD model rendered from the cameras solved for those
frames.*

| | | |
|---|---|---|
| ![](out/hero_kitchen.jpg) | ![](out/hero_back.jpg) | ![](out/hero_table.jpg) |

*Views the video never had.*

**Source:** [`source/tiny-house_video-by-Sururi-Ballidag_Pexels.mp4`](source/), a video by **Sururi Ballıdağ**
(@drector) on Pexels, under the Pexels License. The video's Pexels page number was not in the file that was given, so
it is not linked here. The author's name is in the file name, so the credit stays with the video.

## What came out

- **44 objects, 357 parts**, CadQuery solids in millimetres, all built from parametric pieces
  (`cadanything.library.interior`, added for this example):
  - **room:** the floor boards; four walls of pine planks on their backing, with the window openings; the gabled
    ceiling of boards with a ridge beam and rafters; the gable window;
  - **kitchen:** the L-shaped kitchen with sage doors, worktops, the sink and swan-neck faucet, a coffee machine,
    wall cabinets, and the tall white unit;
  - **dining:** the dining peninsula with its rounded end, two X-back counter chairs, and three place settings
    (mat, plate, bowl), with amber glasses and candles;
  - **walls:** three wall shelves with their plants and vases, the picture frames, the round wall planter;
  - **light:** the tripod floor lamp and the pendant. The lamp's x comes from its shade's points (x 1787 to 1923 mm),
    and the lamp is moved back where needed, so that its nearest leg stays 20 mm clear of the tall unit. With the
    shipped solution it stands at x 1833 mm (`out/evidence.md`). Before this limit was added, a new solution with a
    3.3 % larger scale put a leg 155 mm into the tall unit.
- `out/tiny-house.step` and `out/tiny-house.glb`. Run `build.py` to make them; they are not kept in the repository.
- [Drawings](out/drawings/) of a chair, the peninsula and the kitchen's end run.
- [`out/evidence.md`](out/evidence.md) says how each object is known, and [`out/check.txt`](out/check.txt) shows
  that nothing floats and nothing cuts into anything. It also lists what the check leaves out. The floor is skipped,
  and 22 objects are exempted from the support test: the shelf wall, the three windows and the ceiling, the three
  shelves with their plants and vases, the pictures, the light switch, the towel and the pendant, and also the sink,
  the faucet and the coffee machine.

## How it was measured

1. **Structure from motion** ([`reconstruct.py`](reconstruct.py), [`cadanything.sfm`](../../skills/cad-anything/scripts/cadanything/sfm.py)). COLMAP (through `pycolmap`) solved every third
   frame:
   - **solved:** all 86 of 86 frames;
   - **points:** 6,855 3D points, seen in 21 frames each on average;
   - **error:** a mean reprojection error of 0.74 px;
   - **lens:** one shared camera with f = 741 px at 1280 × 720, a 22 mm lens on full frame.

   The camera comes in through the door and goes down from 1.37 m to 1.10 m. That vertical sweep gives parallax on
   every horizontal edge.
2. **Up, axes and the floor** ([`measure.py`](measure.py)):
   - **up:** the normal of the counter and dining tops, fitted to their points;
   - **the house's axis:** the biggest wall, which has the shelves. The camera walks in along the house, so when it
     looks along the normal of the plane that was found, that plane is an end wall and the axes are turned by 90°;
   - **the floor:** the plane of the points on the floor boards.
3. **Objects from outlines.**
   - **Outlines:** SAM 3 outlined 35 kinds of things in six frames.
   - **Points of an object:** the 3D points that are the nearest thing inside an outline belong to it (a z-buffer of
     the points). Points of one kind are then grouped into objects by distance.
   - **What this gives:** every object's place and extent in 3D, seen from several frames.
4. **Scale from known sizes.** Each size was measured on the object's own points:

   | reference | measured | its scale against the result |
   |---|---|---|
   | counter height (typical 900 mm) | 922 mm | −1.2 σ |
   | dinner plates (typical 270 mm), from each plate's ellipse and depth | 250 mm | +1.3 σ |
   | wine glasses (typical 205 mm) | 207 mm | −0.1 σ |

   Together: **28.77 mm per unit ± 3.2 %**.
   - **Check kept out of the scale:** the interior width comes out **2413 mm**, inside the 2200 to 2450 mm of a
     house on a road trailer (2550 mm at most outside).
   - **A first try caught by the method:** using the largest plate outlines made the plates an outlier (z −4.4).
     Some outlines join a plate with its placemat, so the plate is now measured from its ellipse.
5. **Colours.** Each part has one colour from frame 129 (`cadanything.colour`):
   - **cast:** the light's cast is measured on the white plates and removed (red ×1.25, blue ×0.77);
   - **exposure:** set so that the plates come out as white china;
   - **light:** the floor lamp, the pendant and the light of the hall around the house, calibrated on three matt
     patches of frame 129.

## How well the model fits the video

**Edges.** The model's edges lie close to the frames' edges (in [`out/edges.txt`](out/edges.txt)):

| frame | median | within 8 px |
|---|---|---|
| 129 | 5.8 px | 59 % |
| 201 | 5.0 px | 64 % |
| 66 | 8.9 px | 49 % |

These are 1280 × 720 frames. In frame 66 the tableware and the plants are the weakest parts.

**Several cameras at once.** The same model sits on all three frames. That is a stronger check than one photo can
give.

## What is not right yet

- **Guessed:**
  - the eave and ridge heights (2300 and 3200 mm, from the top of the wall cabinets' points and the gable window);
  - the rafters;
  - the entrance wall and its door behind the camera;
  - the tall unit's depth.
- **Typical, not measured:**
  - the chairs' seat height (a 650 mm counter chair);
  - the plants and vases on the shelves;
  - the bowl and plate shapes.
- **Missing:** the dark plates of two place settings, the cutlery, the cushions and the small decor.
- **Too strong in the render:** the plank grain.
- **Outside the windows:** the hall is plain light.

## Run it

```
python examples/tiny-house/reconstruct.py   # the video -> data/sfm_new.npz, compared with data/sfm.npz (needs pycolmap)
python examples/tiny-house/measure.py       # -> measurements.json (scale, axes, objects, cameras)
python examples/tiny-house/build.py         # -> STEP, GLB, evidence, check, drawings
python examples/tiny-house/render.py --hero # renders from the video's cameras and new views
```

COLMAP is not deterministic, so every run of `reconstruct.py` gives a slightly different solution. The numbers on this
page come from the shipped `data/sfm.npz`, which `reconstruct.py` keeps unless `--overwrite` is given. By default the
new solution is written to `data/sfm_new.npz`, and its statistics and its scale are printed next to the shipped ones
(`--compare` prints the table again without a new solve). Three new runs on 2026-12-23 gave 6,691, 6,265 and 6,654
points, against 6,855 in the shipped file. The first and the third were measured, with a scale of 29.72 and 29.37 mm
per unit. That is +3.3 % and +2.1 % against 28.77, about one stated uncertainty (± 3.2 %) and less. With the third,
`measure.py` first took an end wall for the house's axis, which the axis test of step 2 now catches, and `build.py`
then reported 0 penetrations, 0 floating and 0 unsupported objects. To build from a new solution, copy `data/sfm_new.npz` over
`data/sfm.npz`; `git checkout examples/tiny-house/data/sfm.npz` brings the shipped one back.
