use super::{add, dot, sub, P};
use std::{panic::catch_unwind, slice};

fn cross(a: P, b: P) -> P {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}
fn norm(a: P) -> f64 {
    dot(a, a).sqrt()
}

/// Sum the Newell cross products in polygon order. Caller supplies valid indices.
/// NumPy uses sequential summation on the strided axis of an Nx3 matrix.
#[no_mangle]
pub unsafe extern "C" fn lp_face_cross(
    vertices: *const P,
    n: usize,
    ids: *const usize,
    total: usize,
    offsets: *const usize,
    count: usize,
    output: *mut P,
) -> i32 {
    catch_unwind(|| {
        let v = slice::from_raw_parts(vertices, n);
        let ids = slice::from_raw_parts(ids, total);
        let offsets = slice::from_raw_parts(offsets, count + 1);
        let out = slice::from_raw_parts_mut(output, count);
        if offsets[0] != 0
            || offsets[count] != total
            || offsets.windows(2).any(|w| w[0] > w[1])
            || ids.iter().any(|&i| i >= n)
        {
            return -1;
        }
        for (face, r) in offsets.windows(2).zip(out) {
            let f = &ids[face[0]..face[1]];
            let mut s = [0.; 3];
            for i in 0..f.len() {
                s = add(s, cross(v[f[i]], v[f[(i + 1) % f.len()]]));
            }
            *r = s;
        }
        1
    })
    .unwrap_or(-1)
}

/// Candidate score or negative code: -1 rejected, -2 use Python for uncertainty.
/// Decisions close to thresholds and tied scores are resolved by the caller.
fn score(p: [P; 4], max_fold: f64, corner: f64) -> f64 {
    let edge = std::array::from_fn::<_, 4, _>(|i| sub(p[(i + 1) % 4], p[i]));
    let turns = std::array::from_fn::<_, 4, _>(|i| cross(edge[(i + 3) % 4], edge[i]));
    let normal = turns.into_iter().fold([0.; 3], add);
    let scale = turns.iter().map(|&t| norm(t)).sum::<f64>() * norm(normal);
    if scale == 0. || !scale.is_finite() {
        return -2.;
    }
    let mut total = 0.;
    let eps = 1e-8;
    for i in 0..4 {
        let d = dot(turns[i], normal);
        if d.abs() <= scale * 1e-12 {
            return -2.;
        }
        if d < 0. {
            return -1.;
        }
        let a = edge[(i + 3) % 4];
        let b = edge[i];
        let den = norm(a) * norm(b);
        if den == 0. || !den.is_finite() {
            return -2.;
        }
        let ang = (-dot(a, b) / den).clamp(-1., 1.).acos().to_degrees();
        if (ang - corner).abs() < eps || (ang - (180. - corner)).abs() < eps {
            return -2.;
        }
        if ang < corner || ang > 180. - corner {
            return -1.;
        }
        total += (ang - 90.).abs();
    }
    let n1 = cross(sub(p[1], p[0]), sub(p[3], p[0]));
    let n2 = cross(sub(p[3], p[2]), sub(p[1], p[2]));
    let den = norm(n1) * norm(n2);
    if den == 0. || !den.is_finite() {
        return -2.;
    }
    let fold = (dot(n1, n2) / den).clamp(-1., 1.).acos().to_degrees();
    // acos is ill-conditioned around 0 and 180 degrees.
    if (fold - max_fold).abs() < 1e-5 {
        return -2.;
    }
    if fold > max_fold {
        return -1.;
    }
    if total.is_finite() {
        total
    } else {
        -2.
    }
}

#[no_mangle]
pub unsafe extern "C" fn lp_quad_scores(
    vertices: *const P,
    n: usize,
    quads: *const [usize; 4],
    count: usize,
    max_fold: f64,
    corner: f64,
    output: *mut f64,
) -> i32 {
    catch_unwind(|| {
        let v = slice::from_raw_parts(vertices, n);
        let q = slice::from_raw_parts(quads, count);
        let out = slice::from_raw_parts_mut(output, count);
        if q.iter().flatten().any(|&i| i >= n) || !max_fold.is_finite() || !corner.is_finite() {
            return -1;
        }
        for (ids, r) in q.iter().zip(out) {
            *r = score(ids.map(|i| v[i]), max_fold, corner);
        }
        1
    })
    .unwrap_or(-1)
}

#[no_mangle]
pub unsafe extern "C" fn lp_edge_cos(
    normals: *const P,
    n: usize,
    pairs: *const [usize; 2],
    count: usize,
    out: *mut f64,
) -> i32 {
    catch_unwind(|| {
        let ns = slice::from_raw_parts(normals, n);
        let pairs = slice::from_raw_parts(pairs, count);
        let out = slice::from_raw_parts_mut(out, count);
        if pairs.iter().flatten().any(|&i| i >= n) {
            return -1;
        }
        for (&[a, b], r) in pairs.iter().zip(out) {
            *r = dot(ns[a], ns[b]);
        }
        1
    })
    .unwrap_or(-1)
}
/// Evaluate complete cross sections for one row, respecting prior removals.
/// Cases close to a geometric threshold request the original NumPy test.
fn row_fits(
    v: &[P],
    center: usize,
    ends: [usize; 2],
    dropped: &std::collections::HashMap<usize, [usize; 2]>,
    inner: &std::collections::HashSet<usize>,
    tol: f64,
) -> u8 {
    let [a, b] = ends;
    let left = sub(v[a], v[center]);
    let right = sub(v[b], v[center]);
    let la = dot(left, left);
    let lb = dot(right, right);
    let bend = dot(left, right).powi(2);
    let limit = 0.99 * la * lb;
    if (la.max(lb) - 6. * la.min(lb)).abs() <= 1e-12 * la.max(lb)
        || (bend - limit).abs() <= 1e-12 * la * lb
    {
        return 2;
    }
    if la.max(lb) > 6. * la.min(lb) && bend < limit {
        return 0;
    }
    let mut ids = Vec::with_capacity(16);
    ids.push(center);
    let mut final_ends = ends;
    for x in &mut final_ends {
        let mut prev = center;
        while let Some(&[y, z]) = dropped.get(x) {
            if ids.contains(x) || ids.len() >= 128 {
                return 0;
            }
            ids.push(*x);
            if prev != y && prev != z {
                return 0;
            }
            let next = if y == prev { z } else { y };
            prev = *x;
            *x = next;
        }
    }
    let [a, b] = final_ends;
    if a == b || inner.contains(&a) || inner.contains(&b) {
        return 0;
    }
    let chord = sub(v[b], v[a]);
    let den = dot(chord, chord).max(1e-20);
    for id in ids {
        let delta = sub(v[id], v[a]);
        let t = dot(delta, chord) / den;
        if t.abs() < 1e-12 || (t - 1.).abs() < 1e-12 {
            return 2;
        }
        if t < 0. || t > 1. {
            return 0;
        }
        let error = norm(sub(delta, super::mul(chord, t)));
        let scale = norm(delta).max(norm(chord)).max(tol.abs());
        if (error - tol).abs() <= 1e-12 * scale {
            return 2;
        }
        if error > tol {
            return 0;
        }
    }
    1
}

#[no_mangle]
pub unsafe extern "C" fn lp_rows(
    vertices: *const P,
    n: usize,
    rows: *const [usize; 3],
    count: usize,
    removed: *const [usize; 3],
    nr: usize,
    inner: *const usize,
    ni: usize,
    tol: f64,
    out: *mut u8,
) -> i32 {
    catch_unwind(|| {
        let v = slice::from_raw_parts(vertices, n);
        let rows = slice::from_raw_parts(rows, count);
        let removed = slice::from_raw_parts(removed, nr);
        let inner = slice::from_raw_parts(inner, ni);
        let out = slice::from_raw_parts_mut(out, count);
        if rows
            .iter()
            .flatten()
            .chain(removed.iter().flatten())
            .chain(inner)
            .any(|&i| i >= n)
            || !tol.is_finite()
        {
            return -1;
        }
        let dropped = removed.iter().map(|&[v, a, b]| (v, [a, b])).collect();
        let inner = inner.iter().copied().collect();
        for (&[center, a, b], r) in rows.iter().zip(out) {
            *r = row_fits(v, center, [a, b], &dropped, &inner, tol);
        }
        1
    })
    .unwrap_or(-1)
}
