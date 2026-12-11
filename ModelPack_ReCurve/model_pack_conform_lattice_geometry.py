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
        # First pass: section centroids along the principal axis give the bend.
        stations = np.linspace(along.min(), along.max(), ns)
        step = max(stations[1] - stations[0], size * 1e-6)
        centers = center + stations[:, None] * axes[0]
        bins = np.clip(np.rint((along - along.min()) / step).astype(int), 0, ns - 1)
        for i in range(ns if follow else 0):
            if np.any(bins == i):
                local = (p[bins == i] - center) @ axes[1:].T
                mid = (local.min(0) + local.max(0)) / 2
                centers[i] = center + stations[i] * axes[0] + mid @ axes[1:]
        # Second pass: resample stations evenly over the points' extent on that curve.
        s = _project(p, centers)
        knots = np.linspace(s.min(), s.max(), ns)
        idx = np.clip(np.floor(knots).astype(int), 0, ns - 2)
        centers = centers[idx] + (knots - idx)[:, None] * (centers[idx + 1] - centers[idx])
        self.centers = centers
        self.sides, self.ups = _frames(centers, axes[1])
        s = _project(p, centers)
        # Pad each section axis by its own extent so a thin selection keeps a thin cage.
        floor = size * 1e-3
        self.lo, self.hi = np.zeros((ns, 2)), np.zeros((ns, 2))
        for i in range(ns):
            near = np.abs(s - i) <= 1.
            local = p[near] - centers[i] if np.any(near) else p - centers[i]
            coords = np.stack((local @ self.sides[i], local @ self.ups[i]), 1)
            lo, hi = coords.min(0), coords.max(0)
            pad = np.maximum((hi - lo) * padding, floor)
            self.lo[i], self.hi[i] = lo - pad, hi + pad
        self.divisions = (ns, nt, nu)
        self.points = self.evaluate()

    def evaluate(self):
        ns, nt, nu = self.divisions
        tj = self.lo[:, None, 0] + (self.hi - self.lo)[:, None, 0] * np.linspace(0, 1, nt)[None]
        uk = self.lo[:, None, 1] + (self.hi - self.lo)[:, None, 1] * np.linspace(0, 1, nu)[None]
        return (self.centers[:, None, None] + self.sides[:, None, None] * tj[:, :, None, None]
                + self.ups[:, None, None] * uk[:, None, :, None])  # (ns, nt, nu, 3)

    def parameters(self, points):
        """(s, t, u) lattice coordinates of rest points, clamped to the cage."""
        p = np.asarray(points, float)
        ns, nt, nu = self.divisions
        s = np.clip(_project(p, self.centers), 0, ns - 1)
        i = np.minimum(np.floor(s).astype(int), ns - 2); f = (s - i)[:, None]
        lerp = lambda v: v[i] * (1 - f) + v[i + 1] * f
        side, up = lerp(self.sides), lerp(self.ups)
        local = p - lerp(self.centers)
        lo, hi = lerp(self.lo), lerp(self.hi)
        span = np.maximum(hi - lo, 1e-12)
        t = np.clip(((local * side).sum(1) - lo[:, 0]) / span[:, 0] * (nt - 1), 0, nt - 1)
        u = np.clip(((local * up).sum(1) - lo[:, 1]) / span[:, 1] * (nu - 1), 0, nu - 1)
        return s, t, u


def weights(x, count, influence):
    """Smooth local falloff over lattice points; influence is the radius in cells (Maya-like Local Influence)."""
    r = max(float(influence), .51)
    d = np.abs(x[:, None] - np.arange(count)[None]) / r
    w = np.where(d < 1, (1 - d * d) ** 2, 0.)
    return w / w.sum(1, keepdims=True)


class Binding:
    """Rest points + rest cage; deformed points follow the cage's displacement."""
    def __init__(self, points, cage, influence=1.5):
        self.rest = np.asarray(points, float); self.cage = cage
        self.params = cage.parameters(self.rest)
        self.set_influence(influence)

    def set_influence(self, influence):
        ns, nt, nu = self.cage.divisions
        self.influence = influence
        self.w = [weights(x, n, influence) for x, n in zip(self.params, (ns, nt, nu))]
        k = ns * nt * nu
        # Dense weights make each drag a single matrix product; skip when it would not fit in ~120 MB.
        self.dense = (np.einsum('ni,nj,nk->nijk', *self.w).reshape(len(self.rest), k).astype(np.float32)
                      if len(self.rest) * k <= 3e7 else None)

    def deform(self, cage_points):
        delta = np.asarray(cage_points, float).reshape(self.cage.points.shape) - self.cage.points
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
    assert np.allclose(from_maya_order(to_maya_order(cage.points), (5, 3, 2)), cage.points)
    mid = cage.centers[2]
    assert np.linalg.norm(mid - arc.mean(0)) > .3  # centreline follows the bend, not the chord
    print('conform lattice geometry ok')
