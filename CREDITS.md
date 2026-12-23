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
