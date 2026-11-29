# Model Pack workspace

The user explicitly requested that future Model Pack changes be installed by the
agent without manual archive extraction or drag-and-drop. The configured live
source is `ModelPack_ReCurve/` in this workspace. Do not replace it with a newly
numbered ZIP directory.

After implementing a requested change:

1. Run `tools/publish_model_pack.py --prepare` with Maya's bundled mayapy to
   refresh package hashes without activating a release.
2. Run checks appropriate to the change. Native geometry/offscreen UI regression
   runner: `.maya-tests/check_draft.py`, using isolated `MAYA_APP_DIR`, `TEMP`,
   `TMP`, `MAYA_SKIP_USERSETUP_PY=1`, `QT_QPA_PLATFORM=offscreen`.
3. Run `tools/publish_model_pack.py --publish` only once the relevant checks pass.
4. Read `.modelpack_updates/status-<maya-pid>.json` to verify application or a
   legitimate wait for an active tool. A wait is not a reason to cancel, apply,
   bake, save or discard the user's working geometry. Report the actual state.

The fixed Maya bridge watches published manifest hashes. It does not execute
arbitrary queued code or open network ports. Its loader plugin is configured to
autoload in the user's Maya 2025. The MP shelf command and `ModelPack.mod` point
to the canonical folder. Backups of the one-time preference changes are in
`.modelpack_updates/backups/`.

`tools/maya_model_pack.py status` uses the user's already-existing localhost MEL
command port 5555. Do not create a new command port or alter Maya security
settings. Regular publishing needs only workspace writes and does not need a
network connection or preference edits. Reinstalling the bridge is a separate
operation (`tools/maya_model_pack.py install`) which writes Maya preferences;
respect the filesystem permissions in the active session.

Preserve the update bridge module across ordinary tool reloads so its timer and
pending release state survive. Older imported package `__path__` values must be
rebased to the canonical source when changing installed folders. Do not update
unrelated scripts or inspect other applications for this workflow.
