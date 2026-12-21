# LP Maker native geometry

Build on Windows x64 with stable Rust (tested with 1.100.1, x86_64-pc-windows-gnu).
No crates or Autodesk headers required. Maya only needs the built DLL and Python adapter.

From this directory with a standard Cargo target directory:

    cargo build --locked --offline --release
    Copy-Item target/release/lp_geometry_v3.dll ../../ModelPack/

With the isolated local toolchain installed on this workstation, set these variables first:

    $root = Join-Path $env:LOCALAPPDATA ModelPackBuildRust
    $env:CARGO_HOME = Join-Path $root cargo
    $env:RUSTUP_HOME = Join-Path $root rustup
    $env:Path = "$env:CARGO_HOME/bin;$env:Path"

Use a fresh mayapy process for each build. Windows keeps a loaded DLL locked.
Change the ABI filename for incompatible changes. The adapter finds DLLs beside it.
Without v3, v2 still supports collapse and distances. If v2 cannot load, v1 still
accelerates distance queries. Without any DLL the original
Python and NumPy implementation runs. Unsupported surfaces use the original solver.
Set MODEL_PACK_LP_PYTHON=1 before starting Maya to force NumPy for all queries.
Set MODEL_PACK_LP_PYTHON_COLLAPSE=1 to keep native distances but use Python collapse.
Set MODEL_PACK_LP_PYTHON_STAGE3=1 to disable v3 kernels while keeping v2 operations.
The v3 kernels batch polygon cross products, edge cosines, quad pairing scores,
row eligibility and shading tests. Ambiguous decisions return to the original
Python tests. Maya closest-point queries for shading still run on the main thread.

The immutable BVH owns its triangle data. A large batch of 4096 or more independent
surface distance queries can use up to four scoped threads. Small batches and collapse
decisions stay serial. Maya scene access and final MMeshIntersector checks remain on
the calling thread. Inputs must stay alive and unmodified for the entire ctypes call.

Run compare.py with mayapy in an isolated standalone environment, optionally passing
a local Maya scene. LP_ROOT can point to an installed ModelPack folder. Output columns
are mesh, strictness, input and output triangles, Python ms, native ms, ratio and
equality. Default mesh benchmarks use three alternating pairs. Additional settings,
plane and cylinder use one pair. Timings cover make_lp only. The script compares
the ordered positions, face arrays, normals and indices, current UV coordinates and
assignments, and edge smoothness, and checks that source data stays unchanged.

Use compare.py --collapse to keep native distances active in both measurements.
The extra timing covers point reduction including input preparation. It reports
when Loop First or another solver handled a mesh without invoking collapse.
Run check_collapse.py to compare raw triangles, membership, protected edges and
cancellation before quad assembly. The bridge validates the membership partition
and output bounds before Python consumes it. Progress runs on the calling thread.

To compare v3 against a saved v2 installation, run in isolated mayapy:

    mayapy compare.py --baseline path/to/v2/ModelPack [scene.ma]

Keep the v2 Python modules, reference JSON and DLL together. The two versions
run in alternating order in the same process, with identical Maya inputs.
This also checks feature decisions and triangle pairing on shuffled grids,
including multiple scales and a crease at the one-degree threshold. It checks
row removal on regular, curved, perturbed and protected grids as well.
In baseline mode plane and cylinder use three pairs and the scene uses five.

## Source cache comparison

Run in isolated Maya standalone with the previous Python modules, reference
JSON and v3 DLL in a separate directory:

    mayapy compare_cache.py path/to/stage3/ModelPack [scene.ma]

LP_ROOT can select the new installation. Each EXACT line gives the name,
triangle count, previous build ms, cold ms, repeated ms, repeat speedup,
then previous and new ms for changes to levels 4, 6 and 7. Values are
medians of three calls timed around make_lp, excluding snapshots and deletion.
Use --checks instead of a scene for mutation and cache lifecycle tests only.

The in-process cache holds up to four evaluated High snapshots and twelve
numerical plans per snapshot. No output node is reused. Each operation reads
current materials, hard edges and creases. The shape check and output shading
still run in Maya. Source snapshots include a Maya intersector, so access the
cache on the Maya thread. Call model_pack_lp_core.clear_source_cache() to drop
all entries or source_cache_info() to inspect hits and misses.

## Maya API and shading comparison

    mayapy compare_cache.py path/to/stage4/ModelPack path/to/loop_test.ma

With a cache-aware baseline, each EXACT row lists model, mode, old and new
total ms, speedup, old and new restore_shading ms. Both versions start with
empty caches for each pair. The warm call repeats level 5 and the changed
call uses a different strictness. The scene uses five pairs, primitives three.
The benchmark checks the ordered mesh data, normals and IDs, smooth flags,
all UV sets, world matrix, materials and assignments, and original High.

Each source snapshot keeps up to twelve successful distance checks keyed by
evaluated Low geometry and limits. Topology and outline are checked each time.
Shading has twelve independent entries for edge decisions based on evaluated
surface and normal data. Inherited hard edges are reapplied on every build.
Calling clear_source_cache() also clears the shading entries.

## Interactive preview

    mayapy compare_cache.py path/to/stage5/ModelPack path/to/loop_test.ma --preview
    mayapy ../../.maya-tests/check_lp_preview.py path/to/loop_test.ma

Use an isolated standalone Maya process for both scripts. The first reports
median full stage 5 build, preview geometry, deferred shading and combined
compute time in milliseconds at levels 4, 6, 7 and repeated 5, 4, 6. The
timings exclude UI timers, redraws and temporary node cleanup. It checks
ordered positions and faces immediately and the full result after shading.
The second exercises Qt timers, save, visibility, selection, Undo/Redo,
component and multi-object previews, and the final LP Maker button path.
