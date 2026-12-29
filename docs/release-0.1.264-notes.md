Fixes UnBevel and ReSegments.

- UnBevel can remove closed single-segment chamfers when slightly inconsistent support planes prevented reconstruction. The fallback uses local transverse sections with bounds on displacement and plane residuals.
- ReSegments anchors periodic resampling to an existing UV seam, avoiding extra UV splits and inverted UV faces on closed belts.
- Preserves independent UV sets, collapsed-edge UV connectivity and internal UV cuts.

Tested on Windows with Maya 2027 standalone, including copied source geometry, Undo/Redo and multiple UV sets. Other Maya versions and an interactive shelf installation were not executed. The aggregate draft runner still depends on unshipped upstream tests.

Third-party ExtrudeX source and binaries remain excluded and require separate installation.
