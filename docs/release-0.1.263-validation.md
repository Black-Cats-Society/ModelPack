# Model Pack 0.1.263 validation

Validated on Windows using Autodesk Maya 2027 mayapy with isolated preferences and temporary directories, Maya user setup disabled, and offscreen Qt.

- Auto Merge distance preview, welded-vertex count, threshold changes, collapse/no-op handling, history and Undo/Redo.
- Alt + left-drag button swaps within and between sections, stationary target stability, paired-tool identity, saved order, cancellation and self-drop, with no overlapping final rectangles in list/grid modes.
- Clone Slide open fan stitching in uniform/relative modes, two inserted rows, repeated LiveEdit updates and Undo, plus an eight-pole closed fan with no nonmanifold edges.
- Hover animation frame changes and looping, paired-tool switching and stop-on-leave behavior for all 39 animated tools in list/grid modes.
- Tooltip stability and placement outside the toolbox.
- Fresh ZIP extraction, installer package validation, all manifest hashes, Python syntax, archive SHA-256 and third-party exclusions.
- Toolbox creation and all hover animation checks repeated against the freshly extracted ZIP.

The aggregate .maya-tests/check_draft.py runner still depends on FastDraft_source/tests/maya_integration.py and helpers absent from the public checkout. Available targeted tests are used. Other Maya versions and an interactive shelf installation were not executed.

The Boolean and Fast Draft source-cleanup implementations and Auto Merge runtime are preserved from 0.1.262. Original third-party ExtrudeX sources and binaries are excluded. Existing attribution and installation documentation remain included.

Reproducible checks are in tests/release263. Run check_*.py individually with Maya 2027 mayapy, isolated MAYA_APP_DIR/TEMP/TMP, MAYA_SKIP_USERSETUP_PY=1 and QT_QPA_PLATFORM=offscreen. TEST_MODEL_ROOT can select a freshly extracted ModelPack folder.
