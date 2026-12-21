//! Distance queries, immutable BVH and mesh simplification. No Maya handles.
//! Inputs are borrowed only for the duration of a call. A tree owns its triangles.
mod bridge;
mod collapse;
mod shading;
mod stage3;
use std::{panic::catch_unwind, slice};
type P = [f64; 3];
fn sub(a: P, b: P) -> P {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}
fn dot(a: P, b: P) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
fn mul(a: P, k: f64) -> P {
    [a[0] * k, a[1] * k, a[2] * k]
}
fn add(a: P, b: P) -> P {
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}

struct Triangle {
    pts: [P; 3],
    edge: [P; 3],
    sq: P,
    ac: P,
    normal: P,
    nn: f64,
    root: f64,
    gram: P,
    den: f64,
}
impl Triangle {
    fn new(a: P, b: P, c: P) -> Self {
        let ab = sub(b, a);
        let ac = sub(c, a);
        let bc = sub(c, b);
        let ca = sub(a, c);
        let normal = [
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        ];
        let nn = dot(normal, normal) + 1e-30;
        let gram = [dot(ac, ac), dot(ac, ab), dot(ab, ab)];
        let den = gram[0] * gram[2] - gram[1] * gram[1] + 1e-30;
        Self {
            pts: [a, b, c],
            edge: [ab, bc, ca],
            sq: [gram[2] + 1e-30, dot(bc, bc) + 1e-30, dot(ca, ca) + 1e-30],
            ac,
            normal,
            nn,
            root: nn.sqrt(),
            gram,
            den,
        }
    }
    // Preserve NumPy's operation order, including projection before subtraction.
    fn interior(&self, p: P) -> f64 {
        let w = dot(sub(p, self.pts[0]), self.normal) / self.nn;
        let v2 = sub(sub(p, mul(self.normal, w)), self.pts[0]);
        let x = dot(v2, self.ac);
        let y = dot(v2, self.edge[0]);
        let [aa, ab, bb] = self.gram;
        let u = (bb * x - ab * y) / self.den;
        let v = (aa * y - ab * x) / self.den;
        if u >= 0. && v >= 0. && u + v <= 1. {
            w.abs() * self.root
        } else {
            f64::INFINITY
        }
    }
    fn edges(&self, p: P) -> f64 {
        let mut d = f64::INFINITY;
        for i in 0..3 {
            let t = (dot(sub(p, self.pts[i]), self.edge[i]) / self.sq[i]).clamp(0., 1.);
            let gap = sub(p, add(self.pts[i], mul(self.edge[i], t)));
            d = d.min(dot(gap, gap));
        }
        d
    }
}
fn local(p: P, tris: &[Triangle], skip: f64) -> f64 {
    let mut best = f64::INFINITY;
    for t in tris {
        best = best.min(t.interior(p));
    }
    if best <= skip {
        return best;
    }
    let mut edge = f64::INFINITY;
    for t in tris {
        edge = edge.min(t.edges(p));
    }
    best.min(edge.sqrt())
}

struct Node {
    lo: P,
    hi: P,
    range: std::ops::Range<usize>,
    end: usize,
}
pub struct Tree {
    tri: Vec<Triangle>,
    nodes: Vec<Node>,
}
impl Tree {
    // Preorder. end skips the complete subtree when its AABB misses the query.
    fn build(&mut self, start: usize, end: usize) {
        let mut lo = [f64::INFINITY; 3];
        let mut hi = [f64::NEG_INFINITY; 3];
        for t in &self.tri[start..end] {
            for p in t.pts {
                for k in 0..3 {
                    lo[k] = lo[k].min(p[k]);
                    hi[k] = hi[k].max(p[k]);
                }
            }
        }
        let id = self.nodes.len();
        self.nodes.push(Node {
            lo,
            hi,
            range: start..end,
            end: 0,
        });
        if end - start > 8 {
            let width = sub(hi, lo);
            let k = (0..3)
                .max_by(|&i, &j| width[i].total_cmp(&width[j]))
                .unwrap();
            let mid = (start + end) / 2;
            let center = |t: &Triangle| t.pts[0][k] + t.pts[1][k] + t.pts[2][k];
            self.tri[start..end]
                .select_nth_unstable_by(mid - start, |a, b| center(a).total_cmp(&center(b)));
            self.build(start, mid);
            self.build(mid, end);
        }
        self.nodes[id].end = self.nodes.len();
    }
    fn query(&self, p: P, cap: f64, cutoff: Option<f64>) -> f64 {
        let mut interior = cap;
        let mut edge = f64::INFINITY;
        let skip = cap * 0.05;
        let mut i = 0;
        while i < self.nodes.len() {
            let node = &self.nodes[i];
            if (0..3).any(|k| p[k] + cap < node.lo[k] || p[k] - cap > node.hi[k]) {
                i = node.end;
                continue;
            }
            i += 1;
            if i != node.end {
                continue;
            }
            for t in &self.tri[node.range.clone()] {
                interior = interior.min(t.interior(p));
                if interior > skip {
                    edge = edge.min(t.edges(p));
                }
                if let Some(tol) = cutoff {
                    if interior <= tol || edge.sqrt() <= tol {
                        return 0.;
                    }
                }
            }
        }
        if interior <= skip {
            interior
        } else {
            interior.min(edge.sqrt())
        }
    }
}

// ABI: counts in triples, contiguous aligned doubles; output holds one double per point.
// A null output requests an all-within-tolerance test. -1 asks Python to retry.
unsafe fn triangles(a: *const P, b: *const P, c: *const P, n: usize) -> Vec<Triangle> {
    let (a, b, c) = (
        slice::from_raw_parts(a, n),
        slice::from_raw_parts(b, n),
        slice::from_raw_parts(c, n),
    );
    (0..n).map(|i| Triangle::new(a[i], b[i], c[i])).collect()
}
#[no_mangle]
pub unsafe extern "C" fn lp_build(a: *const P, b: *const P, c: *const P, n: usize) -> *mut Tree {
    catch_unwind(|| {
        let tri = triangles(a, b, c, n);
        // Nearly singular faces can make the original projection pass outside
        // a triangle box. Delegate those meshes to the original grid.
        if tri
            .iter()
            .any(|t| !t.den.is_finite() || t.den <= 1e-24 || t.den < 1e-10 * t.gram[0] * t.gram[2])
        {
            return std::ptr::null_mut();
        }
        let mut tree = Tree {
            tri,
            nodes: Vec::new(),
        };
        tree.build(0, n);
        Box::into_raw(Box::new(tree))
    })
    .unwrap_or(std::ptr::null_mut())
}
#[no_mangle]
pub unsafe extern "C" fn lp_free(tree: *mut Tree) {
    if !tree.is_null() {
        drop(Box::from_raw(tree));
    }
}
#[no_mangle]
pub unsafe extern "C" fn lp_query(
    tree: *const Tree,
    p: *const P,
    n: usize,
    cap: f64,
    tol: f64,
    out: *mut f64,
) -> i32 {
    catch_unwind(|| {
        let tree = &*tree;
        let points = slice::from_raw_parts(p, n);
        if out.is_null() {
            return points
                .iter()
                .all(|&point| tree.query(point, cap, Some(tol)) <= tol) as i32;
        }
        let distances = slice::from_raw_parts_mut(out, n);
        let fill = |input: &[P], output: &mut [f64]| {
            for (&point, d) in input.iter().zip(output) {
                *d = tree.query(point, cap, None);
            }
        };
        // Most collapse probes are tiny. Only split large independent batches.
        if n >= 4096 {
            let workers = std::thread::available_parallelism().map_or(1, |v| v.get().min(4));
            let chunk = n.div_ceil(workers);
            std::thread::scope(|scope| {
                for (src, dst) in points.chunks(chunk).zip(distances.chunks_mut(chunk)) {
                    scope.spawn(move || fill(src, dst));
                }
            });
        } else {
            fill(points, distances);
        }
        1
    })
    .unwrap_or(-1)
}
#[no_mangle]
pub unsafe extern "C" fn lp_local(
    a: *const P,
    b: *const P,
    c: *const P,
    m: usize,
    p: *const P,
    n: usize,
    skip: f64,
    tol: f64,
    out: *mut f64,
) -> i32 {
    catch_unwind(|| {
        let tris = triangles(a, b, c, m);
        for (i, &point) in slice::from_raw_parts(p, n).iter().enumerate() {
            let d = local(point, &tris, skip);
            if out.is_null() {
                if d > tol {
                    return 0;
                }
            } else {
                out.add(i).write(d);
            }
        }
        1
    })
    .unwrap_or(-1)
}
