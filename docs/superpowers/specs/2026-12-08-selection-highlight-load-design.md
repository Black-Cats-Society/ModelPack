# Selection-mode highlight without GPU spikes

## Why
Switching Maya's selection mode makes the GPU load jump. Model Pack 0.1.222
fades the four section tubes over 0.4 s and restyles the section headers on
every switch: about 100 repaints in half a second. The floating toolbox is a
translucent window, so Windows uploads the whole window for every repaint.

## Decision (approach 1, chosen by the user)
- A selection-mode change switches tube brightness at once: one repaint.
- The 0.4 s fade stays only when a tool starts or stops.
- Section headers change colour through the palette, not by replacing their
  style sheet, so no restyle of the header.

## Approaches considered
1. Instant switch on mode change (chosen): fewest repaints, loses a fade the
   eye barely sees because the switch follows a click.
2. Keep the fade with 3-4 frames: about 25x less work, slightly stepped.
3. Opaque window: cheapest for every animation, but the cut corners would show
   as grey triangles over the viewport. Not chosen; changes the look.

## Non-goals
Per-tool timers (Bevel, Plane Deform, Retop and others) are out of scope.

## Check
`.maya-tests/check_chamfer_theme.py` asserts that a selection-mode change
repaints each tube at most twice and changes no style sheet.

## Addendum: load while orbiting (approach 1, chosen by the user)
Six always-on Python application filters (help, parameter drag, shortcut
router, Recurve listener, Fast Draft cap menu) each took every Qt event,
viewport orbits included: a mouse move cost 29 µs instead of 10 µs.
`model_pack_events` installs one filter; each listener registers only the
event types it handles. Parameter drag takes mouse moves only while a label is
scrubbed; Recurve reads held buttons when Alt goes down instead of watching
moves. Measured in Maya 2025: 6.9 µs bare, 8.4 µs with the toolbox open.
Standalone Recurve falls back to its own filter.

Headers: the window style sheet's `QWidget { color }` overrides the palette,
so section headers paint their own text (`SectionHead.set_color`): one
repaint, no restyle.
