"""Checks of the C4 body against its design lines and of every part's solid.

    python examples/parking-lot/c4check.py            # -> out/c4check.txt and work/model_lines.json (for the sheet)

1. every part: BRepCheck valid, closed solid(s), positive volume; the count of solids and non-solids;
2. the outlines of the built car (its tessellation, one part at a time, 1 mm) in the side, top, front and rear views
   against the design lines of c4lines.py, as the deviation in mm per line;
3. the window line and the top of the side glass against BELT and DLO_TOP, the lamps against their outlines.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
from cadanything.mesh import triangles                                   # noqa: E402
from cadanything.check import sample                                     # noqa: E402

RNG = np.random.default_rng(0)


def pts(shape, spacing=6.0):
    """Points on the part's surface about every 6 mm (vertices of a 1 mm mesh and points inside its triangles)."""
    V, F = triangles(shape, 1.0, 0.3)
    return sample(V[np.asarray(F)], spacing, RNG) if len(F) else V
import c4lines as L                                                      # noqa: E402
import c4solid as CS                                                     # noqa: E402

BIN = 10.0


def outline(V, ax_u, ax_v, lo, hi, step=BIN, use="max"):
    """Per bin of coordinate u: the max (or min) of coordinate v."""
    u, v = V[:, ax_u], V[:, ax_v]
    k = np.floor((u - lo) / step).astype(int)
    n = int((hi - lo) / step) + 1
    ok = (k >= 0) & (k < n)
    if use == "max":
        tmp = np.full(n, -np.inf); np.maximum.at(tmp, k[ok], v[ok]); out = np.where(np.isfinite(tmp), tmp, np.nan)
    else:
        tmp = np.full(n, np.inf); np.minimum.at(tmp, k[ok], v[ok]); out = np.where(np.isfinite(tmp), tmp, np.nan)
    return lo + (np.arange(n) + 0.5) * step, out


def dev(q, model, ref_tab, mask=None):
    ref = L.f(ref_tab)(q)
    m = np.isfinite(model) & np.isfinite(ref)
    if mask is not None:
        m &= mask
    d = model[m] - ref[m]
    i = int(np.argmax(np.abs(d)))
    return {"mean_abs": round(float(np.mean(np.abs(d))), 1), "p95_abs": round(float(np.percentile(np.abs(d), 95)), 1),
            "max": round(float(d[i]), 1), "at": round(float(q[m][i]))}


def main():
    import build as B
    parts, info = B.car_parts()
    lines = []
    n_sol, n_non, bad = 0, 0, []
    for lb, s, m in parts:
        ss = s.Solids()
        n_sol += len(ss)
        n_non += len(s.Shells()) - sum(len(x.Shells()) for x in ss) + len(s.Faces()) - sum(len(x.Faces()) for x in ss)
        if not CS.valid(s) or CS.vol(s) <= 0 or not ss:
            bad.append(lb)
    lines.append(f"parts {len(parts)}, solids {n_sol}, free shells or faces outside a solid {n_non}, invalid or empty: {bad or 'none'}")
    body = [(lb, s) for lb, s, m in parts if lb.split()[0] in ("body", "glass", "lamp", "trim") and "mirror" not in lb]
    V = np.vstack([pts(s) for _, s in body])
    G = {nm: np.vstack([pts(s, 4.0) for lb, s, m in parts if lb.startswith(nm)]) for nm in
         ("glass front door glass left", "glass rear door glass left", "glass quarter light left", "glass rear quarter glass left",
          "lamp headlamp left", "lamp tail lamp left")}
    q, top = outline(V, 0, 2, -720, 3560)
    _, bot = outline(V, 0, 2, -720, 3560, use="min")
    _, hw = outline(V, 0, 1, -720, 3560)
    zq, few = outline(V, 2, 1, 150, 1460)
    arches = (np.abs(q) < 470) | (np.abs(q - 2608) < 470)
    res = {"side top (roof, glass, bonnet, tail)": dev(q, top, L.SIDE_TOP),
           "side bottom (outside the arches and the last 10 mm)": dev(q, bot, L.SIDE_BOT, ~arches & (q > -707) & (q < 3548)),
           "plan, widest": dev(q, hw, L.PLAN_MAX, (q > -717) & (q < 3557)),
           "front elevation, body (320-920)": dev(zq, few, L.FRONT_ELEV, (zq >= 320) & (zq < 920)),
           "rear elevation, body (300-860)": dev(zq, few, L.REAR_ELEV, (zq >= 300) & (zq < 860)),
           "front elevation, glasshouse (1160-1440)": dev(zq, few, L.FRONT_ELEV, (zq > 1160) & (zq < 1440)),
           "rear elevation, glasshouse (1140-1420)": dev(zq, few, L.REAR_ELEV, (zq > 1140) & (zq < 1420))}
    # window line and side glass top (left side glasses in the side view)
    Gs = np.vstack([G[k] for k in G if k.startswith("glass")])
    gq, gbot = outline(Gs, 0, 2, -210, 2330, use="min")
    _, gtop = outline(Gs, 0, 2, -210, 2330)
    res["belt (lower edge of the side glass)"] = dev(gq, gbot, L.BELT, gq > -50)
    res["top of the side glass (DLO)"] = dev(gq, gtop, L.DLO_TOP)
    for nm, key, ref in (("headlamp, side view", "lamp headlamp left", L.HEADLAMP_SIDE), ("tail lamp, side view", "lamp tail lamp left", L.TAIL_LAMP_SIDE)):
        P = G[key]
        r = np.array(ref)
        res[nm + " (extent x, z: model / reference)"] = {"x": [round(P[:, 0].min()), round(P[:, 0].max()), int(r[:, 0].min()), int(r[:, 0].max())],
                                                        "z": [round(P[:, 2].min()), round(P[:, 2].max()), int(r[:, 1].min()), int(r[:, 1].max())]}
    lines.append("deviation of the model from the design lines (mm; model minus line):")
    for k, v in res.items():
        lines.append(f"  {k}: {v}")
    meas = info["measured"]
    lines.append("sizes on the mesh: " + ", ".join(f"{k} {v:.1f}" for k, v in meas.items()))
    lines.append(f"interior parts trimmed to the inner skin: {info.get('interior_trimmed')}")
    txt = "\n".join(lines)
    print(txt)
    (HERE / "out" / "c4check.txt").write_text(txt + "\n", encoding="utf-8")
    ok = np.isfinite(top) & np.isfinite(bot)
    model = {"side": [list(zip(q[ok].tolist(), top[ok].tolist())), list(zip(q[ok].tolist(), bot[ok].tolist()))],
             "top": [list(zip(q[np.isfinite(hw)].tolist(), hw[np.isfinite(hw)].tolist())),
                     list(zip(q[np.isfinite(hw)].tolist(), (-hw[np.isfinite(hw)]).tolist()))],
             "front": [list(zip(few[np.isfinite(few)].tolist(), zq[np.isfinite(few)].tolist())),
                       list(zip((-few[np.isfinite(few)]).tolist(), zq[np.isfinite(few)].tolist()))]}
    model["rear"] = model["front"]
    model["glass"] = [list(zip(gq[np.isfinite(gbot)].tolist(), gbot[np.isfinite(gbot)].tolist())),
                      list(zip(gq[np.isfinite(gtop)].tolist(), gtop[np.isfinite(gtop)].tolist()))]
    out = HERE.parents[1] / "work" / "model_lines.json"
    if out.parent.exists():
        out.write_text(json.dumps(model))


if __name__ == "__main__":
    main()
