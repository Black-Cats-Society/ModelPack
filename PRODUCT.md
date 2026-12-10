# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop

Qt (PySide6) tool window inside Autodesk Maya 2025 on Windows. Styled with Qt stylesheets and QPainter, not HTML/CSS. HTML mockups are for approval only.

## Users
The author and a couple of colleagues: hard-surface 3D modellers who know Maya well and use Model Pack daily during modelling sessions. Interface language: Russian tooltips, English tool names.

## Product Purpose
Model Pack is a Maya toolbox that collects custom modelling tools (mesh, edge, curve and surface operations such as Bevel, Clone Slide, Fast Draft, Floater, Retop) in one window. Success is that a modeller reaches the right tool instantly and always sees which tool is currently running, without the panel pulling attention away from the viewport.

## Positioning
A personal, tailored toolset with its own tools (ReCurve, Fast Draft, Floater, Slide Bevel, LP Maker and more) rather than a reskin of Maya's shelves and marking menus.

## Operating Context
Used next to the Maya viewport for long sessions, both docked in a Maya workspace control and as a floating window; the user switches between both. Tool option panels open as popups at the cursor. Tools are started from the toolbox, the right-click menus on its buttons, and a pie menu. Sections can be collapsed and buttons rearranged between sections (Customize).

## Capabilities and Constraints
- Four sections in order: Mesh, Edges, Curves, Surface; two-column button grid.
- Qt stylesheet limits: no CSS blur, backdrop filters or box shadows inside widgets; gradients and border radius are available.
- Releases are published through `tools/publish_model_pack.py` and applied live by the Maya bridge.

## Brand Commitments
- Button labels with tool names stay (text beside the icon).
- Visual direction (chosen 2026-12-08): the category standard, played straight, at the craft level of Maya 2025's own panels. The toolbox should read as native Maya UI; identity comes from the icons and section colours, not from a borrowed visual world.
- Section colours stay: Mesh green `#5cc785`, Edges red `#e2685d`, Curves blue `#5c9ef0`, Surface orange `#ea9a4c`, including the coloured header rule and the section-coloured highlight of the running tool.

## Evidence on Hand
- Line icon set in `ModelPack_ReCurve/model_pack_tool_icons.py` (may be redrawn or recoloured; not a binding asset).
- Approved section-colour mockup: `docs/toolbox_colors_mockup.html`.

## Product Principles
1. The viewport is the work; the toolbox supports it and never competes with it.
2. The running tool is always visible at a glance.
3. Recognisably Model Pack: a faceless grey button panel is a failure.
4. Speed of finding a tool beats decoration.
