"""Write the per-chair table of README.md from out/chairs.json (between the table header and the next blank line)."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
rows = json.loads((HERE / "out" / "chairs.json").read_text(encoding="utf-8"))
HEAD = ("| chair | outline box (px) | casters seen | base from | caster fit rms (px) | backrest top error (px) "
        "| place x, y (mm) | turn (deg) | scale | overlap before | overlap after | edges: median px, within 8 px |")
lines = [HEAD, "|" + "---|" * 12]
EDGES = {}
ef = HERE / "out" / "edges.txt"
if ef.exists():
    for ln in ef.read_text(encoding="utf-8").splitlines():
        m_ = re.match(r"\s+(Chair \d+)\s+([0-9.]+)\s+(\d+) %\s+(\d+)", ln)
        if m_:
            EDGES[m_.group(1)] = f"{float(m_.group(2)):.1f}, {m_.group(3)} %"
for c in rows:
    h = c["how"]
    if h.startswith("five-star"):
        base = "five-star fit"
    elif "outline's top as the backrest top" in h:
        base = "outline top as backrest top"
    elif "1 caster" in h or "from 1 caster" in h:
        base = "1 caster"
    elif "place from the backrest top" in h:
        base = "backrest top edge"
    elif h.startswith("no caster seen"):
        base = "lowest point"
    else:
        base = "backrest top"
    mv = re.search(r"moved (\d+) mm out", h)
    if mv:
        base += f" (moved {mv.group(1)} mm out)"
    sc = re.search(r"scaled ([0-9.]+)", h)
    b = c["box"]
    f = lambda v: "" if v is None else f"{v:.1f}"
    lines.append(f"| {c['id']} | {b[0]}-{b[2]} x {b[1]}-{b[3]} | {c['casters']} | {base} | {f(c['caster_rms_px'])} | "
                 f"{f(c['back_top_px'])} | {c['place'][0]:.0f}, {c['place'][1]:.0f} | {c['turn']:.1f} | "
                 f"{sc.group(1) if sc else '1'} | {c['iou_before']:.2f} | {c['iou_after']:.2f} | {EDGES.get(c['id'], 'too small')} |")
p = HERE / "README.md"
t = p.read_text(encoding="utf-8")
i = t.index("| chair | outline box (px)")
j = t.index("\n\n", i)
p.write_text(t[:i] + "\n".join(lines) + t[j:], encoding="utf-8")
print(len(rows), "rows")
