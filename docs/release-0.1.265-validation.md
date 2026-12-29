# Model Pack 0.1.265 validation

Validated on Windows using Autodesk Maya 2027 mayapy, isolated preferences and temporary directories, user setup disabled, and offscreen Qt. Tests used the fresh ZIP extraction.

- The new fixture check resampled a 16-by-1 closed belt with a separate exterior UV shell at 10 through 32 segments, in N-gons and Triangles modes. All 46 cases retained the expected seam edge count and had no zero-area or reversed UV polygons.
- Previous periodic-belt checks covered 10 through 32 periodic segments, 3/4/5 cross segments and both triangulation modes.
- Previous synthetic checks covered two independent UV sets during grid and edge-chain resampling.
- Previous UnBevel fixture checks covered removal, nonmanifold/lamina validation and Undo/Redo.
- Fresh extraction passed installer package validation, all manifest hashes, Python syntax, archive SHA-256 and third-party exclusions.

The new check is tests/release265/check_exterior_uv_fixture.py. EXTERIOR_UV_FIXTURE selects the locally extracted source part, and TEST_MODEL_ROOT selects the extracted package. Private source geometry is excluded from the repository and release.

Other Maya versions and an interactive shelf installation were not executed. The aggregate draft runner still depends on unshipped upstream tests. Available targeted tests are used.

Third-party ExtrudeX source and binaries remain excluded and require separate installation.
