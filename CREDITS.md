# Credits for the example sources

Every source used in an example is credited here and in its file name, so the credit travels with the file.

| example | file | author | where | licence |
|---|---|---|---|---|
| living-room | `examples/living-room/source/living-room_photo-by-Spacejoy_Unsplash-IH7wPsjwomc.jpg` | Spacejoy | [Unsplash](https://unsplash.com/photos/IH7wPsjwomc) | [Unsplash License](https://unsplash.com/license) |
| workshop | `examples/workshop/source/workshop_photo-by-camera-obscura_Unsplash-v-LAxH7JSzI.jpg` | camera-obscura | [Unsplash](https://unsplash.com/photos/v-LAxH7JSzI) | [Unsplash License](https://unsplash.com/license) |

The Unsplash License allows free use, including modification, and does not require credit; we give it anyway. The
models, renders and drawings in `examples/*/out/` are derived from these sources and are shared under this
repository's MIT licence; the source photos themselves stay under their own licence.

## Tools whose output is kept here

`examples/workshop/data/sam3_outlines.json` holds object outlines written by **SAM 3** (Meta, "Segment Anything Model
3", [facebookresearch/sam3](https://github.com/facebookresearch/sam3), SAM License) from text prompts on the workshop
photo. No SAM 3 code or weights are included; `skills/cad-anything/scripts/segment_sam3.py` calls an installed copy.
