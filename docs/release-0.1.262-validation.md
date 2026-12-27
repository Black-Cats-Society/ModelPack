# Model Pack 0.1.262 validation

Validated on Windows using Autodesk Maya 2027 mayapy, isolated preferences and temporary directories, and offscreen Qt.

- Boolean source deletion passed all 8 tests, including Undo/Redo, locked and referenced sources, child preservation, and failed operations.
- Fast Draft cleanup passed all 15 tests, including cuts leaving no empty operands, source removal, Undo/Redo, and child preservation.
- Auto Merge passed distance preview, welded-vertex counts, decreasing the threshold, Undo/Redo, collapse/no-op handling, and history preservation checks.
- Icon grid passed fixed section bounds, square default buttons, six hover targets without overlaps, column alignment, space for section lines, and list/grid switching.
- Tooltips passed 40 repeated requests without Hide, Show, or Move events, outside-panel placement, unrelated Leave handling, and dismissal on click or application deactivation.

The aggregate `.maya-tests/check_draft.py` runner cannot start from a public checkout because `FastDraft_source/tests/maya_integration.py` is absent. Its imported helper modules are also not shipped in the public checkout. This release uses the available targeted native Maya tests listed above. Other Maya versions were not executed.

The Boolean and Fast Draft implementation files from commit `53ae626eaf9d04d0e1ff66cafa144e063222dfb7` are retained byte for byte.

Original third-party ExtrudeX sources and binaries are excluded from the package. Existing attribution and installation documentation are retained.
