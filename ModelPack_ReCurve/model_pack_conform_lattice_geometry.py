"""Shape-conforming lattice cage: curved centreline, per-section extents, smooth local influence."""
import numpy as np


def _frames(centers, axis):
    tangents = np.gradient(centers, axis=0) if len(centers) > 2 else np.repeat([centers[-1] - centers[0]], len(centers), 0)
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1, keepdims=True), 1e-12)
    side, sides = axis, []
    for tangent in tangents:  # rotation-minimising transport of the section axis
        side = side - tangent * side.dot(tangent)
        side /= max(np.linalg.norm(side), 1e-12)
        sides.append(side)
    sides = np.array(sides)
    return sides, np.cross(tangents, sides)


def _project(points, centers):
    """Polyline parameter (station units) of every point; end segments extend outward."""
    a, b = centers[:-1], centers[1:]
    seg = b - a
    length2 = np.maximum((seg * seg).sum(1), 1e-24)
    f = np.einsum('nsc,sc->ns', points[:, None] - a[None], seg) / length2
    lo = np.zeros(len(seg)); hi = np.ones(len(seg))
    lo[0], hi[-1] = -np.inf, np.inf
    f = np.clip(f, lo, hi)
    dist = np.linalg.norm(points[:, None] - (a[None] + f[..., None] * seg[None]), axis=2)
    best = dist.argmin(1)
    return best + f[np.arange(len(points)), best]


def principal_axes(points):
    p = np.asarray(points, float)
    _, vectors = np.linalg.eigh(np.cov((p - p.mean(0)).T) if len(p) > 1 else np.eye(3))
    return vectors[:, ::-1].T


def order_axes(points, axes, s_axis=None):
    """Rows (S, T, U): S is the given axis index or the longest extent, T the longer of the rest."""
    axes = np.asarray(axes, float)
    axes = axes / np.maximum(np.linalg.norm(axes, axis=1, keepdims=True), 1e-12)
    extent = np.ptp(np.asarray(points, float) @ axes.T, 0)
    s = int(np.argmax(extent)) if s_axis is None else int(s_axis)
    t, u = sorted((i for i in range(3) if i != s), key=lambda i: -extent[i])
    return np.array([axes[s], axes[t], np.cross(axes[s], axes[t])])


def tightest(points, base, divisions, padding=.05, follow=True):
    """Auto S: the candidate axis whose conformed cage encloses the least volume."""
    best = None
    for s in range(3):
        axes = order_axes(points, base, s)
        cage = Cage(points, divisions, padding, axes, follow)
        volume = cage.volume()
        if best is None or volume < best[0]:
            best = volume, axes
    return best[1]


class Cage:
    def __init__(self, points, divisions=(4, 3, 2), padding=.05, axes=None, follow=True):
        p = np.asarray(points, float)
        ns, nt, nu = (int(d) for d in divisions)
        if len(p) < 1 or min(ns, nt, nu) < 2:
            raise ValueError('Lattice: нужно минимум 2 деления по каждой оси и непустая геометрия.')
        axes = order_axes(p, principal_axes(p)) if axes is None else np.asarray(axes, float)  # rows S, T, U
        lo3, hi3 = (p @ axes.T).min(0), (p @ axes.T).max(0)
        center = ((lo3 + hi3) / 2) @ axes  # bounding-box centre: dense details do not pull the cage
        size = np.ptp(p, 0).max() or 1.
        along = (p - center) @ axes[0]
        # First pass: a fine centreline from many thin slices, independent of the division count.
        fine = max(4 * ns, 16) if follow else 2
        stations = np.linspace(along.min(), along.max(), fine)
        step = max(stations[1] - stations[0], size * 1e-6)
        centers = center + stations[:, None] * axes[0]
        bins = np.clip(np.rint((along - along.min()) / step).astype(int), 0, fine - 1)
        keep = np.ones(fine, bool)
        for i in range(fine if follow else 0):
            if np.any(bins == i):
                local = (p[bins == i] - center) @ axes[1:].T
                centers[i] = center + stations[i] * axes[0] + ((local.min(0) + local.max(0)) / 2) @ axes[1:]
            else:
                keep[i] = False
        centers = centers[keep] if keep.sum() >= 2 else centers[[0, -1]]
        # Second pass: place the requested stations evenly along that curve's arc length.
        s = _project(p, centers)
        seg = np.linalg.norm(np.diff(centers, axis=0), axis=1)
        arc = np.concatenate(([0.], np.cumsum(seg)))
        k = np.minimum(np.floor(s).astype(int).clip(0), len(seg) - 1)  # s is in polyline-segment units
        lengths = arc[k] + (s - k) * seg[k]  # extends linearly past both ends
        knots = np.linspace(lengths.min(), lengths.max(), ns)
        k = np.clip(np.searchsorted(arc, knots) - 1, 0, len(seg) - 1)
        t = (knots - arc[k]) / np.maximum(seg[k], 1e-12)
        self.centers = centers = centers[k] + t[:, None] * (centers[k + 1] - centers[k])
        self.sides, self.ups = _frames(centers, axes[1])
        self.divisions = (ns, nt, nu)
        if follow:  # turn each section about S (within ±45°, so T/U never swap) to its smallest box
            near = np.rint(np.clip(_project(p, centers), 0, ns - 1)).astype(int)
            angles = np.linspace(-np.pi / 4, np.pi / 4, 31)
            cos, sin = np.cos(angles), np.sin(angles)
            for k in range(ns):
                local = p[near == k] - centers[k]
                if len(local) < 3:
                    continue
                a, b = local @ self.sides[k], local @ self.ups[k]
                x = a[:, None] * cos + b[:, None] * sin
                y = b[:, None] * cos - a[:, None] * sin
                best = np.argmin(np.ptp(x, 0) * np.ptp(y, 0))
                self.sides[k], self.ups[k] = (cos[best] * self.sides[k] + sin[best] * self.ups[k],
                                              cos[best] * self.ups[k] - sin[best] * self.sides[k])
        # Each section starts from its own half-cell, then grows only as much as
        # the interpolated cage needs to contain every point: no slack from neighbours.
        s, i, f, coords = self._local(p)
        near = np.rint(s).astype(int)
        lo, hi = np.full((ns, 2), np.nan), np.full((ns, 2), np.nan)
        for k in range(ns):
            if np.any(near == k):
                lo[k], hi[k] = coords[near == k].min(0), coords[near == k].max(0)
        ok = ~np.isnan(lo[:, 0])
        for a in range(2):
            lo[:, a] = np.interp(np.arange(ns), np.flatnonzero(ok), lo[ok, a])
            hi[:, a] = np.interp(np.arange(ns), np.flatnonzero(ok), hi[ok, a])
        f = f[:, None]
        for bound, sign in ((lo, 1), (hi, -1)):
            gap = np.maximum(sign * ((bound[i] * (1 - f) + bound[i + 1] * f) - coords), 0)
            grow = np.zeros((ns, 2))
            np.maximum.at(grow, i, gap); np.maximum.at(grow, i + 1, gap)
            bound -= sign * grow
        # Pad each section axis by its own extent so a thin selection keeps a thin cage.
        pad = np.maximum((hi - lo) * padding, size * 1e-3)
        self.lo, self.hi = lo - pad, hi + pad
        self.points = self.evaluate()

    def volume(self):
        area = (self.hi - self.lo).prod(1)
        return float(((area[:-1] + area[1:]) / 2 * np.linalg.norm(np.diff(self.centers, axis=0), axis=1)).sum())

    def evaluate(self):
        ns, nt, nu = self.divisions
        tj = self.lo[:, None, 0] + (self.hi - self.lo)[:, None, 0] * np.linspace(0, 1, nt)[None]
        uk = self.lo[:, None, 1] + (self.hi - self.lo)[:, None, 1] * np.linspace(0, 1, nu)[None]
        return (self.centers[:, None, None] + self.sides[:, None, None] * tj[:, :, None, None]
                + self.ups[:, None, None] * uk[:, None, :, None])  # (ns, nt, nu, 3)

    def _local(self, p):
        """Station parameter, cell, fraction and section coordinates of each point."""
        ns = self.divisions[0]
        s = np.clip(_project(p, self.centers), 0, ns - 1)
        i = np.minimum(np.floor(s).astype(int), ns - 2); f = s - i
        lerp = lambda v: v[i] * (1 - f[:, None]) + v[i + 1] * f[:, None]
        local = p - lerp(self.centers)
        return s, i, f, np.stack(((local * lerp(self.sides)).sum(1), (local * lerp(self.ups)).sum(1)), 1)

    def parameters(self, points):
        """(s, t, u) lattice coordinates of rest points, clamped to the cage."""
        ns, nt, nu = self.divisions
        s, i, f, coords = self._local(np.asarray(points, float))
        f = f[:, None]
        lo = self.lo[i] * (1 - f) + self.lo[i + 1] * f
        hi = self.hi[i] * (1 - f) + self.hi[i + 1] * f
        span = np.maximum(hi - lo, 1e-12)
        t = np.clip((coords[:, 0] - lo[:, 0]) / span[:, 0] * (nt - 1), 0, nt - 1)
        u = np.clip((coords[:, 1] - lo[:, 1]) / span[:, 1] * (nu - 1), 0, nu - 1)
        return s, t, u


def weights(x, count, influence):
    """Smooth local falloff over lattice points; influence is the radius in cells (Maya-like Local Influence)."""
    r = max(float(influence), .51)
    d = np.abs(x[:, None] - np.arange(count)[None]) / r
    w = np.where(d < 1, (1 - d * d) ** 2, 0.)
    return w / w.sum(1, keepdims=True)


def trilinear(cage, s, t, u):
    """Point and Jacobian of the piecewise-trilinear cage at lattice coordinates (s, t, u)."""
    corner, frac = [], []
    for x, n in zip((s, t, u), cage.shape[:3]):
        i = np.clip(np.floor(x).astype(int), 0, n - 2); corner.append(i); frac.append(x - i)
    (i, j, k), (a, b, c) = corner, frac
    point = np.zeros((len(s), 3)); jac = np.zeros((len(s), 3, 3))
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1):
                p = cage[i + di, j + dj, k + dk]
                wa, wb, wc = (a if di else 1 - a), (b if dj else 1 - b), (c if dk else 1 - c)
                sa, sb, sc = (1 if di else -1), (1 if dj else -1), (1 if dk else -1)
                point += (wa * wb * wc)[:, None] * p
                jac[:, :, 0] += (sa * wb * wc)[:, None] * p
                jac[:, :, 1] += (wa * sb * wc)[:, None] * p
                jac[:, :, 2] += (wa * wb * sc)[:, None] * p
    return point, jac


def invert(cage, points, guess, iterations=20):
    """Lattice coordinates of points inside an arbitrary (hand-edited) cage, by Newton from a guess."""
    limits = np.array(cage.shape[:3]) - 1.
    x = np.clip(np.stack(guess, 1).astype(float), 0, limits)
    for _ in range(iterations):
        point, jac = trilinear(cage, *x.T)
        try:
            step = np.linalg.solve(jac, (points - point)[..., None])[..., 0]
        except np.linalg.LinAlgError:
            step = np.einsum('nij,nj->ni', np.linalg.pinv(jac), points - point)
        x = np.clip(x + np.clip(step, -.5, .5), 0, limits)
    return tuple(x.T)


class Binding:
    """Rest points + rest cage; deformed points follow the cage's displacement."""
    def __init__(self, points, cage, influence=1.5):
        self.rest = np.asarray(points, float); self.cage = cage; self.cage_rest = cage.points.copy()
        self.params = cage.parameters(self.rest)
        self.set_influence(influence)

    def reshape(self, points, cage_points):
        """Adopt a hand-edited cage as the new rest shape without moving the points."""
        self.rest = np.asarray(points, float)
        self.params = invert(np.asarray(cage_points, float), self.rest, self.params)
        self.cage_rest = np.asarray(cage_points, float).copy()
        self.set_influence(self.influence)

    def set_influence(self, influence):
        ns, nt, nu = self.cage.divisions
        self.influence = influence
        self.w = [weights(x, n, influence) for x, n in zip(self.params, (ns, nt, nu))]
        k = ns * nt * nu
        # Dense weights make each drag a single matrix product; skip when it would not fit in ~120 MB.
        self.dense = (np.einsum('ni,nj,nk->nijk', *self.w).reshape(len(self.rest), k).astype(np.float32)
                      if len(self.rest) * k <= 3e7 else None)

    def deform(self, cage_points):
        delta = np.asarray(cage_points, float).reshape(self.cage_rest.shape) - self.cage_rest
        if self.dense is not None:
            return self.rest + self.dense @ delta.reshape(-1, 3).astype(np.float32)
        ws, wt, wu = self.w
        return self.rest + np.einsum('ni,nj,nk,ijkc->nc', ws, wt, wu, delta, optimize=True)


def to_maya_order(points):
    """(ns, nt, nu, 3) -> flat list in Maya's pt[s][t][u] order (s fastest)."""
    return points.transpose(2, 1, 0, 3).reshape(-1, 3)


def from_maya_order(flat, divisions):
    ns, nt, nu = divisions
    return np.asarray(flat, float).reshape(nu, nt, ns, 3).transpose(2, 1, 0, 3)


if __name__ == '__main__':  # self-check: identity at rest, bent arc contained, translation reproduced
    a = np.linspace(-1., 1., 400)
    arc = np.stack((np.sin(a) * 5, np.cos(a) * 5 - 5, np.tile([0., .3], 200)), 1) + np.random.default_rng(1).normal(0, .05, (400, 3))
    cage = Cage(arc, (5, 3, 2))
    b = Binding(arc, cage)
    assert np.allclose(b.deform(cage.points), arc)
    moved = cage.points + [1, 2, 3]
    assert np.allclose(b.deform(moved), arc + [1, 2, 3], atol=1e-4)
    world = Cage(arc, (5, 3, 2), axes=np.eye(3), follow=False)
    assert np.allclose(np.abs(world.sides[0]), [0, 1, 0]) and np.allclose(world.centers[:, 1], world.centers[0, 1])
    assert np.allclose(order_axes(arc, np.eye(3), 2)[0], [0, 0, 1])
    strip = np.stack((np.zeros(50), np.linspace(0, 10, 50), np.tile([0., .2], 25)), 1)
    thin = Cage(strip, (3, 2, 2), .05, axes=[[0, 1, 0], [0, 0, 1], [1, 0, 0]])
    assert (thin.hi - thin.lo).max() < .3  # 0.2-wide strip, 10 long: cage stays ~0.2 wide
    # Curved thin bar (r=8, 0.3 thick): sections hug it instead of spanning the neighbours' sag.
    ang = np.linspace(-.6, .6, 600)
    bar = np.concatenate([np.stack((np.sin(ang) * (8 + o), np.cos(ang) * (8 + o), np.full(600, z)), 1)
                          for o in (0, .3) for z in (0, .3)])
    for ns in (2, 3, 5, 8):
        tight = Cage(bar, (ns, 2, 2), 0.)
        _, _, _, c = tight._local(bar); s, i, f, _ = tight._local(bar); f = f[:, None]
        lo = tight.lo[i] * (1 - f) + tight.lo[i + 1] * f; hi = tight.hi[i] * (1 - f) + tight.hi[i + 1] * f
        assert np.all(c >= lo - 1e-6) and np.all(c <= hi + 1e-6), ns  # everything inside
        sag = 8 * (1 - np.cos(1.2 / (ns - 1) / 2))  # chord sag of one cell
        assert (tight.hi - tight.lo).max() < .3 + 2.5 * sag + .1, (ns, (tight.hi - tight.lo).max(), sag)
    assert np.allclose(from_maya_order(to_maya_order(cage.points), (5, 3, 2)), cage.points)
    mid = cage.centers[2]
    assert np.linalg.norm(mid - arc.mean(0)) > .3  # centreline follows the bend, not the chord
    assert abs(tightest(bar, np.eye(3), (4, 2, 2))[0] @ [1, 0, 0]) > .99  # Auto S runs along the bent bar
    # Hand-edited cage: inversion recovers coordinates, and the new rest is an identity.
    edited = cage.points + np.random.default_rng(2).normal(0, .05, cage.points.shape)
    st = np.stack([np.random.default_rng(3).uniform(0, n - 1, 300) for n in (5, 3, 2)], 1)
    inside, _ = trilinear(edited, *st.T)
    found = np.stack(invert(edited, inside, (st + .2).clip(0).T), 1)
    assert np.allclose(trilinear(edited, *found.T)[0], inside, atol=1e-6)
    b.reshape(arc, edited)
    assert np.allclose(b.deform(edited), arc)
    shifted = edited.copy(); shifted[2] += [0, 1, 0]
    assert np.abs(b.deform(shifted) - arc).max() > .3
    print('conform lattice geometry ok')
