# Model Pack 0.1.264 validation

Validated on Windows using Autodesk Maya 2027 mayapy, isolated preferences and temporary directories, user setup disabled, and offscreen Qt. All checks used the fresh ZIP extraction.

- UnBevel removed an 18-face closed single-segment bevel from a copied source part. Polygon count changed from 116 to 98. No nonmanifold edges/vertices or lamina faces were found. Undo restored 116 faces and Redo restored 98.
- ReSegments preserved UV seam edge counts and UV face orientation on a copied periodic 16-by-4 quad belt, for 10 through 32 periodic segments, 3/4/5 cross segments, and both triangulation modes.
- Synthetic UV checks covered two independent UV sets, one split and one continuous, with grid subdivision and reduction plus edge-chain resampling. UV shell counts remained two and one respectively.
- Fresh extraction passed installer package validation, all manifest hashes, Python syntax, archive SHA-256 and third-party exclusions.

Tests are in tests/release264. check_uv_sets.py is self-contained. The fixture checks take UNBEVEL_FIXTURE and RESEGMENTS_FIXTURE paths to locally extracted source parts. Private source geometry is not included in the repository or release. TEST_MODEL_ROOT selects the extracted package.

Other Maya versions and an interactive shelf installation were not executed. The aggregate .maya-tests/check_draft.py runner still depends on FastDraft_source/tests/maya_integration.py and helpers absent from the public checkout. Available targeted tests are used.

Original third-party ExtrudeX sources and binaries remain excluded. Existing installation instructions and attribution are preserved.
