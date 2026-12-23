"""Design lines of the 2009 Citroën C4 five-door (first generation, phase 2), in mm, as numeric curves.

    import c4lines as L
    L.f(L.SIDE_TOP)(1000.0)          # roof height at x = 1000

Frame: x forward, y to the left, z up, origin on the ground under the rear axle (the car's frame in build.py).

Sources (README, "References used for the shape"):
  BP   the five-door blueprint of getoutlines.com ("2004 Citroen C4 5-door Hatchback", free raster, side, front, top
       and rear views; the body shell is the same on the phase 2 car, the front bumper and lamps are not). Its side
       view is scaled to the wheelbase (2608 mm = 437 px, 5.968 mm/px) with the overhangs stretched to the published
       ones (front 950, rear 717 mm: auto-data.net, automoli.com); its plan and front views are 2 % wide against the
       published 1773 mm and are scaled by 1773/1808. Silhouettes are traced from the drawing by machine
       (work/bp_curves.py), the other lines are read off a 10 px grid (about 6 mm a pixel).
  PH   phase 2 photographs on Wikimedia Commons (front, rear, three-quarter, side), for what the 2004 blueprint
       does not show: the facelift bumper with its big trapezoid intake, the chrome double chevron that runs into
       the headlamps, the fog lamp pods. Sizes there are proportions of the blueprint's headlamps and width.
  IPS  the earlier primitive C4 of the his-ips-ai skill (examples/props.py, citroen_c4), as a check of proportions.

Every table is (x, value) or (z, value) and is read with f(table) (monotone cubic, flat outside the table).
"""
from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator

WHEELBASE, FRONT_OVERHANG, REAR_OVERHANG = 2608.0, 950.0, 717.0
LENGTH, WIDTH, HEIGHT = 4275.0, 1773.0, 1456.0
X_FRONT, X_REAR = WHEELBASE + FRONT_OVERHANG, -REAR_OVERHANG          # 3558, -717

# --- side silhouette (BP, machine traced; the aerial base and the spoiler lip removed and the roof faired)
SIDE_TOP = [(-717, 590), (-715, 618), (-690, 655), (-665, 703), (-640, 790), (-615, 859), (-590, 905), (-565, 945),
            (-540, 990), (-515, 1022), (-465, 1063), (-415, 1105), (-365, 1142), (-315, 1177), (-265, 1210),
            (-215, 1241), (-165, 1270), (-140, 1300), (-120, 1322), (-65, 1338), (35, 1360), (135, 1378),
            (285, 1400), (435, 1420), (585, 1436), (735, 1448), (885, 1456), (1035, 1459), (1185, 1455), (1335, 1445),
            (1485, 1424), (1585, 1407), (1685, 1383), (1785, 1352), (1885, 1317), (1985, 1280), (2085, 1239),
            (2185, 1193), (2285, 1146), (2385, 1097), (2485, 1046), (2585, 1006), (2635, 992), (2735, 984),
            (2835, 972), (2935, 952), (3035, 933), (3135, 908), (3235, 879), (3335, 840), (3385, 813), (3435, 776),
            (3485, 712), (3510, 668), (3535, 596), (3550, 540), (3558, 500)]
SIDE_BOT = [(-717, 570), (-715, 549), (-690, 400), (-665, 273), (-615, 254), (-515, 248), (-465, 246), (-380, 240),
            (435, 190), (935, 188), (1635, 182), (2185, 178), (2240, 178), (3035, 191), (3135, 200), (3235, 207),
            (3335, 212), (3435, 218), (3485, 226), (3510, 255), (3535, 331), (3550, 420), (3558, 480)]
# --- plan: half width at the widest (bumper and shoulder) level (BP top view, mirrors left out, scaled)
PLAN_MAX = [(-717, 250), (-715, 326), (-690, 500), (-665, 605), (-615, 693), (-565, 734), (-515, 756), (-465, 778),
            (-415, 819), (-365, 845), (-315, 861), (-265, 869), (-165, 877), (-65, 881), (185, 881), (335, 875),
            (535, 866), (835, 869), (1385, 872), (1985, 866), (2135, 864), (2235, 869), (2335, 881), (2435, 886.5),
            (2735, 886.5), (2835, 877), (2935, 863), (3035, 838), (3135, 810), (3235, 787), (3335, 765), (3385, 738),
            (3435, 676), (3485, 550), (3510, 460), (3535, 327), (3550, 240), (3558, 180)]
# --- front and rear elevations: half width of the silhouette by height (BP front and rear views, mirrors out)
FRONT_ELEV = [(320, 860), (400, 874), (480, 883), (560, 887), (640, 884), (720, 878), (800, 866), (880, 849),
              (920, 838), (1160, 705), (1200, 686), (1240, 668), (1280, 648), (1320, 627), (1360, 603), (1400, 575),
              (1440, 540), (1459, 300)]
REAR_ELEV = [(300, 852), (420, 852), (540, 864), (620, 869), (700, 868), (780, 858), (860, 850), (940, 830),
             (1020, 800), (1140, 709), (1220, 674), (1300, 634), (1380, 588), (1420, 557), (1455, 459)]

# --- glasshouse (BP side view): window line (DLO bottom) and the top of the side glass, with the posts
BELT = [(2325, 952), (1919, 970), (1382, 994), (1024, 994), (200, 994), (-55, 1000)]
DLO_TOP = [(2325, 952), (1978, 1155), (1620, 1358), (1322, 1376), (1053, 1388), (964, 1382), (606, 1358),
           (230, 1268), (188, 1238), (9, 1143), (-203, 1047)]
DLO_BOTTOM_REAR = [(-55, 1000), (-203, 1047)]              # the quarter glass's lower edge rising to its rear tip
POST_QUARTER = 1841            # divider between the fixed front quarter light and the front door glass (BP, mirror base)
B_PILLAR = (964, 1053)         # the black B pillar between the door glasses (BP)
C_POST = (188, 230)            # rear door frame's rear upright, in front of the rear quarter glass (BP)
WINDSCREEN_BASE_Z, WINDSCREEN_BASE_HW = 972, 740            # BP front view (the cowl, at the A pillars)
WINDSCREEN_TOP_Z, WINDSCREEN_TOP_HW = 1388, 585             # BP front view (the header)
REAR_GLASS = {"bottom_z": 1016, "bottom_hw": 548, "top_z": 1300, "top_hw": 450}   # BP rear view (glass 570 / 470 with
#                                                    its black border; the tailgate frame keeps 25 to 35 mm round it)
SPOILER = [(9, 1352), (-164, 1322)]                         # roof spoiler lip, BP side view

# --- body side lines (BP side view)
SHOULDER = [(3057, 791), (2876, 803), (2516, 844), (1919, 874), (1382, 892), (725, 904), (128, 922), (-119, 964),
            (-215, 1024)]                                   # the crease from the headlamp to the tail lamp
ARCH_FRONT = {"x": 2608, "z": 316, "r_open": 380, "r_lip": 439}          # BP circles (opening and flare edge)
ARCH_REAR = {"x": 0, "z": 316, "r_open": 357, "r_lip": 415}
SILL_Z = 188                   # the sill's lower edge (BP)
DOOR_BOTTOM_Z = 295            # the doors' lower edges (BP)

# --- shut lines (BP side view, the phase 2 body is the same)
FRONT_DOOR_FRONT = [(2128, 295), (2199, 445), (2217, 713), (2217, 952)]   # then up the A pillar with the frame
DOOR_SPLIT = [(1173, 295), (1143, 653), (1113, 982)]                     # front door rear = rear door front
REAR_DOOR_REAR = [(468, 325), (439, 445), (391, 534), (307, 624), (248, 725), (230, 833), (200, 982)]
FRONT_BUMPER_SPLIT = [(3150, 690), (3085, 590), (3020, 500)]             # under the headlamp, down to the arch
REAR_BUMPER_SPLIT = [(-440, 665), (-415, 564), (-402, 445), (-440, 295)]
REAR_BUMPER_TOP_Z = 645         # the bumper's upper shelf (BP rear view, the parking sensors)
TAILGATE = {"top_z": 1330, "bottom_z": 652, "hw": [(652, 583), (900, 583), (1016, 570), (1330, 463)]}  # BP rear view
BONNET_PLAN = [(2560, 700), (2900, 680), (3100, 600), (3250, 505), (3360, 430), (3395, 390)]      # half width of the bonnet's side shut lines
BONNET_FRONT = [(0, 3440), (150, 3432), (390, 3395)]                     # (y, x): the V front edge over the chevron

# --- lamps and the front face
HEADLAMP_SIDE = [(3461, 653), (3419, 785), (3178, 827), (2937, 850), (3057, 761), (3178, 671), (3359, 653)]
HEADLAMP_FRONT = [(752, 894), (518, 835), (389, 764), (389, 675), (752, 675)]      # (y, z), BP front view
TAIL_LAMP_SIDE = [(-151, 1298), (-312, 1191), (-460, 1053), (-537, 952), (-614, 844), (-588, 815), (-389, 815),
                  (-293, 922), (-376, 1012), (-248, 1161), (-119, 1274)]
TAIL_LAMP_REAR = [(605, 824), (763, 824), (790, 919), (600, 1040), (560, 1300), (590, 1300), (640, 1040), (605, 919)]
# phase 2 front (PH, proportions of the blueprint's headlamps and width): (y, z) half outlines
CHEVRON_UPPER = [(0, 800), (395, 762)]                       # chrome bar, its top edge: the V peaks at the centre
CHEVRON_LOWER = [(0, 743), (395, 716)]
CHEVRON_BAR = 22                                             # height of each chrome bar
INTAKE = [(560, 640), (400, 290), (0, 290), (0, 640)]        # the lower intake, an inverted trapezoid (PH, front 3/4 views)
FOG_POD = {"hw": (590, 830), "z": (363, 524)}
FOG_POD_OUTLINE = [(573, 560), (830, 545), (845, 400), (815, 330), (468, 330)]   # inner side along the intake's
FOG_LAMP = {"hw": 690, "z": 440, "r": 42}
CORNER_INSERT = {"hw": (560, 860), "z": (552, 664)}          # black strip above the fog pod
CORNER_BLADE = [(866, 664), (866, 618), (600, 575), (600, 620)]     # the same, as the slanted blade of PH
PLATE_FRONT = {"hw": 260, "z": (420, 530)}
PLATE_REAR = {"hw": 260, "z": (427, 557)}


def f(table):
    t = sorted(table)
    a = np.array(t, float)
    _, i = np.unique(a[:, 0], return_index=True)
    a = a[np.sort(i)]
    p = PchipInterpolator(a[:, 0], a[:, 1], extrapolate=False)
    lo, hi = a[0], a[-1]

    def g(q):
        q = np.asarray(q, float)
        v = p(np.clip(q, lo[0], hi[0]))
        return float(v) if v.ndim == 0 else v
    return g


# --- the IPS car of the his-ips-ai skill (props.py citroen_c4), converted to this frame: x = (x_ips + 1.371) * 1000
IPS = {
    "HW": [(-2.137, 0.70), (-2.11, 0.80), (-2.04, 0.855), (-1.95, 0.875), (-1.85, 0.885), (1.70, 0.885), (1.85, 0.88),
           (1.98, 0.865), (2.06, 0.84), (2.11, 0.80), (2.137, 0.70)],
    "ZT": [(-2.137, 0.86), (-2.10, 0.93), (-2.0, 0.975), (-1.8, 0.995), (-1.0, 0.99), (0.0, 0.975), (0.95, 0.965),
           (1.2, 0.93), (1.5, 0.875), (1.8, 0.815), (2.0, 0.77), (2.10, 0.73), (2.137, 0.68)],
    "ZM": [(-2.137, 0.58), (-2.05, 0.66), (-1.9, 0.72), (1.85, 0.72), (2.05, 0.56), (2.137, 0.48)],
    "ZB": [(-2.137, 0.34), (-2.10, 0.30), (-2.0, 0.27), (-1.80, 0.24), (-1.74, 0.21), (0.87, 0.21), (1.60, 0.22),
           (2.0, 0.22), (2.10, 0.24), (2.137, 0.27)],
    "GL": [(-2.03, 0.60, 0.99), (-1.98, 0.66, 1.08), (-1.90, 0.69, 1.20), (-1.75, 0.715, 1.32), (-1.50, 0.735, 1.405),
           (-1.10, 0.75, 1.445), (-0.60, 0.76, 1.465), (-0.10, 0.765, 1.47), (0.20, 0.765, 1.445), (0.45, 0.765, 1.37),
           (0.70, 0.76, 1.22), (0.88, 0.75, 1.08), (0.97, 0.73, 0.99)],
    "RX": -1.371, "FX": 1.237, "R_ARCH": 0.37, "BELT": 0.93, "SILL": 0.335, "XF": 0.90, "XB": -0.22, "XR": -0.98,
    "X_QG": 0.42,
}


def ips_mm(x):
    return (x - IPS["RX"]) * 1000.0
