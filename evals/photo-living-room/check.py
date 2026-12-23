"""Grade a photo run: measurements.json with a camera height within 5 % of the shipped example's, every hold-out
check passing, and a STEP whose objects neither penetrate each other nor float (cadanything.check)."""
import re

from common import ROOT, Verdict, model_from_step, read_json

EXAMPLE = ROOT / "examples" / "living-room"
SCALE_TOL = 0.05


def grade(out):
    v = Verdict("photo-living-room")
    mj = out / "measurements.json"
    if not v.check("measurements.json exists", mj.exists(), str(mj)):
        return v
    m, ref = read_json(mj), read_json(EXAMPLE / "measurements.json")
    H, H0 = m.get("camera", {}).get("height_mm"), ref["camera"]["height_mm"]
    v.check("camera height within 5 % of the example", H is not None and abs(H / H0 - 1) <= SCALE_TOL,
            f"{H if H is None else round(H)} mm vs {H0:.0f} mm")
    text = "\n".join(str(m.get(k, "")) for k in ("scale_H", "scale_f"))
    n_pass, n_fail = len(re.findall(r"\*\*passes\*\*", text)), len(re.findall(r"\*\*FAILS\*\*", text))
    v.check("hold-out checks pass", n_pass >= 1 and n_fail == 0, f"{n_pass} pass, {n_fail} fail")
    steps = sorted(out.glob("*.step"))
    if not v.check("a STEP exists", bool(steps)):
        return v
    from cadanything.check import check
    rep = check(model_from_step(steps[0]), skip=r"^(Room|Floor|Kitchen)",
                wall_mounted=r"(Mirror|Planter shelf|String of pearls|Shelf banana)",
                allow=[("String of pearls", "Planter shelf"), ("Shelf banana plant", "Planter shelf")])
    v.check("0 penetrations", len(rep["penetrations"]) == 0, f"{len(rep['penetrations'])} pairs")
    v.check("0 floating", len(rep["floating"]) == 0, f"{len(rep['floating'])} objects")
    return v
