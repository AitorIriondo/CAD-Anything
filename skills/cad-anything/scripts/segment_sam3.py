"""Object outlines from text prompts with SAM 3 (Meta), saved as one JSON that the cadanything code reads.

    python segment_sam3.py photo.jpg outlines.json "pliers" "wrench" "spray can" ... \
        --sam3-repo path/to/sam3 --checkpoint path/to/sam3.pt        (or env SAM3_REPO, SAM3_CHECKPOINT)

Output: {prompt: [{"score", "box": [x0, y0, x1, y1], "area", "contours": [[[x, y], ...], ...]}, ...]} in full-image
pixels. Photos longer than --max-side px (default 3000) are segmented at that size and the outlines scaled back
to full-image pixels, so a 7000 px photo does not fill the GPU; --max-masks keeps the best-scoring detections of each
prompt (default 60). Prompts already in the file are skipped, so a run can be extended with more prompts. SAM 3 needs its own
Python environment with PyTorch and a GPU (about 1 s per prompt on a laptop GPU); it is optional: the examples ship
the JSON it wrote. Specific words work better than general ones ("spray can", "pliers"; "tool" finds the rest),
and an empty result for a word is normal.
"""
import argparse
import json
import os
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo"); ap.add_argument("out"); ap.add_argument("prompts", nargs="+")
    ap.add_argument("--sam3-repo", default=os.environ.get("SAM3_REPO"))
    ap.add_argument("--checkpoint", default=os.environ.get("SAM3_CHECKPOINT"))
    ap.add_argument("--threshold", type=float, default=0.35)
    ap.add_argument("--simplify-px", type=float, default=0.8)
    ap.add_argument("--max-side", type=int, default=3000, help="downscale longer photos to this side for SAM 3 (0 = never)")
    ap.add_argument("--max-masks", type=int, default=60, help="keep at most this many detections per prompt (0 = all)")
    a = ap.parse_args()
    if a.sam3_repo:
        sys.path.insert(0, a.sam3_repo)
    import cv2
    import numpy as np
    import PIL.Image
    import torch
    from sam3.model_builder import build_sam3_image_model
    from sam3.model.sam3_image_processor import Sam3Processor

    t0 = time.time()
    model = build_sam3_image_model(checkpoint_path=a.checkpoint, load_from_HF=a.checkpoint is None)
    proc = Sam3Processor(model, confidence_threshold=a.threshold)
    img = PIL.Image.open(a.photo).convert("RGB")
    k = 1.0                                                   # full-image px per segmented px
    if a.max_side and max(img.size) > a.max_side:
        k = max(img.size) / a.max_side
        img = img.resize((round(img.size[0] / k), round(img.size[1] / k)), PIL.Image.LANCZOS)
        print(f"segmenting at {img.size[0]} x {img.size[1]} (1/{k:.2f} of the photo)", flush=True)
    try:
        res = json.load(open(a.out))
    except (OSError, ValueError):
        res = {}
    with torch.autocast("cuda", dtype=torch.bfloat16):
        state = proc.set_image(img)
        for p in a.prompts:
            if p in res:
                continue
            proc.reset_all_prompts(state)
            o = proc.set_text_prompt(p, state)
            masks = o["masks"][:, 0].cpu().numpy()            # bool on the CPU: full-size float masks fill the GPU
            boxes = o["boxes"].float().cpu().numpy()
            scores = o["scores"].float().cpu().numpy()
            del o["masks_logits"]
            torch.cuda.empty_cache()
            order = np.argsort(-scores)
            if a.max_masks:
                order = order[: a.max_masks]
            dets = []
            for i in order:
                m, b, s = masks[i], boxes[i], scores[i]
                cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cs = [cv2.approxPolyDP(c, a.simplify_px / k, True)[:, 0, :] * k for c in cs if cv2.contourArea(c) * k * k > 40]
                dets.append({"score": round(float(s), 3), "box": [round(float(v) * k, 1) for v in b],
                             "area": int(round(m.sum() * k * k)),
                             "contours": [np.round(c).astype(int).tolist() for c in cs if len(c) >= 3]})
            res[p] = dets
            print(f"{p!r}: {len(dets)} detections", flush=True)
            json.dump(res, open(a.out, "w"), separators=(",", ":"))
    print("done in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
