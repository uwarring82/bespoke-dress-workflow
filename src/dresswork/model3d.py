"""Parametric 3D preview: dress form (proxy body) + dress surface.

Not a cloth simulation. The body is a stack of super-elliptic cross-sections
fitted to the girths; the dress is offset by the design ease; the skirt shape
follows a drape model whose fold count and amplitude come from the fabric
(stiffness) and the excess hem length (circle fraction / gather ratio).
Necklines are taken from the drafted pattern, so render and pattern agree.

Coordinates: cm, y up, z towards the front, x lateral.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

import numpy as np

from .measurements import Measurements
from .pattern import Pattern
from .pattern.bodice import BACK_NECK_DEPTH_BLOCK, armhole_depth
from .pattern.skirt import circle_geometry

N_PHI_BODY = 128
N_PHI_DRESS = 220


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def pchip(xs, ys, x):
    """Monotone cubic Hermite interpolation (Fritsch–Carlson), clamped ends."""
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    h = np.diff(xs)
    delta = np.diff(ys) / h
    m = np.zeros_like(ys)
    m[1:-1] = np.where(delta[:-1] * delta[1:] > 0,
                       2 * delta[:-1] * delta[1:] / (delta[:-1] + delta[1:] + 1e-12), 0.0)
    m[0], m[-1] = delta[0], delta[-1]
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    t = (x - xs[i]) / h[i]
    h00 = 2 * t**3 - 3 * t**2 + 1
    h10 = t**3 - 2 * t**2 + t
    h01 = -2 * t**3 + 3 * t**2
    h11 = t**3 - t**2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def superellipse_r(phi, a, b, n):
    c = np.abs(np.cos(phi)) / a
    s = np.abs(np.sin(phi)) / b
    return 1.0 / np.power(np.power(c, n) + np.power(s, n), 1.0 / n)


def ring_perimeter(r, phi):
    x, z = r * np.cos(phi), r * np.sin(phi)
    pts = np.stack([x, z], axis=-1)
    d = np.diff(np.concatenate([pts, pts[..., :1, :]], axis=-2), axis=-2)
    return np.sum(np.linalg.norm(d, axis=-1), axis=-1)


def seed_for(*parts: str) -> int:
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:8], 16)


# ----------------------------------------------------------------------------
# body (dress form)
# ----------------------------------------------------------------------------
@dataclass
class Levels:
    nape: float
    snp: float
    shoulder: float
    underarm: float
    bust: float
    waist: float
    hip: float
    form_bottom: float
    neck_top: float


def levels(m: Measurements) -> Levels:
    nape = 0.845 * m.height
    snp = nape + BACK_NECK_DEPTH_BLOCK
    nw = m.neck / 6 + 0.5
    bp_y = math.sqrt(m.bust_depth**2 - (m.bust_point_distance / 2 - nw) ** 2)
    waist = nape - m.back_length
    hip = waist - m.waist_to_hip
    return Levels(
        nape=nape, snp=snp, shoulder=snp - 4.75, underarm=nape - armhole_depth(m),
        bust=snp - 0.95 * bp_y, waist=waist, hip=hip, form_bottom=hip - 16.0, neck_top=snp + 8.0,
    )


class Body:
    """Proxy body: r(phi, h) about a vertical axis shifted by z_off(h)."""

    def __init__(self, m: Measurements):
        self.m = m
        L = self.L = levels(m)
        nw = m.neck / 6 + 0.5
        sl_h = math.sqrt(m.shoulder_length**2 - 4.75**2)
        underbust = m.waist + 0.4 * (m.bust - m.waist)
        self.bump_amp = max(1.0, 0.28 * (m.bust - underbust))
        self.bump_x = m.bust_point_distance / 2
        self.bump_sigma = m.bust_point_distance / 4

        # (h, girth or None, ratio k or (a, b), exponent n, bump weight, z offset)
        ctrl = [
            (L.form_bottom, m.hip - 2, 0.75, 2.2, 0.0, -1.0),
            (L.hip, m.hip, 0.72, 2.2, 0.0, -1.0),
            (L.waist - 9.0, (m.waist + m.hip) / 2 + 2, 0.74, 2.15, 0.0, -0.6),
            (L.waist, m.waist, 0.76, 2.1, 0.0, 0.0),
            (L.bust - 9.0, underbust, 0.74, 2.15, 0.15, 0.5),
            (L.bust, m.bust, 0.70, 2.2, 1.0, 0.8),
            (L.underarm, m.bust - 2, 0.66, 2.3, 0.3, 0.2),
            (L.underarm + 6.0, None, (max(m.back_width, m.chest_width) / 2 + 0.5, 8.8), 2.6, 0.0, -0.5),
            (L.shoulder, None, (nw + sl_h, 6.8), 3.0, 0.0, -1.5),
            (L.snp - 2.5, None, (nw + 0.55 * sl_h, 7.0), 2.4, 0.0, -2.0),
            (L.snp, m.neck * 1.05, 0.85, 2.0, 0.0, -2.5),
            (L.neck_top, m.neck * 0.92, 0.90, 2.0, 0.0, -2.5),
        ]
        hs, As, Bs, Ns, Ws, Zs = [], [], [], [], [], []
        phi = np.linspace(0, 2 * np.pi, 360, endpoint=False)
        for h, girth, kab, n, w, z in ctrl:
            if girth is None:
                a, b = kab
            else:
                a, b = self._fit_girth(girth, kab, n, w, phi)
            hs.append(h); As.append(a); Bs.append(b); Ns.append(n); Ws.append(w); Zs.append(z)
        order = np.argsort(hs)
        self.hs = np.array(hs)[order]
        self.As, self.Bs = np.array(As)[order], np.array(Bs)[order]
        self.Ns, self.Ws, self.Zs = np.array(Ns)[order], np.array(Ws)[order], np.array(Zs)[order]
        if np.any(np.diff(self.hs) <= 0):
            raise ValueError("body control heights not strictly increasing — check measurements")
        self._h_tab = np.linspace(L.form_bottom, L.neck_top, 700)
        self._g_tab = np.array([self.girth_exact(v) for v in self._h_tab])

    def _bump(self, phi, r, w):
        x = r * np.cos(phi)
        front = np.clip(np.sin(phi), 0, None)
        g = (np.exp(-((x - self.bump_x) ** 2) / (2 * self.bump_sigma**2))
             + np.exp(-((x + self.bump_x) ** 2) / (2 * self.bump_sigma**2)))
        return self.bump_amp * w * g * front

    def _fit_girth(self, girth, k, n, w, phi):
        def perim(a):
            r = superellipse_r(phi, a, k * a, n)
            return ring_perimeter(r + self._bump(phi, r, w), phi)
        lo, hi = 1.0, 60.0
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if perim(mid) < girth:
                lo = mid
            else:
                hi = mid
        a = 0.5 * (lo + hi)
        return a, k * a

    def params(self, h):
        return (pchip(self.hs, self.As, h), pchip(self.hs, self.Bs, h),
                pchip(self.hs, self.Ns, h), pchip(self.hs, self.Ws, h), pchip(self.hs, self.Zs, h))

    def r(self, phi, h):
        a, b, n, w, _ = self.params(h)
        r = superellipse_r(phi, a, b, n)
        return r + self._bump(phi, r, w)

    def z_off(self, h):
        return pchip(self.hs, self.Zs, h)

    def girth_exact(self, h):
        phi = np.linspace(0, 2 * np.pi, 360, endpoint=False)
        return float(ring_perimeter(self.r(phi, np.full_like(phi, h)), phi))

    def girth(self, h):
        """Tabulated girth (vectorised); use girth_exact for single checks."""
        return np.interp(h, self._h_tab, self._g_tab)


# ----------------------------------------------------------------------------
# dress
# ----------------------------------------------------------------------------
class Dress:
    def __init__(self, pattern: Pattern, body: Body):
        self.p, self.body = pattern, body
        d, m = pattern.design, pattern.measurements
        self.d, self.m, self.L = d, m, body.L
        self.hem_h = self.L.waist - d.skirt.length
        self.top_h = self.L.snp
        f = pattern.frame
        self.ease_b = f.girth_bust - m.bust
        self.ease_w = f.girth_waist - m.waist

        # necklines from the pattern: y_down(x) below side-neck-point level
        self.neck_front = self._neck_profile(pattern.piece("bodice_front"))
        self.neck_back = self._neck_profile(pattern.piece("bodice_back"))

        # armhole band
        self.arm_bot = self.L.underarm - 1.0
        self.arm_top = self.L.shoulder
        self.arm_cmax = 4.0 + d.bodice.armhole_cut_in
        self.cut_in = d.bodice.armhole_cut_in

        # skirt drape model
        s, fab = d.skirt, d.fabric
        self.R_w = f.girth_waist / (2 * math.pi)
        stiff = fab.stiffness
        if s.style == "circle":
            alpha = 16 + 22 * s.fullness + 4 * stiff + (11 if s.petticoat else 0)
            r_in, r_out = circle_geometry(f.girth_waist, s.fullness, s.length)
            c_fab = 2 * math.pi * r_out * s.fullness
            n_folds = round((8 + 8 * s.fullness) * (1.25 - 0.5 * stiff))
        elif s.style == "gathered":
            alpha = 10 + 6 * (s.fullness - 1) + 4 * stiff + (16 if s.petticoat else 0)
            c_fab = f.girth_waist * s.fullness
            n_folds = round((14 + 4 * s.fullness) * (1.25 - 0.5 * stiff))
        else:
            alpha, c_fab, n_folds = 0.0, 0.0, 0
        self.style = s.style
        self.R_hem = self.R_w + s.length * math.sin(math.radians(alpha))
        self.n_folds = int(n_folds)
        if n_folds > 0:
            ratio = c_fab / (2 * math.pi * self.R_hem)
            self.A_hem = min(0.32, (2.0 / n_folds) * math.sqrt(max(ratio - 1.0, 0.0)))
        else:
            self.A_hem = 0.0
        if s.style == "gathered":
            self.n_gather = 3 * max(n_folds, 1)
            self.A_gather = min(0.05, (2.0 / self.n_gather) * math.sqrt(s.fullness - 1.0))
        else:
            self.n_gather, self.A_gather = 0, 0.0
        rng = np.random.default_rng(seed_for(d.name, m.label))
        self.psi = rng.uniform(0, 2 * np.pi, 3)
        self.dome = s.petticoat
        self.hip_dress_scale = (m.hip + s.ease_hip) / m.hip
        # lateral half-width of the bodice per height (for the armhole band)
        phis = np.linspace(0, 2 * np.pi, 180, endpoint=False)
        self._a_h = np.linspace(self.L.waist, self.L.snp, 240)
        self._a_tab = np.array([np.max(np.abs(self._bodice_r(phis, np.full_like(phis, v)) * np.cos(phis)))
                                for v in self._a_h])

    @staticmethod
    def _neck_profile(piece):
        pts = piece.seg("neckline").pts
        order = np.argsort(pts[:, 0])
        xs, ys = pts[order, 0], pts[order, 1]
        xs, idx = np.unique(xs, return_index=True)
        return xs, ys[idx]

    # radius of the bodice at (phi, h), h >= waist
    def _bodice_r(self, phi, h):
        b, L = self.body, self.L
        def scaled(hh, ease):
            g = b.girth(hh)
            return b.r(phi, hh) * (g + ease) / g + 0.45
        r_body = b.r(phi, h)
        # piecewise: waist..bust bridge (no underbust hollow), bust..underarm ease, above: snug
        hb = np.full_like(h, L.bust)
        hw = np.full_like(h, L.waist)
        r_bust = scaled(hb, self.ease_b)
        r_waist = scaled(hw, self.ease_w)
        t = np.clip((h - L.waist) / (L.bust - L.waist), 0, 1)
        r_bridge = (1 - t) * r_waist + t * r_bust
        ease_up = self.ease_b * np.clip((L.snp - 4 - h) / (L.snp - 4 - L.bust), 0, 1)
        g_h = b.girth(h)
        r_upper = r_body * (g_h + ease_up) / g_h + 0.45
        w = np.clip((h - (L.bust - 3.0)) / 6.0, 0, 1)
        w = w * w * (3 - 2 * w)  # smoothstep blend across the bust line
        r = (1 - w) * r_bridge + w * r_upper
        return np.maximum(r, r_body + 0.45)

    def _fold(self, phi, t):
        if self.n_folds == 0:
            return np.zeros_like(phi)
        pw = phi + 0.08 * np.sin(3 * phi + self.psi[0]) + 0.05 * np.sin(5 * phi + self.psi[1])
        main = self.A_hem * np.power(t, 1.3) * np.sin(self.n_folds * pw + self.psi[2])
        gather = 0.0
        if self.n_gather:
            gather = self.A_gather * np.power(1 - t, 3) * np.sin(self.n_gather * pw)
        return main + gather

    def _skirt_r(self, phi, h):
        L, b = self.L, self.body
        t = np.clip((L.waist - h) / self.d.skirt.length, 0, 1)
        r_waist = self._bodice_r(phi, np.full_like(h, L.waist))
        if self.style == "pencil":
            hip_r = b.r(phi, np.full_like(h, L.hip)) * self.hip_dress_scale + 0.3
            above = h >= L.hip
            r_follow = np.maximum(b.r(phi, np.clip(h, L.form_bottom, None)) * self.hip_dress_scale + 0.3,
                                  r_waist * (1 - np.clip((L.waist - h) / (L.waist - L.hip), 0, 1)))
            span = max(L.hip - self.hem_h, 1e-6)
            taper = 1 - (4 * self.d.skirt.hem_taper / (2 * math.pi * np.mean(hip_r))) \
                * np.clip((L.hip - h) / span, 0, 1)
            r = np.where(above, r_follow, hip_r * taper)
            return r
        prof = 1 - np.power(1 - t, 2.2) if self.dome else np.power(t, 1.05)
        R = self.R_w + (self.R_hem - self.R_w) * prof
        e = np.clip(t * 1.6, 0, 1)
        r_base = (1 - e) * r_waist * (R / self.R_w) + e * R
        clear = np.where(h >= L.form_bottom,
                         b.r(phi, np.clip(h, L.form_bottom, None)) * self.hip_dress_scale + 0.6, 0.0)
        r_base = np.maximum(r_base, clear)
        return r_base * (1 + self._fold(phi, t))

    def r(self, phi, h):
        phi, h = np.broadcast_arrays(np.asarray(phi, float), np.asarray(h, float))
        out = np.empty_like(phi)
        up = h >= self.L.waist
        if np.any(up):
            out[up] = self._bodice_r(phi[up], h[up])
        if np.any(~up):
            out[~up] = self._skirt_r(phi[~up], h[~up])
        return out

    def position(self, phi, h):
        r = self.r(phi, h)
        z0 = self.body.z_off(np.clip(h, self.L.form_bottom, self.L.neck_top))
        return np.stack([r * np.cos(phi), h, z0 + r * np.sin(phi)], axis=-1)

    # coverage: > 0 where the fabric exists
    def coverage(self, phi, h):
        phi, h = np.broadcast_arrays(np.asarray(phi, float), np.asarray(h, float))
        g = np.ones_like(phi) * 100.0
        up = h > self.L.waist
        if not np.any(up):
            return g
        ph, hh = phi[up], h[up]
        r = self.r(ph, hh)
        x = r * np.cos(ph)
        ax = np.abs(x)
        front = np.sin(ph) >= 0
        xs_f, ys_f = self.neck_front
        xs_b, ys_b = self.neck_back
        y_f = np.interp(ax, xs_f, ys_f, right=-1e3)
        y_b = np.interp(ax, xs_b, ys_b, right=-1e3)
        neck_h = self.L.snp - np.where(front, y_f, y_b)
        g_neck = neck_h - hh
        # armhole
        s = np.clip((hh - self.arm_bot) / (self.arm_top - self.arm_bot), 0, 1)
        in_band = (hh > self.arm_bot) & (hh < self.arm_top + 0.5)
        a_ring = np.interp(hh, self._a_h, self._a_tab)
        c = self.arm_cmax * np.power(np.sin(np.pi * s), 0.6) + self.cut_in * s**2
        g_arm = np.where(in_band, (a_ring - c) - ax, 100.0)
        g_top = self.L.snp - hh
        g[up] = np.minimum(np.minimum(g_neck, g_arm), g_top)
        return g


# ----------------------------------------------------------------------------
# meshing
# ----------------------------------------------------------------------------
@dataclass
class Mesh:
    name: str
    color: str
    positions: np.ndarray  # (N, 3)
    faces: np.ndarray      # (M, 3) int
    opacity: float = 1.0
    roughness: float = 0.8
    normals: np.ndarray | None = None  # (N, 3) unit vectors, optional
    uv: np.ndarray | None = None       # (N, 2) in cm along the surface, optional


def _grid_faces(rows: int, cols: int, keep=None, wrap: bool = True) -> np.ndarray:
    jn = cols if wrap else cols - 1
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(jn), indexing="ij")
    a = i * cols + j
    b = i * cols + (j + 1) % cols
    c = (i + 1) * cols + (j + 1) % cols
    dd = (i + 1) * cols + j
    quads = np.stack([a, b, c, dd], axis=-1).reshape(-1, 4)
    if keep is not None:
        quads = quads[keep.reshape(-1)]
    return np.concatenate([quads[:, [0, 2, 1]], quads[:, [0, 3, 2]]])


def body_mesh(body: Body) -> list[Mesh]:
    L = body.L
    hs = np.linspace(L.form_bottom, L.neck_top, 110)
    phi = np.linspace(0, 2 * np.pi, N_PHI_BODY, endpoint=False)
    PH, H = np.meshgrid(phi, hs)
    r = body.r(PH, H)
    z0 = body.z_off(H)
    pos = np.stack([r * np.cos(PH), H, z0 + r * np.sin(PH)], axis=-1).reshape(-1, 3)
    faces = _grid_faces(len(hs), N_PHI_BODY)
    # caps
    n = len(pos)
    bottom_c = np.array([[0.0, L.form_bottom, body.z_off(L.form_bottom)]])
    top_c = np.array([[0.0, L.neck_top, body.z_off(L.neck_top)]])
    pos = np.vstack([pos, bottom_c, top_c])
    j = np.arange(N_PHI_BODY)
    bot = np.stack([np.full_like(j, n), (j + 1) % N_PHI_BODY, j], axis=1)
    top_row = (len(hs) - 1) * N_PHI_BODY
    top = np.stack([np.full_like(j, n + 1), top_row + j, top_row + (j + 1) % N_PHI_BODY], axis=1)
    faces = np.vstack([faces, bot, top])
    form = Mesh("form", "#d9d2c5", pos, faces, opacity=1.0, roughness=0.95)

    # stand: pole + base
    seg = 24
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    zc = body.z_off(L.form_bottom)
    def cyl(r, y0, y1):
        p0 = np.stack([r * np.cos(a), np.full(seg, y0), zc + r * np.sin(a)], 1)
        p1 = np.stack([r * np.cos(a), np.full(seg, y1), zc + r * np.sin(a)], 1)
        P_ = np.vstack([p0, p1, [[0, y0, zc], [0, y1, zc]]])
        k = np.arange(seg)
        side = np.vstack([np.stack([k, (k + 1) % seg, seg + (k + 1) % seg], 1),
                          np.stack([k, seg + (k + 1) % seg, seg + k], 1)])
        capb = np.stack([np.full(seg, 2 * seg), (k + 1) % seg, k], 1)
        capt = np.stack([np.full(seg, 2 * seg + 1), seg + k, seg + (k + 1) % seg], 1)
        return P_, np.vstack([side, capb, capt])
    p1, f1 = cyl(1.3, 3.0, L.form_bottom)
    p2, f2 = cyl(24.0, 0.0, 3.0)
    stand = Mesh("stand", "#6b6b6b", np.vstack([p1, p2]), np.vstack([f1, f2 + len(p1)]), roughness=0.5)
    return [form, stand]


def _snap_boundary(dress: Dress, PH, H, G):
    """Pull uncovered vertices that touch covered ones onto the coverage boundary.

    Returns new (phi, h) arrays and a mask of vertices usable for faces
    (covered, or snapped onto the edge). Each snapped vertex moves to the mean
    of the boundary points found towards its covered 4-neighbours, which gives
    smooth neckline and armhole edges instead of a staircase.
    """
    rows, cols = G.shape
    cov = G >= 0
    acc_ph = np.zeros_like(PH)
    acc_h = np.zeros_like(H)
    cnt = np.zeros_like(PH)
    for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ii = np.arange(rows)[:, None] + di
        valid = (ii >= 0) & (ii < rows)
        ni = np.clip(ii, 0, rows - 1) * np.ones((1, cols), int)
        nj = (np.arange(cols)[None, :] + dj) % cols * np.ones((rows, 1), int)
        sel = (~cov) & cov[ni, nj] & valid
        if not np.any(sel):
            continue
        p0, h0 = PH[sel], H[sel]          # open vertex
        p1, h1 = PH[ni, nj][sel], H[ni, nj][sel]  # covered neighbour
        p1 = np.where(p1 - p0 > np.pi, p1 - 2 * np.pi, np.where(p0 - p1 > np.pi, p1 + 2 * np.pi, p1))
        lo, hi = np.zeros_like(p0), np.ones_like(p0)   # param from open (0) to covered (1)
        for _ in range(16):
            mid = 0.5 * (lo + hi)
            inside = dress.coverage(p0 + mid * (p1 - p0), h0 + mid * (h1 - h0)) >= 0
            hi = np.where(inside, mid, hi)
            lo = np.where(inside, lo, mid)
        acc_ph[sel] += p0 + hi * (p1 - p0)
        acc_h[sel] += h0 + hi * (h1 - h0)
        cnt[sel] += 1
    snapped = cnt > 0
    new_ph, new_h = PH.copy(), H.copy()
    new_ph[snapped] = acc_ph[snapped] / cnt[snapped]
    new_h[snapped] = acc_h[snapped] / cnt[snapped]
    return new_ph, new_h, cov | snapped


def dress_mesh(dress: Dress) -> Mesh:
    """Dress surface with UVs (cm) and smooth normals.

    The phi grid has one extra column that duplicates phi = 0 at phi = 2 pi, so
    texture coordinates can be cut at the side seam without a wrap-around face;
    normals are computed periodically so the seam does not show in shading.
    """
    L = dress.L
    N = N_PHI_DRESS
    skirt_rows = np.linspace(dress.hem_h, L.waist, max(int((L.waist - dress.hem_h) / 1.0), 8) + 1)
    bodice_rows = np.arange(L.waist + 0.5, dress.top_h + 1e-6, 0.5)
    hs = np.concatenate([skirt_rows, bodice_rows])
    phi = np.linspace(0, 2 * np.pi, N + 1)
    PH, H = np.meshgrid(phi, hs)
    G = dress.coverage(PH, H)
    PH2, H2, usable = _snap_boundary(dress, PH, H, G)
    cov = G >= 0
    corners_ok = usable[:-1, :-1] & usable[1:, :-1] & usable[:-1, 1:] & usable[1:, 1:]
    any_cov = cov[:-1, :-1] | cov[1:, :-1] | cov[:-1, 1:] | cov[1:, 1:]
    keep = corners_ok & any_cov
    pos = dress.position(PH2, H2)
    if dress.n_folds:
        wave = 0.25 * dress.A_hem * dress.R_hem * np.sin(dress.n_folds * PH + dress.psi[2] + np.pi / 2)
        weight = np.clip(1 - (H - dress.hem_h) / 6.0, 0, 1) ** 2
        pos[..., 1] += wave * weight

    # periodic normals on the N unique columns, copied to the duplicate column
    pu = pos[:, :N]
    d_phi = np.roll(pu, -1, axis=1) - np.roll(pu, 1, axis=1)
    d_h = np.gradient(pu, axis=0)
    nrm = np.cross(d_h, d_phi)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-12
    z0 = dress.body.z_off(np.clip(H[:, :N], L.form_bottom, L.neck_top))
    radial = np.stack([pu[..., 0], np.zeros_like(z0), pu[..., 2] - z0], axis=-1)
    flip = np.sum(nrm * radial, axis=-1) < 0
    nrm[flip] *= -1
    nrm = np.concatenate([nrm, nrm[:, :1]], axis=1)

    # UVs: arc length around (row-mean radius) and height, both in cm
    rad = np.hypot(pos[..., 0], pos[..., 2] - dress.body.z_off(np.clip(H, L.form_bottom, L.neck_top)))
    uv = np.stack([PH2 * rad.mean(axis=1, keepdims=True), H2], axis=-1)

    faces = _grid_faces(len(hs), N + 1, keep, wrap=False)
    used = np.unique(faces)
    remap = -np.ones(len(hs) * (N + 1), int)
    remap[used] = np.arange(len(used))
    return Mesh("dress", dress.d.fabric.color, pos.reshape(-1, 3)[used], remap[faces], roughness=0.75,
                normals=nrm.reshape(-1, 3)[used], uv=uv.reshape(-1, 2)[used])


def belt_mesh(dress: Dress, width: float | None = None) -> Mesh | None:
    """Belt band at the waist; `width` forces one even if the design has none."""
    belt = dress.d.belt
    if belt is None and width is None:
        return None
    w = width if width is not None else belt.width
    color = belt.color if belt is not None else "#1a1a1a"
    L = dress.L
    hs = np.linspace(L.waist - w / 2, L.waist + w / 2, 6)
    phi = np.linspace(0, 2 * np.pi, N_PHI_DRESS, endpoint=False)
    r = dress.r(phi, np.full_like(phi, L.waist)) + 0.35
    z0 = dress.body.z_off(L.waist)
    pos = np.stack([np.stack([r * np.cos(phi), np.full_like(phi, h), z0 + r * np.sin(phi)], 1) for h in hs])
    return Mesh("belt", color, pos.reshape(-1, 3), _grid_faces(len(hs), N_PHI_DRESS), roughness=0.6)


def boundary_loops(mesh: Mesh, min_height: float) -> list[np.ndarray]:
    """Closed boundary loops of a mesh above `min_height` (neckline, armholes).

    Returned as point arrays pushed 0.2 cm outwards along the vertex normals
    and lightly smoothed — the path for piping (Paspel).
    """
    # weld coincident vertices (the UV seam column) so the side seam is interior
    q = np.round(mesh.positions / 1e-4).astype(np.int64)
    _, canon_of_unique, inverse = np.unique(q, axis=0, return_index=True, return_inverse=True)
    canon = canon_of_unique[inverse.ravel()]
    f = canon[mesh.faces]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    key = np.sort(edges, axis=1)
    uniq, counts = np.unique(key, axis=0, return_counts=True)
    bnd = uniq[counts == 1]
    nbr: dict[int, list[int]] = {}
    for a, b in bnd:
        nbr.setdefault(int(a), []).append(int(b))
        nbr.setdefault(int(b), []).append(int(a))
    seen: set[int] = set()
    loops = []
    for start in list(nbr):
        if start in seen:
            continue
        loop, prev, cur = [start], None, start
        seen.add(start)
        while True:
            nxt = [n for n in nbr[cur] if n != prev and (n not in seen or (n == start and len(loop) > 2))]
            if not nxt:
                break
            n = nxt[0]
            if n == start:
                break
            loop.append(n)
            seen.add(n)
            prev, cur = cur, n
        if len(loop) < 12:
            continue
        idx = np.array(loop)
        pts = mesh.positions[idx]
        if pts[:, 1].min() < min_height:
            continue
        if mesh.normals is not None:
            pts = pts + 0.2 * mesh.normals[idx]
        sm = (np.roll(pts, 1, axis=0) + 2 * pts + np.roll(pts, -1, axis=0)) / 4.0
        loops.append(sm)
    return loops


def build(pattern: Pattern) -> tuple[list[Mesh], dict]:
    body = Body(pattern.measurements)
    dress = Dress(pattern, body)
    meshes = body_mesh(body) + [dress_mesh(dress)]
    belt = belt_mesh(dress)
    if belt is not None:
        meshes.append(belt)
    info = {
        "levels_cm": {k: round(v, 2) for k, v in body.L.__dict__.items()},
        "hem_height_cm": round(dress.hem_h, 2),
        "hem_radius_cm": round(dress.R_hem, 2),
        "folds": dress.n_folds,
        "fold_amplitude": round(dress.A_hem, 4),
        "body_girth_check_cm": {
            "bust": round(body.girth_exact(body.L.bust), 2),
            "waist": round(body.girth_exact(body.L.waist), 2),
            "hip": round(body.girth_exact(body.L.hip), 2),
        },
    }
    return meshes, info
