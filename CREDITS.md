# Credits for the example sources

Every source used in an example is credited here and in its file name, so the credit travels with the file.

| example | file | author | where | licence |
|---|---|---|---|---|
| living-room | `examples/living-room/source/living-room_photo-by-Spacejoy_Unsplash-IH7wPsjwomc.jpg` | Spacejoy | [Unsplash](https://unsplash.com/photos/IH7wPsjwomc) | [Unsplash License](https://unsplash.com/license) |
| workshop | `examples/workshop/source/workshop_photo-by-camera-obscura_Unsplash-v-LAxH7JSzI.jpg` | camera-obscura | [Unsplash](https://unsplash.com/photos/v-LAxH7JSzI) | [Unsplash License](https://unsplash.com/license) |
| open-office | `examples/open-office/source/open-office_photo-by-tiago-ib-machado_Unsplash-IyBA92qZ3_A.jpg` | tiago-ib-machado | [Unsplash](https://unsplash.com/photos/IyBA92qZ3_A) (id from the original file name) | [Unsplash License](https://unsplash.com/license) |
| tiny-house | `examples/tiny-house/source/tiny-house_video-by-Sururi-Ballidag_Pexels.mp4` | Sururi Ballıdağ (@drector) | Pexels (the page number was not in the file given) | [Pexels License](https://www.pexels.com/license/) |
| parking-lot | `examples/parking-lot/description.md` | written for this example | | MIT, with this repository |
| from-drawing | `examples/from-drawing/source/side-bearing_drawing-by-Ralph-Flagg-Windoes_Commons-93571948.pdf` (Supplementary Plate 8, page 75) | Ralph Flagg Windoes, *Shop sketching* (Bruce Publishing, Milwaukee, 1919); scan by the Internet Archive (`shopsketchingcou00wind`) | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Shop_sketching,_a_course_of_problems_for_mechanical_drawing_students_(IA_shopsketchingcou00wind).pdf) | Public domain in the US (PD-US-expired: published 1919); the file is kept unchanged |

The Unsplash and Pexels licenses allow free use, including modification, and do not require credit; we give it
anyway. The
models, renders and drawings in `examples/*/out/` are derived from these sources and are shared under this
repository's MIT licence; the source photos themselves stay under their own licence.

## Tools whose output is kept here

`examples/workshop/data/sam3_outlines.json` holds object outlines written by **SAM 3** (Meta, "Segment Anything Model
3", [facebookresearch/sam3](https://github.com/facebookresearch/sam3), SAM License) from text prompts on the workshop
photo; `examples/open-office/data/` and `examples/tiny-house/data/` hold the same for those sources. No SAM 3 code or weights are included; `skills/cad-anything/scripts/segment_sam3.py` calls an installed copy.

## Licences of the sources

- The Unsplash photos are used under the [Unsplash License](https://unsplash.com/license), which allows commercial
  use and modification; however, it does not allow the photos to be compiled in order to build a similar or competing
  photo service.
- The Pexels video is used under the [Pexels License](https://www.pexels.com/license/), which has the same terms.
- The drawing of 1919 is in the public domain in the US, since it was published before 1930. The death date of its
  author is not known; hence, it may still be protected in countries where the term runs from the author's death.
- The pictures that were used as references for the shape of the car (blueprints and photos) are not included in
  this repository. They are listed with their links in `examples/parking-lot/README.md`.

## Licences of the libraries

The package and its examples depend on the following libraries, read from the metadata of the installed versions
(December 2026):

| library | used for | licence |
|---|---|---|
| CadQuery, OCP | solids, STEP, hidden-line drawings | Apache-2.0 |
| OpenCascade (inside OCP) | the CAD kernel | LGPL-2.1 with the OCCT exception |
| casadi, nlopt, ezdxf, multimethod, vtk (installed with CadQuery) | | LGPL-3.0, MIT, MIT, Apache-2.0, BSD-3 |
| NumPy, SciPy | numerics | BSD-3 |
| OpenCV (headless) | images, lines and contours | Apache-2.0 |
| Pillow | images | MIT-CMU |
| trimesh | meshes and the collision check | MIT |
| matplotlib | drawing sheets and PDF | matplotlib licence (PSF based) |
| pypdfium2 | PDF sources (the drawing example, the README pictures) | Apache-2.0 or BSD-3 |

The optional tools are installed by the user and are not included in this repository:

| tool | used for | licence and conditions |
|---|---|---|
| Blender | renders and videos | GPL. The scripts that run inside Blender (`blender_scene.py`) use its Python API; they are published under MIT, which is compatible with the GPL. Renders belong to the user. |
| imageio-ffmpeg | MP4 encoding | BSD-2 for the wrapper. The FFmpeg binary that it downloads is a GPL build with x264 and x265; it is run as a separate program. H.264 and H.265 may need patent licences in commercial products. |
| pycolmap (COLMAP) | structure from motion | BSD-3 |
| SAM 3 (Meta) | outlines from text prompts | SAM License (November 2025), a royalty-free licence with the conditions of Meta; each user accepts it when the model is downloaded |
| PyTorch (with SAM 3) | | BSD-3 |

No library of the package is under the AGPL. The drawing sheets use DejaVu Sans (Bitstream Vera licence).
