# LP Maker: чистка выделенного участка — план реализации

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Выделенные вершины/рёбра/полигоны одного меша чистятся удалением точек, граница участка и остальная сетка не меняются.

**Architecture:** Вырезать → вычистить → вшить. Участок переводится в номера полигонов, его точки и полигоны чистятся существующим `_points_quads` с вершинами границы в `keep`; кусок строится `_rebuild_untextured_mesh`, объединяется с копией меша без этих полигонов (`polyUnite`), граничные пары вершин сшиваются `polyMergeVertex`, а результат встаёт на место исходного через существующий `finish_low(in_place=True)`.

**Tech Stack:** Maya 2025 `cmds` + `maya.api.OpenMaya`, numpy, PySide6; тесты — unittest в mayapy.

**Spec:** `docs/superpowers/specs/2026-12-10-lp-maker-region-design.md`

## Global Constraints

- Граница участка заморожена: ни одна вершина на стыке не удаляется и не двигается; полигоны вне участка не меняются.
- Для участка — только удаление точек (`_points_quads`), без `_closed_profile`, `_round_shell`, эталона Example_01.
- Перевод выделения: `polyListComponentConversion(toFace=True, internal=True)` (полигоны, все вершины/рёбра которых выделены).
- Один объект за раз, иначе `ValueError("Выделите участок одного меша.")`.
- Нечего сокращать → `ValueError("Не удалось сократить участок.")`, меш не тронут, шага в истории нет.
- Один шаг Ctrl+Z (chunk «LP Maker» в `Panel.make_lp` уже есть).
- Статус: `Участок: {before} → {after} полигонов`.
- Код — в `model_pack_lp_core.py` (нового файла нет, манифест/установщик/список перезагрузки не трогать).
- Тесты: `.maya-tests/check_lp_maker.py`, запуск с изолированными `MAYA_APP_DIR`, `TEMP`, `TMP`, `MAYA_SKIP_USERSETUP_PY=1`, `QT_QPA_PLATFORM=offscreen`.

## Review Focus

1. Совпадающие, но несвязанные вершины вне участка (соседние оболочки, `test_keeps_coincident_open_rims_apart`) не должны сшиваться — merge только найденных пар граница участка ↔ граница куска.
2. Жёсткие рёбра и материалы вне участка сохраняются после `polyUnite` — тест сравнивает `edge_smoothing` и шейдеры граней вне участка.
3. Участок — вся оболочка (границы нет): работает как чистка целой оболочки без сшивки.
4. Объект с поворотом/масштабом и родителем: участок встаёт на место, мировые позиции границы совпадают.
5. «Триангулировать n-гоны» не трогает n-гоны вне участка.

---

### Task 1: Ядро `clean_region`

**Files:**
- Modify: `ModelPack_ReCurve/model_pack_lp_core.py` (новые функции после `finish_low`)
- Test: `.maya-tests/check_lp_maker.py`

**Interfaces:**
- Produces:
  - `region_faces(selection: list[str]) -> tuple[str, list[int]] | None` — `None`, если в выделении нет компонентов меша; иначе (полный путь shape, отсортированные номера полигонов). `ValueError("Выделите участок одного меша.")` — компоненты на нескольких shape; `ValueError("Выделите полигоны участка целиком.")` — после перевода ноль полигонов.
  - `clean_region(shape: str, faces: list[int], strictness: int = lp_points.DEFAULT_STRICTNESS, triangulate: bool = False, in_place: bool = True) -> dict` — ключи `name` (transform), `mesh` (shape), `before`, `after` (полигоны участка до/после), `topology` (`_topology` всего результата).
- Consumes: `_points`, `_faces`, `_materials`, `_locked_pairs`, `_points_quads`, `_rebuild_untextured_mesh`, `_rebuilt_uv_sets`, `lp_features.face_normals/edge_table/dihedral`, `FEATURE_*`, `finish_low`.

- [ ] **Step 1: Написать падающие тесты** в `LPMaker`:

```python
def _region_box(self):
    cube = cmds.polyCube(width=4, height=4, depth=4, subdivisionsX=4, subdivisionsY=4,
                         subdivisionsZ=4, name="box", constructionHistory=False)[0]
    cmds.xform(cube, translation=(3, 1, -2), rotation=(0, 30, 0), scale=(1, 2, 1))
    shape = core.dag_path(cube).fullPathName()
    top = [i for i in range(mesh_fn(cube).numPolygons)
           if mesh_fn(cube).getPolygonNormal(i).y > 0.9]          # 16 полигонов верха
    return cube, shape, top

def test_region_cleans_only_selected_faces_and_keeps_its_border(self):
    cube, shape, top = self._region_box()
    fn = mesh_fn(cube)
    pts = world_points(fn)
    outside = {i for i in range(fn.numPolygons)} - set(top)
    outside_loops = sorted(tuple(sorted(map(tuple, np.round(pts[list(fn.getPolygonVertices(i))], 5))))
                           for i in outside)
    cmds.select([f"{shape}.f[{i}]" for i in top], replace=True)
    self.assertEqual(core.region_faces(cmds.ls(selection=True)), (shape, top))
    result = core.clean_region(shape, top)
    self.assertEqual(result["name"], "|box")
    self.assertEqual(result["before"], 16)
    self.assertLess(result["after"], 16)
    fn = mesh_fn(result["name"])
    after = world_points(fn)
    loops = [tuple(sorted(map(tuple, np.round(after[list(fn.getPolygonVertices(i))], 5))))
             for i in range(fn.numPolygons)]
    self.assertTrue(set(outside_loops) <= set(loops))        # полигоны вне участка целы
    self.assertEqual(fn.numVertices, 98 - 9)                 # ушли только 9 внутренних точек
    self.assertEqual(fn.numPolygons, len(outside) + result["after"])
    self.assertEqual(len(cmds.polyInfo(result["mesh"], nonManifoldEdges=True) or []), 0)
    self.assertEqual(cmds.polyEvaluate(result["mesh"], shell=True), 1)  # сшито
    cmds.undo()
    self.assertEqual(mesh_fn(cube).numPolygons, 96)

def test_region_converts_vertices_and_edges_without_growing(self):
    cube, shape, top = self._region_box()
    cmds.select(cmds.polyListComponentConversion([f"{shape}.f[{i}]" for i in top], toVertex=True))
    self.assertEqual(core.region_faces(cmds.ls(selection=True))[1], top)
    cmds.select(cmds.polyListComponentConversion([f"{shape}.f[{i}]" for i in top], toEdge=True))
    self.assertEqual(core.region_faces(cmds.ls(selection=True))[1], top)
    cmds.select(cube)
    self.assertIsNone(core.region_faces(cmds.ls(selection=True)))

def test_region_keeps_outside_hard_edges_materials_and_ngons(self):
    # куб: участок — верх; вне участка одна грань-бок в отдельном материале,
    # все рёбра низа жёсткие, полигоны низа слиты в n-гон (polyDelEdge)
    ...  # сравнить шейдер и жёсткость рёбер вне участка до/после clean_region(triangulate=True)

def test_region_does_not_merge_coincident_vertices_outside(self):
    # две плоскости с совпадающими краями в одном меше (как в test_keeps_coincident_open_rims_apart),
    # участок — внутренние полигоны одной; после clean_region число оболочек = 2
    ...

def test_region_of_a_whole_shell_needs_no_seam(self):
    cube, shape, _ = self._region_box()
    result = core.clean_region(shape, list(range(96)))
    self.assertEqual(result["topology"]["vertices"], 8)

def test_region_with_nothing_to_reduce_leaves_mesh_untouched(self):
    cube = cmds.polyCube(name="box", constructionHistory=False)[0]
    shape = core.dag_path(cube).fullPathName()
    with self.assertRaisesRegex(ValueError, "Не удалось сократить участок"):
        core.clean_region(shape, [0])
    self.assertEqual(mesh_fn(cube).numPolygons, 6)
```

Тела двух тестов с `...` исполнитель пишет по описанию в комментарии; утверждения — из Review Focus 1, 2, 5.

- [ ] **Step 2: Запустить — должны упасть** (`AttributeError: ... region_faces`).

Run (Git Bash, из корня workspace):
```bash
S="$SCRATCH/maya"; MAYA_APP_DIR="$S/app" TEMP="$S/tmp" TMP="$S/tmp" MAYA_SKIP_USERSETUP_PY=1 QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 "/c/Program Files/Autodesk/Maya2025/bin/mayapy.exe" .maya-tests/check_lp_maker.py -k region
```

- [ ] **Step 3: `region_faces`** — `cmds.filterExpand(selection, selectionMask=(31, 32, 34))`; нет → `None`. Иначе `polyListComponentConversion(..., toFace=True, internal=True)`, `cmds.ls(flatten=True)`, номера из `.f[i]`, shape — общий у всех.

- [ ] **Step 4: `clean_region`** — порядок:
  1. Массивы исходного: `points=_points(fn)`, `faces=_faces(fn)`, `materials=_materials(fn, inst)`. Вершины участка `R`; граница `seam` = вершины участка, входящие и в полигон вне участка.
  2. Локальная нумерация вершин участка; `locked, keep = _locked_pairs(path, materials)` — оставить пары/вершины внутри участка, переномеровать; `keep |= seam`; `locked |=` рёбра границы участка (рёбра, у которых только один полигон участка).
  3. `settings` как в `_feature_low` (`angle=FEATURE_ANGLE, crease_angle=FEATURE_CREASE, flat_tol=diag*FEATURE_FLAT, straight_angle=FEATURE_ANGLE`), `diag` — диагональ всего меша. `_points_quads(local_points, local_faces, settings, None, progress, labels, strictness)`; `None` или число вершин не уменьшилось → `ValueError("Не удалось сократить участок.")`. `max_steiner=0` уже гарантирует, что на рёбра границы не вставляются точки; добавить `assert` что все `seam` остались в результате.
  4. Жёсткие рёбра и группы материалов куска — как в `_feature_low` (строки после `used = ...`).
  5. `piece = _rebuild_untextured_mesh(path, (shaders, groups), name+"_piece", coords, polygons, hard, _rebuilt_uv_sets(fn))`; если `triangulate` — `finish_low([shape], {"name": piece}, triangulate=True)`.
  6. `holed = cmds.duplicate(transform)`; удалить из него полигоны участка; `united = cmds.polyUnite([holed, piece], constructionHistory=False)`.
  7. Сшивка: в `united` для каждой граничной вершины куска (номер ≥ числа вершин `holed`) найти вершину `holed`-части с той же мировой позицией (допуск `1e-6 * diag`); `cmds.polyMergeVertex(` только эти пары `, distance=1e-6*diag, constructionHistory=False)`. Число пар ≠ `len(seam)` → `RuntimeError`, всё временное удалить.
  8. `in_place`: `finish_low([shape], {"name": united}, in_place=True)` (кладёт форму в исходный transform, сохраняет имя). Иначе — переименовать в `<base>_LP`, переподчинить родителю исходного (как в `make_lp`).
  9. Временные узлы — в `finally`, как в `_combined_low`.

- [ ] **Step 5: Запустить `-k region` и весь `check_lp_maker.py`** — все проходят (кроме skip по Example).

- [ ] **Step 6: Commit** — только если пользователь попросит (в ветке его незакоммиченная работа).

### Task 2: Панель

**Files:**
- Modify: `ModelPack_ReCurve/model_pack_lp_maker.py:91-128` (`Panel.make_lp`), подсказка кнопки (строка 63)
- Test: `.maya-tests/check_lp_maker.py`

**Interfaces:**
- Consumes: `core.region_faces`, `core.clean_region` (Task 1).

- [ ] **Step 1: Падающий тест**

```python
def test_panel_cleans_the_selected_region_in_one_undo_step(self):
    cube, shape, top = self._region_box()
    panel = Panel(None)
    try:
        panel.duplicate.setChecked(False)
        cmds.select([f"{shape}.f[{i}]" for i in top], replace=True)
        panel.make_lp()
    finally:
        panel.duplicate.setChecked(True)
    self.assertRegex(panel.status.text().splitlines()[0], r"^Участок: 16 → \d+ полигонов$")
    self.assertEqual(mesh_fn(cube).numVertices, 89)
    cmds.undo()
    self.assertEqual(mesh_fn(cube).numPolygons, 96)
```

- [ ] **Step 2: Запустить — падает** (панель чистит весь куб).

- [ ] **Step 3:** в `Panel.make_lp` до `selected_meshes()`: `region = core.region_faces(cmds.ls(selection=True))`. Если не `None` — внутри того же chunk и той же защиты `done`/`cmds.undo()` вызвать `core.clean_region(*region, strictness=..., triangulate=..., in_place=not duplicate)`, выделить результат, статус `Участок: {before} → {after} полигонов` + строка `{vertices} вершин · {faces} граней ({quads} quad, {tri_faces} tri)` из `topology`. Иначе — прежний путь. Подсказка кнопки: «Построить Low и сшить стыкующиеся оболочки. С выделенными полигонами/рёбрами/вершинами — чистит только участок. Ctrl+Z — отменить.»

- [ ] **Step 4: Весь `check_lp_maker.py` проходит.**

- [ ] **Step 5: Выпуск** (AGENTS.md): `mayapy tools/publish_model_pack.py --prepare`, затем `--publish`, затем прочитать `.modelpack_updates/status-<pid>.json` и сообщить фактическое состояние.
