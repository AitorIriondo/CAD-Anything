# Tiny house from a video of 8.6 s

![Three frames of the video and the model rendered from the same solved cameras](out/compare.jpg)

*Three frames of the video (66, 129, 201) are shown on the left, and the CAD model rendered from the cameras solved
for those frames is shown on the right.*

| | | |
|---|---|---|
| ![](out/hero_kitchen.jpg) | ![](out/hero_back.jpg) | ![](out/hero_table.jpg) |

*The model is also rendered from three views that the video never had.*

The source is [`source/tiny-house_video-by-Sururi-Ballidag_Pexels.mp4`](source/), a video by **Sururi Ballıdağ**
(@drector) on Pexels under the Pexels License. The number of the Pexels page of the video was not in the file that
was given, so the page is not linked here. The name of the author is in the file name, so the credit stays with the
video.

## Results

- The model consists of **44 objects and 357 parts**, which are CadQuery solids in millimetres built from parametric
  pieces (`cadanything.library.interior`, added for this example), and it contains the following groups:
  - The room consists of the floor boards, four walls of pine planks on their backing with the window openings, the
    gabled ceiling of boards with a ridge beam and rafters, and the gable window.
  - The kitchen is L-shaped with sage doors, worktops, the sink and a swan-neck faucet, a coffee machine, wall
    cabinets and the tall white unit.
  - The dining area consists of the dining peninsula with its rounded end, two X-back counter chairs and three place
    settings (mat, plate, bowl), with amber glasses and candles.
  - On the walls, there are three wall shelves with their plants and vases, the picture frames and the round wall
    planter.
  - The lights are the tripod floor lamp and the pendant. The x position of the lamp is obtained from the points of
    its shade (x 1787 to 1923 mm), and the lamp is moved back where needed, so that its nearest leg stays 20 mm clear
    of the tall unit. With the shipped solution, it stands at x 1833 mm (`out/evidence.md`). Before this limit was
    added, a new solution with a 3.3 % larger scale put a leg 155 mm into the tall unit.
- The files `out/tiny-house.step` and `out/tiny-house.glb` are made by running `build.py`, and they are not kept in
  the repository.
- [Drawings](out/drawings/) are made of a chair, the peninsula and the end run of the kitchen.
- [`out/evidence.md`](out/evidence.md) states how each object is known, and [`out/check.txt`](out/check.txt) shows
  that nothing floats and nothing cuts into anything. The check file also lists what the check leaves out. The
  floor is skipped, and 22 objects are exempted from the support test, i.e. the shelf wall, the three windows and the
  ceiling, the three shelves with their plants and vases, the pictures, the light switch, the towel and the pendant,
  as well as the sink, the faucet and the coffee machine.

## Measurement

1. Structure from motion was performed by using COLMAP (through `pycolmap`) on every third frame
   ([`reconstruct.py`](reconstruct.py), [`cadanything.sfm`](../../skills/cad-anything/scripts/cadanything/sfm.py)),
   and all 86 of the 86 frames were solved. The solution has 6,855 3D points, which are seen in 21 frames each on
   average, and a mean reprojection error of 0.74 px. One shared camera was obtained with f = 741 px at 1280 × 720,
   which corresponds to a 22 mm lens on full frame. The camera comes in through the door and goes down from 1.37 m
   to 1.10 m, and this vertical movement gives parallax on every horizontal edge.
2. The up direction, the axes and the floor were obtained in [`measure.py`](measure.py) in the following way:
   - The up direction is the normal of the counter and dining tops, fitted to their points.
   - The axis of the house is given by the biggest wall, which has the shelves. The camera walks in along the house,
     so when the camera looks along the normal of the plane that was found, that plane is an end wall and the axes
     are turned by 90°.
   - The floor is the plane of the points on the floor boards.
3. In order to obtain the objects from outlines, SAM 3 outlined 35 kinds of things in six frames, and the 3D points that
   are the nearest thing inside an outline were assigned to that outline (a z-buffer of the points). The points of
   one kind were then grouped into objects by distance, which gives the place and the extent in 3D of every object,
   seen from several frames.
4. The scale was obtained from known sizes, and each size was measured on the points of the object itself, as
   presented in the following table.

   | reference | measured | its scale against the result |
   |---|---|---|
   | counter height (typical 900 mm) | 922 mm | −1.2 σ |
   | dinner plates (typical 270 mm), from each plate's ellipse and depth | 250 mm | +1.3 σ |
   | wine glasses (typical 205 mm) | 207 mm | −0.1 σ |

   Together, the three references give **28.77 mm per unit ± 3.2 %**. The interior width was kept out of the scale
   as a check, and it comes out as **2413 mm**, which is inside the range of 2200 to 2450 mm of a house on a road
   trailer (2550 mm at most outside). In a first try, the largest plate outlines were used, and the method caught the
   plates as an outlier (z −4.4). Since some outlines join a plate with its placemat, each plate is now measured from
   its ellipse.
5. Each part has one color, which is taken from frame 129 (`cadanything.colour`) in the following way:
   - The cast of the light is measured on the white plates and removed (red ×1.25, blue ×0.77).
   - The exposure is set so that the plates come out as white china.
   - The light of the floor lamp, the pendant and the hall around the house is calibrated on three matt patches of
     frame 129.

## Fit of the model to the video

The edges of the model were compared with the edges of the frames, and the results in
[`out/edges.txt`](out/edges.txt) are presented in the following table.

| frame | median | within 8 px |
|---|---|---|
| 129 | 5.8 px | 59 % |
| 201 | 5.0 px | 64 % |
| 66 | 8.9 px | 49 % |

The frames have 1280 × 720 px, and in frame 66 the tableware and the plants are the weakest parts. The same model was
compared with all three frames, each seen from its own solved camera.

## Limits

- The eave and ridge heights (2300 and 3200 mm, from the top of the points of the wall cabinets and from the gable
  window), the rafters, the entrance wall with its door behind the camera and the depth of the tall unit are
  guessed.
- The seat height of the chairs (a 650 mm counter chair), the plants and vases on the shelves and the shapes of the
  bowls and plates are typical, and they were not measured.
- The dark plates of two place settings, the cutlery, the cushions and the small decor are missing.
- The grain of the planks is too strong in the render.
- Outside the windows, the hall is rendered as plain light.

## Running the example

```
python examples/tiny-house/reconstruct.py   # the video -> data/sfm_new.npz, compared with data/sfm.npz (needs pycolmap)
python examples/tiny-house/measure.py       # -> measurements.json (scale, axes, objects, cameras)
python examples/tiny-house/build.py         # -> STEP, GLB, evidence, check, drawings
python examples/tiny-house/render.py --hero # renders from the video's cameras and new views
```

COLMAP is not deterministic, so every run of `reconstruct.py` gives a slightly different solution. The numbers on
this page come from the shipped `data/sfm.npz`, which `reconstruct.py` keeps unless `--overwrite` is given. Without
that option, the new solution is written to `data/sfm_new.npz`, and its statistics and its scale are printed next to
the shipped ones (`--compare` prints the table again without a new solve). Three new runs on 2026-12-23 gave 6,691,
6,265 and 6,654 points, against 6,855 in the shipped file. The first and the third runs were measured, with a scale
of 29.72 and 29.37 mm per unit, i.e. +3.3 % and +2.1 % against 28.77, which is about one stated uncertainty
(± 3.2 %) and less. With the third run, `measure.py` first took an end wall for the axis of the house, which the axis
test of step 2 now catches, and `build.py` then reported 0 penetrations, 0 floating objects and 0 unsupported
objects. In order to build from a new solution, `data/sfm_new.npz` is copied over `data/sfm.npz`, and
`git checkout examples/tiny-house/data/sfm.npz` brings the shipped one back.
