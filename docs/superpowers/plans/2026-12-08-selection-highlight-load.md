# Selection-mode highlight without GPU spikes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A selection-mode change repaints the toolbox once instead of ~100 times.

**Architecture:** `NeonTube.set_level` gains an `animate` flag; the selection-mode poller calls the section refresh without animation. Section headers keep one static style sheet and take their colour from the palette.

**Tech Stack:** PySide6 inside Maya 2025 and 2027.

**Spec:** `docs/superpowers/specs/2026-12-08-selection-highlight-load-design.md`

## Global Constraints

- Works in Maya 2025 and Maya 2027 (PySide6 of both).
- The 0.4 s fade stays for tool start/stop.
- Release through `tools/publish_model_pack.py --prepare`, checks, `--publish`, then read `.modelpack_updates/status-<pid>.json` (AGENTS.md).

## Review Focus

- Mode change while a tool runs: the running tool's section stays bright, no repaint storm.
- Mode change while a tube is mid-fade from a tool stop: the instant switch must stop that fade, not fight it.
- Collapsed section: header stays grey after a mode change.
- Header colour must still change visibly (palette not overridden by the style sheet).
- Closing the toolbox with a pending mode change: no error from the poller.

---

### Task 1: Instant mode switch and palette headers

**Files:**
- Modify: `ModelPack_ReCurve/model_pack_tool_icons.py` (`NeonTube.set_level`, `group_tools.refresh_sections`, `follow_selection_mode`)
- Test: `.maya-tests/check_chamfer_theme.py`

**Interfaces:**
- Produces: `NeonTube.set_level(level: float, animate: bool = True) -> None`; `window.refresh_sections(animate: bool = True)`.

- [x] **Step 1: Failing check** — in the selection block of `check_chamfer_theme.py`, count Paint events on `NeonTube` and StyleChange events on headers around `window.selection_section='Surface'; window.refresh_sections(animate=False)`; assert at most 2 paints per tube, 0 style changes, levels `[0,0,0,2]` immediately (no wait), and the Surface header palette ButtonText equals `#ea9a4c`.
- [x] **Step 2: Run in Maya 2025** — expect failure (levels still 1 right after the call).
- [x] **Step 3: Implement** — `set_level(animate=False)` stops the running `level` motion, sets `level`/`_target`, one `update()`; `refresh_sections(animate=True)` passes the flag on; `follow_selection_mode` calls `refresh_sections(False)`; headers get the style sheet once without `color` and `setPalette` (ButtonText, WindowText) only when the colour changes.
- [x] **Step 4: Run** `check_chamfer_theme.py` in Maya 2025 and 2027, plus `check_dock_style`, `check_boolean_menu`, `check_circulize` — expect `chamfer theme ok`, `selection context ok`, `DOCK_STYLE_OK`, Boolean and Circulize pass lines.
- [x] **Step 5: Prepare, publish, read bridge status.**

### Task 2: One application filter (added after the user's orbit report)

**Files:** Create `ModelPack_ReCurve/model_pack_events.py` (`listen(owner, types)`, `forget(owner)`); route `model_pack_help.HelpFilter`, `model_pack_theme.ParameterDrag` / `_ShortcutRouter`, `recurve.WheelListener`, `model_pack_draft/cap_menu.CapMenuFilter`; add it to the reload list in `launch_model_pack.py`.

- [x] Check: `check_chamfer_theme.py` asserts no listener is routed MouseMove while nothing is dragged; scratchpad `filters.py` measures mouse-move cost.
