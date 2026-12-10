# LP Maker Support-Loop Removal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** LP Maker deletes the support loops of a subdivision cage as whole loops, keeping the real corner edge in place; the real corner is chosen on the smoothed High.

**Architecture:** Pure-numpy helpers in a new `model_pack_lp_support.py` order the strips of a support bundle and merge regions. `_feature_quads` in `model_pack_lp_core.py` replaces the bevel "fold" with: bundles from the existing `_bevel_strips` → corner crease chosen by smoothed-High normals → strips merged into the parent on their side. `_feature_cleanup` falls back to the 0.1.181 path when the result fails the shape check.

**Tech Stack:** Python 3 in Maya 2025 mayapy, numpy, maya.cmds (`polySmooth` on a temp copy), OpenMaya 2 (`MMeshIntersector`).

**Spec:** `docs/superpowers/specs/2026-12-06-lp-maker-unbevel-design.md`

## Global Constraints

- No vertex is moved or welded: Low vertices are a subset of High vertices.
- Bundle = band from `_bevel_strips(points, faces, regions, check.size * BEVEL_REACH, check.size * BEVEL_TINY)`; `BEVEL_REACH = 0.02`, `BEVEL_TINY = 0.002` (existing).
- Smoothed High: `cmds.polySmooth(copy, method=0, divisions=2, keepBorder=1, constructionHistory=False)` on a temporary duplicate.
- Corner crease = candidate whose mean smoothed normal (closest point at each crease edge midpoint) has the smallest angle to the normalized bisector of the two parent normals (area-weighted region normals).
- `model_pack_bevel` is not imported.
- The source High and Undo/Redo are never affected; temporary nodes are deleted, also on error.
- Workflow from `AGENTS.md`: `--prepare` → isolated tests → `--publish` → read `.modelpack_updates/status-<pid>.json`. New file must be added to `package_manifest.json` `files`.
- No git commits unless the user asks.

## Review Focus

- Corners where three bundles meet: leftover narrow corner regions may stay as slivers; report with a picture (spec leaves this to the user), do not invent a rule (Task 3).
- A band whose strips do not form a single chain between exactly two parents (T-junction, three parents): `band_sides` returns `None` and the band is left untouched (Task 1 test).
- Shape-check rejection: fallback must reproduce the 0.1.181 output exactly (Task 2 test).
- Materials: a merge across a material border must not happen — bands touching two shaders are left untouched (Task 2 test with two lamberts).
- Merged region whose loops cannot be traced (`_patch_loops`-style tracing returns `None`): band left untouched, no exception (Task 1 test).

---

### Task 1: Pure helpers — strip order and region merge

**Files:**
- Create: `ModelPack_ReCurve/model_pack_lp_support.py`
- Modify: `ModelPack_ReCurve/package_manifest.json` (add `"model_pack_lp_support.py"` to `files`)
- Test: `.maya-tests/check_lp_maker.py`

**Interfaces:**
- Produces:
  - `band_sides(faces: list[tuple[int, ...]], regions: list[tuple[list[int], list[list[int]]]], band: list[int]) -> tuple[int, int, list[int], list[list[tuple[int, int]]]] | None` — `(parent_a, parent_b, strips ordered from a to b, creases)`; `creases[k]` = vertex-pair edges of the boundary between `[a, *strips, b][k]` and `[a, *strips, b][k+1]`, so `len(creases) == len(strips) + 1`. `None` unless the band touches exactly two non-band regions along its long sides and its strips form one chain.
  - `merge_regions(faces, regions, groups: list[set[int]]) -> list[tuple[list[int], list[list[int]]]] | None` — each group of region indices becomes one region (members united, loops traced from the united faces, outer loop first by area as in `lp_features.plan`); untouched regions keep their order after the merged ones; `None` if any merged loop cannot be traced.

- [ ] **Step 1: Write the failing tests** — a synthetic L-profile, no Maya scene needed:

```python
def _l_profile(self):
    # top face y=1 (x 0..0.8), two support strips bending 45° each, side face x=1 (y 0..0.8); depth z 0..2
    section = [(0, 1), (0.8, 1), (0.95, 0.95), (1, 0.8), (1, 0)]
    pts = [(x, y, z) for z in (0.0, 2.0) for x, y in section]
    n = len(section)
    faces = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
    return np.array(pts, float), faces

def test_support_band_sides_orders_strips_between_parents(self):
    import model_pack_lp_support as support
    points, faces = self._l_profile()
    regions = [([f], [list(faces[f])]) for f in range(4)]
    a, b, strips, creases = support.band_sides(faces, regions, [1, 2])
    self.assertEqual({a, b}, {0, 3})
    self.assertEqual(strips, [1, 2] if a == 0 else [2, 1])
    self.assertEqual(len(creases), 3)
    self.assertIsNone(support.band_sides(faces, regions, [1]))     # strip 1 touches strip 2, not two parents

def test_support_merge_regions_unites_faces_and_traces_loops(self):
    import model_pack_lp_support as support
    points, faces = self._l_profile()
    regions = [([f], [list(faces[f])]) for f in range(4)]
    merged = support.merge_regions(faces, regions, [{0, 1}, {2, 3}])
    self.assertEqual(sorted(sorted(m) for m, _ in merged), [[0, 1], [2, 3]])
    self.assertTrue(all(len(loops) == 1 and len(loops[0]) == 6 for _, loops in merged))
```

- [ ] **Step 2: Run to verify they fail** — `mayapy .maya-tests/check_lp_maker.py LPMaker.test_support_band_sides_orders_strips_between_parents LPMaker.test_support_merge_regions_unites_faces_and_traces_loops` (isolated env). Expected: ERROR `No module named 'model_pack_lp_support'`.

- [ ] **Step 3: Implement both functions** in `model_pack_lp_support.py`; loop tracing via `model_pack_boolean_geometry.loops` on the directed boundary edges (same approach as `core._patch_loops`).

- [ ] **Step 4: Run to verify they pass.** Expected: OK.

---

### Task 2: Support-loop removal in the feature cleanup

**Files:**
- Modify: `ModelPack_ReCurve/model_pack_lp_core.py` — `_feature_quads` (replace the fold loop), `_feature_cleanup` (fallback); keep `_bevel_strips`; delete constants that become unused (`BULGE_CAP`, `THIN_STRIP`, `BEVEL_ALONG` only if `_bevel_strips` no longer reads it).
- Test: `.maya-tests/check_lp_maker.py`

**Interfaces:**
- Consumes: `band_sides`, `merge_regions` (Task 1).
- Produces: `_support_corner(intersector: om.MMeshIntersector, points: np.ndarray, creases: list[list[tuple[int, int]]], normal_a: np.ndarray, normal_b: np.ndarray) -> int` (index into `creases`); `_feature_quads(..., support=True)`; `_feature_cleanup` signature unchanged.

- [ ] **Step 1: Write the failing tests**

```python
def test_removes_support_loops_of_example3_bracket(self):
    directory = Path(os.environ["LP_MAKER_EXAMPLES_DIR"])
    cmds.file((directory / "Example3.ma").as_posix(), open=True, force=True)
    high = cmds.ls("mesh_4_highShape", long=True)[0]
    points, faces = world_points(mesh_fn(high)), core._faces(mesh_fn(high))
    result = core.make_lp(high.rsplit("|", 1)[0])
    self.assertLess(result["topology"]["triangles"], 124)          # 0.1.181: 124, artist: 22
    low = world_points(mesh_fn(result["mesh"]))
    distance = np.min(np.linalg.norm(low[:, None] - points[None], axis=-1), axis=1)
    self.assertLess(distance.max(), 1e-5)                          # no vertex moved
    np.testing.assert_array_equal(world_points(mesh_fn(high)), points)
    self.assertEqual(core._faces(mesh_fn(high)), faces)
    self.assertEqual(len(cmds.ls(type="mesh", noIntermediate=True)), 13)   # 12 scene meshes + Low, no temp copy left

def test_support_removal_rejected_by_shape_check_falls_back(self):
    cube = cmds.polyCube(width=10, height=10, depth=10, constructionHistory=False)[0]
    cmds.polyBevel3(cube, fraction=0.05, segments=2, constructionHistory=False)
    original = core._feature_quads
    try:
        core._feature_quads = lambda *a, **k: original(*a, **{**k, "support": False})
        plain = core.make_lp(cube)
        expected = (core._topology(plain["mesh"]), world_points(mesh_fn(plain["mesh"])))
        cmds.delete(plain["name"])
    finally:
        core._feature_quads = original
    accepts = core._ShapeCheck.accepts
    calls = []
    core._ShapeCheck.accepts = lambda check, *a, **k: bool(calls.append(1)) or (len(calls) > 1 and accepts(check, *a, **k))
    try:
        result = core.make_lp(cube)
    finally:
        core._ShapeCheck.accepts = accepts
    self.assertEqual(core._topology(result["mesh"]), expected[0])
    np.testing.assert_allclose(world_points(mesh_fn(result["mesh"])), expected[1], atol=1e-6)
```

Two-material case: the bevelled cube above with the faces of one side on a second `lambert`; assert both shaders remain on the Low (`cmds.listSets(object=result["mesh"], type=1)` contains both SGs).

- [ ] **Step 2: Run to verify they fail.** Expected: `test_removes_support_loops_of_example3_bracket` FAIL `124 not less than 124`.

- [ ] **Step 3: Implement**

In `_feature_quads(points, faces, settings, check, progress, face_labels=None, support=True)`: after `plan`, when `support`: build the smoothed temp copy once (constraint above) and its `MMeshIntersector`; for each band from `_bevel_strips`: `band_sides` → skip on `None` or when the band's faces carry more than one `face_labels` value; parent normals = area-weighted normals of the parent regions; `k = _support_corner(...)`; collect groups `{a, *strips[:k]}` and `{b, *strips[k:]}`; one `merge_regions` call for all bands (a band whose groups overlap an earlier band's groups is skipped); on `None` keep the unmerged regions. Delete the temp copy in `finally`. Then `cut(regions)` as now. When `support` is False: regions straight from `plan` (0.1.181 path).
In `_feature_cleanup`: if `check.accepts(...)` rejects the support result, rebuild once with `support=False`.

- [ ] **Step 4: Run the whole LP suite** — `mayapy .maya-tests/check_lp_maker.py`. Expected: `OK`. A failing triangle limit may only be lowered.

---

### Task 3: Verify against the references and publish

- [ ] **Step 1:** LP Maker on all 6 pairs of `Example3.ma`; triangles next to 0.1.181 (418/204/587/124/210/126) and artist (184/132/195/22/150/110); close-ups of pair 3 plate corners and pair 4 long edges and corners. Expected: support loops along edges gone, corner edges in place, counts below 0.1.181.
- [ ] **Step 2:** Pair 4 inner corner: report whether the black triangle (flipped or degenerate face) is gone; if not, name the face — no fix in this plan. Report leftover corner slivers where three bundles meet, with a picture.
- [ ] **Step 3:** `mayapy tools/publish_model_pack.py --prepare`; `.maya-tests/check_draft.py` (isolated env, `QT_QPA_PLATFORM=offscreen`). Expected: `CHECKS N FAILURES 0 ERRORS 0`.
- [ ] **Step 4:** `mayapy tools/publish_model_pack.py --publish`; read the newest `.modelpack_updates/status-<pid>.json`. Expected: `applied`, or `waiting` with an active tool — report the state, never close the user's tool.
