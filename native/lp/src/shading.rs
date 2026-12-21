use super::{dot, mul, P};
use std::{panic::catch_unwind, slice};

/// Compare corner normals at both ends of each manifold edge. An uncertain
/// result requests the original Maya computation (particularly at thresholds).
#[no_mangle]
pub unsafe extern "C" fn lp_normal_breaks(
    normals: *const P,
    normal_count: usize,
    vertices: *const usize,
    vertex_count: usize,
    ids: *const usize,
    id_count: usize,
    sizes: *const usize,
    counts: *const usize,
    face_count: usize,
    edges: *const [usize; 4],
    edge_count: usize,
    limit: f64,
    output: *mut u8,
) -> i32 {
    catch_unwind(|| {
        let normals = slice::from_raw_parts(normals, normal_count);
        let vertices = slice::from_raw_parts(vertices, vertex_count);
        let ids = slice::from_raw_parts(ids, id_count);
        let sizes = slice::from_raw_parts(sizes, face_count);
        let counts = slice::from_raw_parts(counts, face_count);
        let edges = slice::from_raw_parts(edges, edge_count);
        let output = slice::from_raw_parts_mut(output, edge_count);
        let mut unit = Vec::with_capacity(normal_count);
        for &normal in normals {
            let length = dot(normal, normal).sqrt();
            if !length.is_finite() || length < 1e-12 {
                return 0;
            }
            unit.push(mul(normal, 1.0 / length));
        }
        let mut ranges = Vec::with_capacity(face_count);
        let (mut vertex_offset, mut id_offset) = (0usize, 0usize);
        for (&size, &count) in sizes.iter().zip(counts) {
            let Some(v) = vertices.get(vertex_offset..vertex_offset.saturating_add(size)) else {
                return 0;
            };
            let Some(i) = ids.get(id_offset..id_offset.saturating_add(count)) else {
                return 0;
            };
            if size == count {
                ranges.push(Some((v, i)));
            } else {
                ranges.push(None);
            }
            vertex_offset += size;
            id_offset += count;
        }
        for (&[a, b, v0, v1], flag) in edges.iter().zip(output) {
            *flag = 0;
            let (Some(a), Some(b)) = (ranges.get(a), ranges.get(b)) else {
                return 0;
            };
            let (Some((av, ai)), Some((bv, bi))) = (a, b) else {
                continue;
            };
            for v in [v0, v1] {
                // Python dictionaries use the last corner when a face repeats a vertex.
                let Some(i) = av
                    .iter()
                    .rposition(|&x| x == v)
                    .and_then(|i| unit.get(ai[i]))
                else {
                    return 0;
                };
                let Some(j) = bv
                    .iter()
                    .rposition(|&x| x == v)
                    .and_then(|j| unit.get(bi[j]))
                else {
                    return 0;
                };
                let d = dot(*i, *j);
                if (d - limit).abs() < 1e-12 {
                    return 0;
                }
                if d < limit {
                    *flag = 1;
                    break;
                }
            }
        }
        1
    })
    .unwrap_or(0)
}

/// Classify angles far from the two thresholds, leaving sample-based votes and
/// borderline angles for Maya.
#[no_mangle]
pub unsafe extern "C" fn lp_edge_classes(
    normals: *const P,
    normal_count: usize,
    faces: *const [usize; 2],
    edge_count: usize,
    soft: f64,
    hard: f64,
    output: *mut i8,
) -> i32 {
    catch_unwind(|| {
        let normals = slice::from_raw_parts(normals, normal_count);
        let faces = slice::from_raw_parts(faces, edge_count);
        let output = slice::from_raw_parts_mut(output, edge_count);
        for (&[a, b], flag) in faces.iter().zip(output) {
            let (Some(a), Some(b)) = (normals.get(a), normals.get(b)) else {
                return 0;
            };
            let d = dot(*a, *b);
            *flag = if d > soft + 1e-12 {
                1
            } else if d < hard - 1e-12 {
                0
            } else {
                -1
            };
        }
        1
    })
    .unwrap_or(0)
}
