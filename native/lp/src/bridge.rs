//! One synchronous call per shell. The caller owns all buffers, including output.
//! Progress can abort on the calling thread. No callback survives this function.
use super::{collapse, Tree, P};
use std::{panic::catch_unwind, ptr, slice};

type Progress = extern "C" fn(f64) -> i32;

/// # Safety
/// All input pointers are non-null, aligned arrays of the lengths supplied.
/// The tree is the live handle built from these faces. Writable arrays are
/// disjoint from all other inputs. Each face can survive at most once and each
/// original face belongs to exactly one survivor. Edges have capacity 3*m+k.
#[no_mangle]
pub unsafe extern "C" fn lp_collapse(
    tree: &Tree,
    vertices: *const P,
    n: usize,
    triangles: *const [usize; 3],
    m: usize,
    features: *const [usize; 2],
    k: usize,
    keep: *const usize,
    kept: usize,
    witness: *const P,
    owners: *const usize,
    samples: usize,
    relative: f64,
    cos_lean: f64,
    cap: f64,
    share: f64,
    callback: Option<Progress>,
    out_faces: *mut [usize; 3],
    counts: *mut usize,
    members: *mut usize,
    out_edges: *mut [usize; 2],
    sizes: *mut usize,
) -> i32 {
    catch_unwind(|| {
        let points = slice::from_raw_parts(vertices, n);
        let faces = slice::from_raw_parts(triangles, m);
        let edges = slice::from_raw_parts(features, k);
        let fixed = slice::from_raw_parts(keep, kept);
        let witness = slice::from_raw_parts(witness, samples);
        let owners = slice::from_raw_parts(owners, samples);
        if tree.tri.len() != m
            || faces
                .iter()
                .flatten()
                .chain(edges.iter().flatten())
                .chain(fixed)
                .any(|&i| i >= n)
            || owners.iter().any(|&i| i >= m)
            || points.iter().flatten().any(|x| !x.is_finite())
        {
            return -1;
        }
        let mut tick = |fraction| callback.is_none_or(|f| f(fraction) != 0);
        let Some((low, stands, lines)) = collapse::reduce(
            points, faces, edges, fixed, tree, witness, owners, relative, cos_lean, cap, share,
            &mut tick,
        ) else {
            return 0;
        };
        if low.is_empty()
            || low.len() > m
            || stands.len() != low.len()
            || lines.len() > 3 * m + k
            || stands.iter().map(Vec::len).sum::<usize>() != m
            || low
                .iter()
                .flatten()
                .chain(lines.iter().flatten())
                .any(|&i| i >= n)
        {
            return -1;
        }
        let mut seen = vec![false; m];
        for &face in stands.iter().flatten() {
            if face >= m || seen[face] {
                return -1;
            }
            seen[face] = true;
        }
        ptr::copy_nonoverlapping(low.as_ptr(), out_faces, low.len());
        ptr::copy_nonoverlapping(lines.as_ptr(), out_edges, lines.len());
        let mut start = 0;
        for (i, group) in stands.iter().enumerate() {
            if group.is_empty() {
                return -1;
            }
            counts.add(i).write(group.len());
            ptr::copy_nonoverlapping(group.as_ptr(), members.add(start), group.len());
            start += group.len();
        }
        sizes.write(low.len());
        sizes.add(1).write(lines.len());
        1
    })
    .unwrap_or(-1)
}
