"""Support loops of a subdivision cage: the narrow strips along a corner.

A bundle of strips lies between two large regions (its parents). The strips on
one side of the true corner join one parent, the rest the other: the support
loops go away whole and no vertex moves.
"""
from collections import defaultdict

import numpy as np

import model_pack_lp_features as lp_features


def _shared(faces, regions):
    """{region: {neighbour region: [edges between them]}}."""
    region_of = {face: index for index, (members, _) in enumerate(regions) for face in members}
    shared = defaultdict(lambda: defaultdict(list))
    for edge, owners in lp_features.edge_table(faces).items():
        if len(owners) != 2:
            continue
        r1, r2 = region_of.get(owners[0]), region_of.get(owners[1])
        if r1 is None or r2 is None or r1 == r2:
            continue
        shared[r1][r2].append(edge)
        shared[r2][r1].append(edge)
    return shared


def band_sides(points, faces, regions, band):
    """(parent a, parent b, strips ordered from a to b, creases) or None.

    creases[k] holds the edges between [a, *strips, b][k] and [a, *strips, b][k + 1].
    None unless the strips form one chain along their long sides with a different
    region outside the band at each end."""
    shared = _shared(faces, regions)
    inside = set(band)

    def length(edges):
        return sum(float(np.linalg.norm(points[a] - points[b])) for a, b in edges)

    long_sides = {}
    for strip in inside:
        ranked = sorted(shared[strip], key=lambda other: -length(shared[strip][other]))
        if len(ranked) < 2:
            return None
        long_sides[strip] = ranked[:2]
    ends = [strip for strip in inside if any(other not in inside for other in long_sides[strip])]
    if not ends:
        return None
    start = ends[0]
    first = next(other for other in long_sides[start] if other not in inside)
    chain, previous, current = [first], first, start
    while current in inside:
        if current in chain or previous not in long_sides[current]:
            return None
        chain.append(current)
        previous, current = current, next(
            (other for other in long_sides[current] if other != previous), None)
        if current is None:
            return None
    chain.append(current)
    a, *strips, b = chain
    if a == b or set(strips) != inside:
        return None
    return a, b, strips, [shared[x][y] for x, y in zip(chain, chain[1:])]


def merge_regions(points, faces, regions, groups):
    """Each group of region indices becomes one region; the rest keep their order
    after the merged ones. None when a merged outline cannot be traced."""
    from model_pack_boolean_geometry import loops as trace

    kept = {vertex for _, region_loops in regions for loop in region_loops for vertex in loop}
    merged, used = [], set()
    for group in groups:
        members = sorted(face for index in group for face in regions[index][0])
        edges = set()
        for face in members:
            ring = faces[face]
            for a, b in zip(ring, (*ring[1:], ring[0])):
                if (b, a) in edges:
                    edges.remove((b, a))
                elif (a, b) in edges:
                    return None
                else:
                    edges.add((a, b))
        try:
            outlines = trace(sorted(edges))
        except ValueError:
            return None
        # vertices the feature plan dropped from straight outlines stay dropped
        outlines = [[vertex for vertex in loop if vertex in kept] for loop in outlines]
        if not outlines or min(map(len, outlines)) < 3:
            return None
        areas = [np.linalg.norm(np.cross(points[loop], np.roll(points[loop], -1, axis=0)).sum(0))
                 for loop in outlines]
        merged.append((members, [outlines[k] for k in sorted(range(len(outlines)),
                                                              key=lambda k: -areas[k])]))
        used |= set(group)
    return merged + [region for index, region in enumerate(regions) if index not in used]
