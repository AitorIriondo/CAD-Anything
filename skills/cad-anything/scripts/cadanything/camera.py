"""Photo metrology: a pinhole camera, the focal length from EXIF or from vanishing points, and measuring in a photo.

    from cadanything.camera import Camera, vp_from_lines, calibrate_two_vps, focal_from_exif
    cam = Camera.look(pos=(0, -3200, 1450), heading_deg=0, pitch_deg=-4, f=1800, w=3000, h=2000)
    u, v = cam.project((400, 0, 750))                 # a model point (mm) -> pixel
    x, y = cam.ground_point(u, v, z=0)                # a pixel on a plane of known height -> world x, y
    cam2, rms = Camera.fit(cam, points_mm, pixels)    # refine pose and focal on known correspondences

World: z up, mm (any unit works if used throughout). heading 0 looks along +y, positive headings turn right
(clockwise from above); pitch < 0 looks down; roll > 0 turns the camera clockwise as seen from behind it, so the
scene appears turned counter-clockwise in the image. Pixels: u right, v down, origin
top-left, principal point at the image centre unless given.
"""
from __future__ import annotations

import math

import numpy as np


class Camera:
    def __init__(self, pos, R, f, w, h, cx=None, cy=None):
        self.pos = np.asarray(pos, float)
        self.R = np.asarray(R, float)           # rows: right, down, forward (world directions)
        self.f, self.w, self.h = float(f), int(w), int(h)
        self.cx = w / 2 if cx is None else cx
        self.cy = h / 2 if cy is None else cy

    # ------------------------------------------------------------------ construction
    @classmethod
    def look(cls, pos, heading_deg, pitch_deg, f, w, h, roll_deg=0.0):
        return cls(pos, rotation(heading_deg, pitch_deg, roll_deg), f, w, h)

    def angles(self):
        """(heading, pitch, roll) in degrees."""
        fwd, down = self.R[2], self.R[1]
        heading = math.degrees(math.atan2(fwd[0], fwd[1]))
        pitch = math.degrees(math.asin(max(-1, min(1, fwd[2]))))
        R0 = rotation(heading, pitch, 0.0)
        roll = math.degrees(math.atan2(-(down @ R0[0]), down @ R0[1]))
        return heading, pitch, roll

    def with_(self, **kw):
        h, p, r = self.angles()
        d = dict(pos=self.pos, heading_deg=h, pitch_deg=p, roll_deg=r, f=self.f, w=self.w, h=self.h)
        d.update(kw)
        return Camera.look(d["pos"], d["heading_deg"], d["pitch_deg"], d["f"], d["w"], d["h"], d["roll_deg"])

    # ------------------------------------------------------------------ projection
    def project(self, p):
        """World point(s) -> pixel(s). Points behind the camera get NaN."""
        P = np.atleast_2d(np.asarray(p, float)) - self.pos
        c = P @ self.R.T
        z = np.where(c[:, 2] > 1e-9, c[:, 2], np.nan)
        uv = np.stack([self.cx + self.f * c[:, 0] / z, self.cy + self.f * c[:, 1] / z], 1)
        return uv[0] if np.ndim(p) == 1 else uv

    def ray(self, u, v):
        d = self.R.T @ np.array([(u - self.cx) / self.f, (v - self.cy) / self.f, 1.0])
        return d / np.linalg.norm(d)

    def depth(self, p):
        return (np.atleast_2d(np.asarray(p, float)) - self.pos) @ self.R[2]

    # ------------------------------------------------------------------ measuring
    def ground_point(self, u, v, z=0.0, clip=None):
        """World (x, y) where the pixel's ray meets the horizontal plane at height z. A ray that never reaches it in
        front of the camera raises ValueError, unless clip (mm) is given: then the point is taken along the ray at
        most clip mm away, so a residual function inside an optimizer gets a large, finite value instead of an
        exception (e.g. clip=1e5)."""
        d = self.ray(u, v)
        t = (z - self.pos[2]) / d[2] if abs(d[2]) >= 1e-12 else math.inf
        if not 0 < t < math.inf:
            if clip is None:
                raise ValueError("the ray does not reach that height in front of the camera")
            t = clip
        elif clip is not None:
            t = min(t, clip)
        p = self.pos + t * d
        return float(p[0]), float(p[1])

    def plane_point(self, u, v, point, normal):
        """Where the pixel's ray meets the plane through `point` with `normal` (a wall, a table top)."""
        d, n = self.ray(u, v), np.asarray(normal, float)
        t = ((np.asarray(point, float) - self.pos) @ n) / (d @ n)
        if t <= 0:
            raise ValueError("the plane is behind the camera along this ray")
        return self.pos + t * d

    def height_at(self, u_foot, v_foot, v_top, z_foot=0.0, u_top=None):
        """(x, y, z_top) of a vertical edge standing at z_foot: foot pixel on the plane, top pixel above it."""
        x, y = self.ground_point(u_foot, v_foot, z_foot)
        d = self.ray(u_foot if u_top is None else u_top, v_top)
        horiz = math.hypot(x - self.pos[0], y - self.pos[1])
        return x, y, float(self.pos[2] + horiz / math.hypot(d[0], d[1]) * d[2])

    def blender(self):
        """dict for the Blender renderer: location (m), rotation matrix (camera to world, Blender camera axes), field
        of view and resolution. Blender cameras look along their local -z with +y up."""
        Rcw = self.R.T @ np.diag([1.0, -1.0, -1.0])
        return {"location_mm": self.pos.tolist(), "matrix": Rcw.tolist(), "fov_x_deg": math.degrees(2 * math.atan(self.w / 2 / self.f)),
                "resolution": [self.w, self.h], "shift": [(self.w / 2 - self.cx) / self.w, (self.cy - self.h / 2) / self.w]}

    def projection(self):
        """dict for projected materials (materials kind "projected"): how this camera maps world mm to pixels."""
        return {"pos": self.pos.tolist(), "R": self.R.tolist(), "f": self.f, "cx": self.cx, "cy": self.cy, "w": self.w, "h": self.h}

    # ------------------------------------------------------------------ fitting
    @staticmethod
    def fit(cam, points, pixels, fit_focal=True, fit_roll=True, fixed_pos=None):
        """Refine a camera on known correspondences (model points in mm -> pixels) with least squares. Returns the
        camera and the RMS reprojection error in pixels (a check on both the model and the photo measurement)."""
        from scipy.optimize import least_squares
        X, U = np.asarray(points, float), np.asarray(pixels, float)
        h0, p0, r0 = cam.angles()
        x0 = list(cam.pos) + [h0, p0, r0, math.log(cam.f)]

        def build(x):
            pos = fixed_pos if fixed_pos is not None else x[:3]
            return Camera.look(pos, x[3], x[4], math.exp(x[6]) if fit_focal else cam.f, cam.w, cam.h, x[5] if fit_roll else r0)

        def res(x):
            return (build(x).project(X) - U).ravel()
        s = least_squares(res, x0, x_scale=[200, 200, 200, 2, 2, 1, 0.05], loss="soft_l1", f_scale=3.0)
        c = build(s.x)
        rms = float(np.sqrt(np.nanmean(((c.project(X) - U) ** 2).sum(1))))
        return c, rms


def rotation(heading_deg, pitch_deg, roll_deg=0.0):
    hd, pt, rl = (math.radians(a) for a in (heading_deg, pitch_deg, roll_deg))
    fwd = np.array([math.sin(hd) * math.cos(pt), math.cos(hd) * math.cos(pt), math.sin(pt)])
    right = np.array([math.cos(hd), -math.sin(hd), 0.0])
    up = np.cross(right, fwd)
    r = math.cos(rl) * right - math.sin(rl) * up          # roll > 0: the camera turns clockwise
    d = -(math.sin(rl) * right + math.cos(rl) * up)
    return np.array([r, d, fwd])


def focal_from_exif(path, scale=1.0):
    """(f_px, width, height) from EXIF FocalLengthIn35mmFilm for the image as displayed, scaled by `scale`."""
    from PIL import Image, ImageOps
    from PIL.ExifTags import TAGS
    im = Image.open(path)
    ex = im.getexif()
    tags = {TAGS.get(k, k): v for k, v in list(ex.items()) + list(ex.get_ifd(0x8769).items())}
    f35 = float(tags.get("FocalLengthIn35mmFilm", 0) or 0)
    if not f35:
        raise ValueError("no FocalLengthIn35mmFilm in EXIF: use vanishing points or known sizes instead")
    im = ImageOps.exif_transpose(im)
    w, h = im.size
    return f35 * math.hypot(w, h) / 43.27 * scale, round(w * scale), round(h * scale)


def vp_from_lines(lines):
    """Least-squares vanishing point (u, v) of image segments [((u1, v1), (u2, v2)), ...] parallel in the world.
    Returns None for lines that are parallel in the image too (a direction square to the view)."""
    L = []
    for (x1, y1), (x2, y2) in lines:
        l = np.cross([x1, y1, 1.0], [x2, y2, 1.0])
        L.append(l / np.linalg.norm(l[:2]))
    _, _, vt = np.linalg.svd(np.array(L))
    p = vt[-1]
    if abs(p[2]) < 1e-12:
        return None
    return float(p[0] / p[2]), float(p[1] / p[2])


def calibrate_two_vps(vp_a, vp_b, w, h):
    """Focal f, pitch, roll and the heading of each direction relative to the camera, from the vanishing points of
    two perpendicular horizontal directions (two walls, a table's sides). Principal point at the image centre."""
    cx, cy = w / 2, h / 2
    a, b = np.array(vp_a) - (cx, cy), np.array(vp_b) - (cx, cy)
    f2 = -(a @ b)
    if f2 <= 0:
        raise ValueError("these vanishing points are not of perpendicular directions")
    f = math.sqrt(f2)
    da = np.array([a[0], f, -a[1]]); db = np.array([b[0], f, -b[1]])
    da /= np.linalg.norm(da); db /= np.linalg.norm(db)
    up = np.cross(da, db); up /= np.linalg.norm(up)
    if up[2] < 0:
        up = -up
    pitch = math.degrees(math.asin(up[1]))
    roll = math.degrees(math.atan2(up[0], up[2]))
    fwd = np.array([0.0, 1.0, 0.0]); fh = fwd - (fwd @ up) * up; fh /= np.linalg.norm(fh)
    rt = np.cross(fh, up)
    az = lambda d: math.degrees(math.atan2(d @ rt, d @ fh))
    return {"f": f, "pitch": pitch, "roll": roll, "az_a": az(da), "az_b": az(db)}


def pitch_roll_from_verticals(segments, f, w, h):
    """(pitch, roll) in degrees from image segments of world-vertical edges (door frames, legs, columns)."""
    vp = vp_from_lines(segments)
    if vp is None:                       # verticals parallel in the image: pitch 0, roll from their angle
        (x1, y1), (x2, y2) = segments[0]
        if y2 < y1:
            x1, y1, x2, y2 = x2, y2, x1, y1
        return 0.0, math.degrees(math.atan2(x2 - x1, y2 - y1))
    d = np.array([vp[0] - w / 2, vp[1] - h / 2, f])       # camera coords (right, down, fwd) of the vertical VP
    d /= np.linalg.norm(d)
    if d[1] > 0:                                          # pointing down the image: that is world down
        d = -d
    up = d                                                # world up in camera coords (right, down, fwd)
    pitch = math.degrees(math.asin(max(-1, min(1, up[2]))))
    roll = math.degrees(math.atan2(up[0], -up[1]))
    return pitch, -roll


def horizon_pitch(v_horizon, f, h):
    """Pitch (deg) from the image row of the horizon (the vanishing line of the floor), zero roll. Looking down puts
    the horizon above the image centre."""
    return math.degrees(math.atan((v_horizon - h / 2) / f))
