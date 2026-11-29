"""Find a complete longitudinal tube rail, preferring cuts in the active UV set."""
from maya.api import OpenMaya as om
from slide_for_maya.core import _mesh_fn


def _checked_rings(md, edges):
    from tube_resection import _order_seam, _extract_rings
    rail, closed = _order_seam(md, edges)
    rings, bands, sides = _extract_rings(md, rail, closed)
    vertices = [v for ring in rings for v in ring]
    faces = [f for _, _, band in bands for f in band]
    if sides < 3 or len(vertices) != len(set(vertices)) or len(faces) != len(set(faces)):
        raise ValueError('Шов не задаёт однозначные кольца трубки.')
    # Every remaining face must belong to one complete end cap. A partial
    # rail or a different shell must never silently disappear during Reset.
    remaining = set(range(len(md.faceVerts))) - set(faces)
    ring_vertices = set(vertices)
    ends = [set(rings[0]), set(rings[-1])] if not closed else []
    while remaining:
        seed = remaining.pop(); stack = [seed]; cap = set()
        while stack:
            face = stack.pop(); fv = md.faceVerts[face]; cap.update(fv)
            for a, b in zip(fv, fv[1:] + fv[:1]):
                adjacent = md.edge_faces(a, b) & remaining
                remaining.difference_update(adjacent); stack.extend(adjacent)
        touch = cap & ring_vertices
        if touch not in ends:
            raise ValueError('Найденный шов не охватывает весь меш. Выберите одну трубку без ответвлений.')
        from tube_resection import _newell, _centroid, _normalize, _dot, _sub, _dist
        boundary = next(r for r in (rings[0], rings[-1]) if set(r) == touch)
        points = [md.P[v] for v in boundary]
        normal = _normalize(_newell(points)); centre = _centroid(points)
        tolerance = max((_dist(p, centre) for p in points), default=1.) * 1e-4 + 1e-7
        if any(abs(_dot(_sub(md.P[v], centre), normal)) > tolerance for v in cap):
            raise ValueError('Шов не доходит до конца трубки, либо торец не плоский. Выберите полный продольный шов.')
        ends.remove(touch)
    if len(md.vertNbrs) != md.fn.numVertices:
        raise ValueError('Меш содержит отдельные вершины.')
    return rings, bands


def automatic_seam(mesh):
    """Return (edge ids, 'uv' or 'topology'); no selection or mesh mutations."""
    from tube_resection import _MeshData
    fn = _mesh_fn(mesh); md = _MeshData(fn.dagPath())
    if any(len(faces) > 2 for faces in md.edgeFaces.values()):
        raise ValueError('Reset Tube: найдены неманифолдные рёбра. Исправьте топологию меша.')
    if not md.vertNbrs: raise ValueError('Reset Tube: меш не содержит рёбер трубки.')
    connected = set(); stack = [next(iter(md.vertNbrs))]
    while stack:
        vertex = stack.pop()
        if vertex in connected: continue
        connected.add(vertex); stack.extend(md.vertNbrs[vertex] - connected)
    if len(connected) != fn.numVertices:
        raise ValueError('Reset Tube: выберите одну связную трубку. В меше есть отдельные оболочки или вершины.')
    pairs = [fn.getEdgeVertices(e) for e in range(fn.numEdges)]
    adjacent = [md.edge_faces(*pair) for pair in pairs]
    eligible = {e for e, faces in enumerate(adjacent)
                if len(faces) == 2 and all(len(md.faceVerts[f]) == 4 for f in faces)}
    incident = {}
    for e in eligible:
        for v in pairs[e]: incident.setdefault(v, []).append(e)

    def walk(start):
        chain = {start}
        for endpoint in pairs[start]:
            edge, vertex = start, endpoint
            while True:
                choices = [e for e in incident[vertex] if e != edge and not adjacent[e] & adjacent[edge]]
                if not choices: break
                if len(choices) != 1: return None, chain
                nxt = choices[0]
                if nxt in chain:
                    if nxt != start: return None, chain
                    return sorted(chain), chain
                chain.add(nxt)
                a, b = pairs[nxt]; vertex = b if a == vertex else a; edge = nxt
        return sorted(chain), chain

    # UV IDs, rather than coordinates, distinguish sewn and split corners,
    # including cuts whose UV coordinates happen to coincide.
    cuts = set()
    try:
        counts, ids = fn.getAssignedUVs(); corners = []; offset = 0
        for face, fv in enumerate(md.faceVerts):
            count = counts[face]
            corners.append(dict(zip(fv, ids[offset:offset + count])) if count == len(fv) else {})
            offset += count
        for e in eligible:
            f, g = adjacent[e]; a, b = pairs[e]
            if a in corners[f] and b in corners[f] and a in corners[g] and b in corners[g]:
                if any(corners[f][v] != corners[g][v] for v in (a, b)): cuts.add(e)
    except RuntimeError:
        pass
    visited = set(); candidates = []
    for edge in sorted(eligible):
        if edge in visited: continue
        chain, seen = walk(edge); visited.update(seen)
        if chain is None: continue
        degrees = {}
        length = 0.
        for e in chain:
            a, b = pairs[e]
            degrees[a] = degrees.get(a, 0) + 1; degrees[b] = degrees.get(b, 0) + 1
            length += (om.MPoint(md.P[a]) - om.MPoint(md.P[b])).length()
        uv = all(e in cuts for e in chain)
        candidates.append((uv, any(d == 1 for d in degrees.values()), length, chain))
    # A complete UV rail takes precedence. Open rails precede transverse loops;
    # for a closed tube the longer loop normally follows the tube's centreline.
    candidates.sort(key=lambda c: (-c[0], -c[1], -c[2], c[3][0]))
    for uv, _, _, chain in candidates:
        try: _checked_rings(md, chain)
        except (ValueError, RuntimeError): continue
        return chain, 'uv' if uv else 'topology'
    raise ValueError('Reset Tube: не удалось найти продольный шов. Нужна цельная трубка из рядов квадов '
                     'с одинаковым числом вершин в кольцах. Выберите шов вручную или исправьте топологию.')
