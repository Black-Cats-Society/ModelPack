use super::{add, dot, local, mul, sub, Tree, Triangle, P};
use std::cmp::Ordering;
use std::collections::{BTreeMap, BTreeSet, BinaryHeap, HashMap};

type Face = [usize; 3];
type Edge = [usize; 2];
type Result = (Vec<Face>, Vec<Vec<usize>>, Vec<Edge>);

fn edge(a: usize, b: usize) -> Edge {
    [a.min(b), a.max(b)]
}

// The original chooses a host using the first face in a CPython set.
// Preserve the slot order of integer-only sets, including deleted entries.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Slot {
    Empty,
    Deleted,
    Occupied(usize),
}

struct Fan {
    slots: Vec<Slot>,
    used: usize,
    fill: usize,
}

impl Fan {
    fn new() -> Self {
        Self {
            slots: vec![Slot::Empty; 8],
            used: 0,
            fill: 0,
        }
    }

    fn iter(&self) -> impl Iterator<Item = usize> + '_ {
        self.slots.iter().filter_map(|s| match s {
            Slot::Occupied(i) => Some(*i),
            _ => None,
        })
    }

    fn find(&self, value: usize) -> (usize, bool) {
        let mask = self.slots.len() - 1;
        let mut perturb = value;
        let mut i = value & mask;
        let mut deleted = None;
        loop {
            let probes = if i + 9 <= mask { 9 } else { 0 };
            for j in i..=i + probes {
                match self.slots[j] {
                    Slot::Empty => return (deleted.unwrap_or(j), false),
                    Slot::Occupied(n) if n == value => return (j, true),
                    Slot::Deleted => deleted = Some(j),
                    _ => {}
                }
            }
            perturb >>= 5;
            i = (i.wrapping_mul(5).wrapping_add(1).wrapping_add(perturb)) & mask;
        }
    }

    fn insert(&mut self, value: usize) {
        let (i, found) = self.find(value);
        if found {
            return;
        }
        let empty = self.slots[i] == Slot::Empty;
        self.slots[i] = Slot::Occupied(value);
        self.used += 1;
        if !empty {
            return;
        }
        self.fill += 1;
        if self.fill * 5 >= (self.slots.len() - 1) * 3 {
            let target = self.used * if self.used > 50000 { 2 } else { 4 };
            let mut size = 8;
            while size <= target {
                size *= 2;
            }
            let old = std::mem::replace(&mut self.slots, vec![Slot::Empty; size]);
            self.fill = self.used;
            for slot in old {
                if let Slot::Occupied(n) = slot {
                    let (i, _) = self.find(n);
                    self.slots[i] = slot;
                }
            }
        }
    }

    fn remove(&mut self, value: usize) {
        let (i, found) = self.find(value);
        if found {
            self.slots[i] = Slot::Deleted;
            self.used -= 1;
        }
    }
}

#[derive(Clone, Copy)]
struct Normal {
    direction: P,
    length: f64,
}

fn normal(points: &[P], face: Face) -> Normal {
    let a = points[face[0]];
    let u = sub(points[face[1]], a);
    let v = sub(points[face[2]], a);
    let direction = [
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    ];
    Normal {
        direction,
        length: dot(direction, direction).sqrt(),
    }
}

#[derive(Clone, Copy)]
struct Candidate {
    length: f64,
    gone: usize,
    stay: usize,
    ver_g: usize,
    ver_s: usize,
}

impl Ord for Candidate {
    fn cmp(&self, other: &Self) -> Ordering {
        // BinaryHeap pops greatest first; Python heapq pops the least tuple.
        other.length.total_cmp(&self.length).then_with(|| {
            (other.gone, other.stay, other.ver_g, other.ver_s)
                .cmp(&(self.gone, self.stay, self.ver_g, self.ver_s))
        })
    }
}
impl PartialOrd for Candidate {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
impl PartialEq for Candidate {
    fn eq(&self, other: &Self) -> bool {
        self.cmp(other) == Ordering::Equal
    }
}
impl Eq for Candidate {}

enum Refusal {
    Fan(usize),
    Ring(usize, usize),
}

struct Move {
    id: usize,
    face: Face,
    normal: Normal,
    covered: Vec<usize>,
}

struct Solver<'a> {
    points: &'a [P],
    tree: &'a Tree,
    witness: &'a [P],
    by_face: Vec<Vec<usize>>,
    relative: f64,
    cos_lean: f64,
    cap: f64,
    share: f64,
    keep: BTreeSet<usize>,
    faces: Vec<Option<Face>>,
    normals: Vec<Normal>,
    high_n: Vec<P>,
    high_area: Vec<f64>,
    stands: Vec<Vec<usize>>,
    fans: Vec<Option<Fan>>,
    features: Vec<BTreeSet<usize>>,
    version: Vec<usize>,
    refused: HashMap<(usize, usize), Refusal>,
    heap: BinaryHeap<Candidate>,
}

impl Solver<'_> {
    fn neighbours(&self, v: usize) -> BTreeSet<usize> {
        self.fans[v]
            .as_ref()
            .unwrap()
            .iter()
            .flat_map(|i| self.faces[i].unwrap())
            .filter(|&x| x != v)
            .collect()
    }

    fn push(&mut self, vertices: impl IntoIterator<Item = usize>) {
        let mut done = BTreeSet::new();
        for v in vertices {
            for u in self.neighbours(v).difference(&done).copied() {
                let d = sub(self.points[v], self.points[u]);
                let length = dot(d, d).sqrt();
                let (ver_g, ver_s) = (self.version[v], self.version[u]);
                self.heap.push(Candidate {
                    length,
                    gone: v,
                    stay: u,
                    ver_g,
                    ver_s,
                });
                self.heap.push(Candidate {
                    length,
                    gone: u,
                    stay: v,
                    ver_g: ver_s,
                    ver_s: ver_g,
                });
            }
            done.insert(v);
        }
    }

    fn triangle(&self, face: Face) -> Triangle {
        let [a, b, c] = face.map(|v| self.points[v]);
        Triangle::new(a, b, c)
    }

    fn collapse(&mut self, candidate: Candidate, around: &BTreeSet<usize>) -> bool {
        let Candidate {
            gone, stay, length, ..
        } = candidate;
        let fan_state = self.version[gone];
        let ring_state = around.iter().map(|&x| self.version[x]).sum();
        match self.refused.get(&(gone, stay)) {
            Some(Refusal::Fan(v)) if *v == fan_state => return false,
            Some(Refusal::Ring(v, r)) if *v == fan_state && *r == ring_state => return false,
            _ => {}
        }
        if self.keep.contains(&gone) {
            return false;
        }
        let lines = &self.features[gone];
        if !lines.is_empty() && (lines.len() != 2 || !lines.contains(&stay)) {
            return false;
        }

        let fan: Vec<_> = self.fans[gone].as_ref().unwrap().iter().collect();
        let shared: Vec<_> = fan
            .iter()
            .copied()
            .filter(|&i| self.faces[i].unwrap().contains(&stay))
            .collect();
        let opposite: BTreeSet<_> = shared
            .iter()
            .flat_map(|&i| self.faces[i].unwrap())
            .filter(|&x| x != gone && x != stay)
            .collect();
        if around
            .intersection(&self.neighbours(stay))
            .copied()
            .collect::<BTreeSet<_>>()
            != opposite
        {
            return false;
        }

        let mut moved = Vec::new();
        for &i in &fan {
            if shared.contains(&i) {
                continue;
            }
            let face = self.faces[i]
                .unwrap()
                .map(|v| if v == gone { stay } else { v });
            let n = normal(self.points, face);
            let old = self.normals[i];
            if n.length < 1e-14 || dot(old.direction, n.direction) <= 0.2 * old.length * n.length {
                self.refused.insert((gone, stay), Refusal::Fan(fan_state));
                return false;
            }
            moved.push(Move {
                id: i,
                face,
                normal: n,
                covered: self.stands[i].clone(),
            });
        }
        if moved.is_empty() {
            return false;
        }

        for &i in &shared {
            let third = self.faces[i]
                .unwrap()
                .into_iter()
                .find(|&x| x != gone && x != stay);
            let Some(third) = third else {
                return false;
            };
            let Some(host) = moved
                .iter_mut()
                .find(|m| self.faces[m.id].unwrap().contains(&third))
            else {
                return false;
            };
            host.covered.extend_from_slice(&self.stands[i]);
        }

        for m in &moved {
            let n = m.normal.direction.map(|x| x / m.normal.length);
            let mut area = 0.;
            let mut off_area = 0.;
            for &i in &m.covered {
                area += self.high_area[i];
                if dot(self.high_n[i], n) < self.cos_lean {
                    off_area += self.high_area[i];
                }
            }
            if off_area > self.share * area {
                self.refused.insert((gone, stay), Refusal::Fan(fan_state));
                return false;
            }
        }

        let tol = self.cap.min(self.relative * length);
        let cap = tol * 1.0001;
        if cap > tol {
            for m in &moved {
                let [a, b, c] = m.face.map(|v| self.points[v]);
                let centroid = add(add(a, b), c).map(|x| x / 3.);
                let probes = [
                    centroid,
                    mul(add(a, b), 0.5),
                    mul(add(b, c), 0.5),
                    mul(add(c, a), 0.5),
                ];
                if probes
                    .into_iter()
                    .any(|p| self.tree.query(p, cap, Some(tol)) > tol)
                {
                    self.refused.insert((gone, stay), Refusal::Fan(fan_state));
                    return false;
                }
            }
        }

        let mut tris: Vec<_> = moved.iter().map(|m| self.triangle(m.face)).collect();
        let ring: BTreeSet<_> = around
            .iter()
            .flat_map(|&x| self.fans[x].as_ref().unwrap().iter())
            .filter(|i| !fan.contains(i))
            .collect();
        tris.extend(
            ring.into_iter()
                .map(|i| self.triangle(self.faces[i].unwrap())),
        );
        for &i in &fan {
            for &owner in &self.stands[i] {
                for &w in &self.by_face[owner] {
                    if local(self.witness[w], &tris, tol * 0.05) > tol {
                        self.refused
                            .insert((gone, stay), Refusal::Ring(fan_state, ring_state));
                        return false;
                    }
                }
            }
        }

        for i in shared {
            for x in self.faces[i].take().unwrap() {
                self.fans[x].as_mut().unwrap().remove(i);
            }
        }
        for m in moved {
            self.faces[m.id] = Some(m.face);
            self.normals[m.id] = m.normal;
            self.stands[m.id] = m.covered;
            self.fans[stay].as_mut().unwrap().insert(m.id);
        }
        self.fans[gone] = None;
        for x in std::mem::take(&mut self.features[gone]) {
            if x != stay {
                self.features[x].remove(&gone);
                self.features[x].insert(stay);
                self.features[stay].insert(x);
            }
        }
        self.features[stay].remove(&gone);
        true
    }
}

pub(super) fn reduce(
    points: &[P],
    faces: &[Face],
    feature_edges: &[Edge],
    keep: &[usize],
    tree: &Tree,
    witness: &[P],
    witness_face: &[usize],
    relative: f64,
    cos_lean: f64,
    cap: f64,
    share: f64,
    progress: &mut dyn FnMut(f64) -> bool,
) -> Option<Result> {
    assert_eq!(witness.len(), witness_face.len());
    let mut by_face = vec![Vec::new(); faces.len()];
    for (i, &f) in witness_face.iter().enumerate() {
        by_face[f].push(i);
    }
    let normals: Vec<_> = faces.iter().map(|&t| normal(points, t)).collect();
    let high_n = normals
        .iter()
        .map(|n| n.direction.map(|x| x / (n.length + 1e-30)))
        .collect();
    let high_area = normals.iter().map(|n| n.length / 2.).collect();
    let mut fans: Vec<Option<Fan>> = (0..points.len()).map(|_| None).collect();
    let mut vertices = Vec::new();
    let mut count = BTreeMap::new();
    for (i, &[a, b, c]) in faces.iter().enumerate() {
        for e in [edge(a, b), edge(b, c), edge(c, a)] {
            *count.entry(e).or_insert(0usize) += 1;
        }
        for v in [a, b, c] {
            if fans[v].is_none() {
                vertices.push(v);
            }
            fans[v].get_or_insert_with(Fan::new).insert(i);
        }
    }
    let mut features = vec![BTreeSet::new(); points.len()];
    for [a, b] in count
        .into_iter()
        .filter_map(|(e, n)| if n != 2 { Some(e) } else { None })
        .chain(feature_edges.iter().copied())
    {
        features[a].insert(b);
        features[b].insert(a);
    }
    let mut solver = Solver {
        points,
        tree,
        witness,
        by_face,
        relative,
        cos_lean,
        cap,
        share,
        keep: keep.iter().copied().collect(),
        faces: faces.iter().copied().map(Some).collect(),
        normals,
        high_n,
        high_area,
        stands: (0..faces.len()).map(|i| vec![i]).collect(),
        fans,
        features,
        version: vec![0; points.len()],
        refused: HashMap::new(),
        heap: BinaryHeap::new(),
    };
    let total = vertices.len().max(1);
    solver.push(vertices);
    let mut removed = 0;
    while let Some(c) = solver.heap.pop() {
        if solver.fans[c.gone].is_none()
            || solver.fans[c.stay].is_none()
            || solver.version[c.gone] != c.ver_g
            || solver.version[c.stay] != c.ver_s
        {
            continue;
        }
        let around = solver.neighbours(c.gone);
        if !around.contains(&c.stay) || !solver.collapse(c, &around) {
            continue;
        }
        removed += 1;
        if removed % 200 == 0 && !progress(removed as f64 / total as f64) {
            return None;
        }
        for &x in &around {
            solver.version[x] += 1;
        }
        let changed: Vec<_> = around
            .into_iter()
            .filter(|&x| solver.fans[x].is_some())
            .collect();
        solver.push(changed);
    }

    let mut out = Vec::new();
    let mut stands = Vec::new();
    for (face, region) in solver.faces.into_iter().zip(solver.stands) {
        if let Some(face) = face {
            out.push(face);
            stands.push(region);
        }
    }
    let features: BTreeSet<_> = solver
        .features
        .into_iter()
        .enumerate()
        .flat_map(|(a, neighbours)| neighbours.into_iter().map(move |b| edge(a, b)))
        .collect();
    Some((out, stands, features.into_iter().collect()))
}
