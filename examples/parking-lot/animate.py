"""Parking lot: a video of the car parking backwards into its bay (statement S11 of the brief).

    python examples/parking-lot/animate.py [--quick] [--fps 24] [--samples 48]

The manoeuvre is planned with a bicycle model (rear axle, wheelbase 2608 mm), so the path is one a car can drive:
1. drive along the aisle past the bay and stop,
2. steer and reverse on an arc of radius R, which swings the rear into the bay (a quarter turn),
3. straighten the wheels and reverse straight in until the rear tyres meet the wheel stop (the pose of build.py).
The wheels roll by the distance travelled (tyre 205/55 R16) and the front wheels steer with Ackermann geometry.
-> out/parking.mp4 (and out/parking_path.png, the plan of the path)
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import build as B                                                     # noqa: E402
import render as RN                                                   # noqa: E402
from cadanything.render_blender import render_animation, Light        # noqa: E402

OUT = HERE / "out"
R_TURN = 4800.0          # rear-axle radius of the reversing arc (a C4 turns tighter; a calm manoeuvre, guessed)
D_STRAIGHT = 2500.0      # straight reverse into the bay after the arc
RUN_IN = 9000.0          # forward run along the aisle before the bay


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def plan(fps):
    """Per frame: rear axle (x, y), heading (rad), front steer (rad, + = left), signed distance travelled (mm)."""
    xb, yF = B.BAY_X[B.CAR_BAY - 1], B.INFO["axle_y"]
    yE = yF - D_STRAIGHT
    S = np.array([xb + R_TURN, yE - R_TURN])               # where the reverse arc starts (heading +x)
    C = np.array([xb + R_TURN, yE])                        # the arc's centre (to the right of the reversing car)
    L = B.CAR_WB
    delta = math.atan(L / R_TURN)                          # the turning centre C is on the car's left: steer left
    seq = []

    def hold(sec, x, y, th, st, s):
        for _ in range(int(round(sec * fps))):
            seq.append((x, y, th, st, s))

    # 1. forward along the aisle, ease in and out
    x0 = S[0] - RUN_IN
    n = int(6.0 * fps)
    for k in range(n):
        u = smooth(k / (n - 1))
        seq.append((x0 + u * RUN_IN, S[1], 0.0, 0.0, u * RUN_IN))
    s_tot = RUN_IN
    hold(0.6, S[0], S[1], 0.0, 0.0, s_tot)
    # steer while standing
    n = int(0.9 * fps)
    for k in range(n):
        seq.append((S[0], S[1], 0.0, delta * smooth(k / (n - 1)), s_tot))
    # 2. reverse along the arc: the rear axle turns about C from the angle -90 deg (point S) to 180 deg (point E)
    arc = R_TURN * math.pi / 2
    n = int(6.5 * fps)
    for k in range(n):
        u = smooth(k / (n - 1))
        a = -math.pi / 2 - u * math.pi / 2                 # angle of the axle about C
        x, y = C[0] + R_TURN * math.cos(a), C[1] + R_TURN * math.sin(a)
        th = -u * math.pi / 2                              # heading turns from +x to -y (nose toward the aisle)
        seq.append((x, y, th, delta, s_tot - u * arc))
    s_tot -= arc
    # straighten while standing
    n = int(0.9 * fps)
    for k in range(n):
        seq.append((xb, yE, -math.pi / 2, delta * (1 - smooth(k / (n - 1))), s_tot))
    # 3. straight back against the wheel stop
    n = int(3.0 * fps)
    for k in range(n):
        u = smooth(k / (n - 1))
        seq.append((xb, yE + u * D_STRAIGHT, -math.pi / 2, 0.0, s_tot - u * D_STRAIGHT))
    s_tot -= D_STRAIGHT
    hold(1.5, xb, yF, -math.pi / 2, 0.0, s_tot)
    return seq


def T(x=0.0, y=0.0, z=0.0):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M


def Rz(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[:2, :2] = [[c, -s], [s, c]]; return M


def Ry(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c; return M


def tracks(seq, wheel_labels):
    """Body: pose(frame) @ pose(parked)^-1. Wheels: the same, with steer about their vertical axis and roll about
    their axle, in the car's own frame (x forward, y left, origin on the rear axle)."""
    xb, yF = B.BAY_X[B.CAR_BAY - 1], B.INFO["axle_y"]
    P0i = np.linalg.inv(T(xb, yF) @ Rz(-math.pi / 2))
    Rw = B.INFO["tyre_d"] / 2
    L, tf, tr = B.CAR_WB, B.CAR_TRF, B.CAR_TRR
    body, wheels = [], {k: [] for k in wheel_labels}
    for x, y, th, st, s in seq:
        P = T(x, y) @ Rz(th)
        body.append(P @ P0i)
        for lab in wheel_labels:
            front = " front " in lab
            left = lab.endswith("left")
            cx, cy = (L if front else 0.0), (1 if left else -1) * (tf if front else tr) / 2
            steer = 0.0
            if front and abs(st) > 1e-6:                   # Ackermann: the inner wheel turns more
                R = L / math.tan(st)                       # signed turning radius of the rear axle (+ = left)
                steer = math.atan(L / (R - cy))
            spin = 0.0 if "calliper" in lab else s / Rw
            W = T(cx, cy, Rw) @ Rz(steer) @ Ry(spin) @ T(-cx, -cy, -Rw)
            wheels[lab].append(P @ W @ P0i)
    return body, wheels


def plot(seq):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xs, ys = [p[0] for p in seq], [p[1] for p in seq]
    fig, ax = plt.subplots(figsize=(8, 5))
    for xl in B.LINES_X:
        ax.plot([xl, xl], [0, B.BAY_L], color="0.6", lw=1)
    ax.plot([B.LINES_X[0], B.LINES_X[-1]], [B.KERB_Y, B.KERB_Y], color="k", lw=2)
    ax.axhspan(-B.AISLE, 0, color="0.92")
    ax.plot(xs, ys, color="C3", lw=2, label="rear axle centre")
    for p in seq[::24]:
        x, y, th = p[0], p[1], p[2]
        ax.arrow(x, y, 600 * math.cos(th), 600 * math.sin(th), head_width=180, color="C0")
    ax.set_aspect("equal"); ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.legend(loc="lower right")
    ax.set_title(f"Reversing into bay {B.CAR_BAY}: arc radius {R_TURN:.0f} mm, then {D_STRAIGHT:.0f} mm straight")
    fig.tight_layout(); fig.savefig(OUT / "parking_path.png", dpi=120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--samples", type=int, default=24)
    a = ap.parse_args()
    fps = 12 if a.quick else a.fps
    m = B.build()
    seq = plan(fps)
    plot(seq)
    wheel_labels = sorted({p.label for p in m.parts if p.object == "Car" and any(
        p.label.startswith(f"Car | {w} ") for w in ("tyre", "rim", "cap", "brake disc", "calliper"))})
    body, wheels = tracks(seq, wheel_labels)
    tr = {"Car": body, **wheels}
    xb = B.BAY_X[B.CAR_BAY - 1]
    cam = []
    for x, y, th, st, s in seq:                            # along the aisle from the east, raised: no tree in the way
        tx, ty = 0.5 * x + 0.5 * (xb + 1500), 0.5 * y + 0.5 * 600
        cam.append({"location_mm": (xb + 15500, -4300, 4300), "target_mm": (tx, ty, 500), "lens": 30})
    world = {"kind": "sky", "sun_elevation_deg": RN.SUN[0], "sun_rotation_deg": RN.SUN[1], "strength": 0.28}
    lights = [Light.sun(RN.SUN, 2.6, rgb=(255, 244, 228), angle_deg=3.0)]
    floor = {"size_mm": 80000, "z_mm": -5, "centre_mm": (8000, 0), "material": "grass"}
    size = (640, 360) if a.quick else (1280, 720)
    out = render_animation(m, OUT / ("parking_quick.mp4" if a.quick else "parking.mp4"), tracks=tr, camera_path=cam, fps=fps,
                           lights=lights, world=world, size=size, samples=12 if a.quick else a.samples, floor=floor,
                           view_transform="AgX", look="Medium High Contrast", exposure=-0.4)
    print(out, f"{len(seq)} frames, {len(seq) / fps:.1f} s; wheels animated: {len(wheel_labels)} parts")


if __name__ == "__main__":
    main()
