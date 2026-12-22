# Retopo dense HP search regression coverage

Version 0.1.254 was verified with Maya 2027 standalone and offscreen Qt.
The Retopo suite covers dense HP cache reuse and invalidation, distant-point
projection, connected-shell isolation, Quadrangulation, Fill, edit masks and
undo/redo. Run the four test_retop/test_smart modules in .maya-tests with
ModelPack and .maya-tests on PYTHONPATH after initializing maya.standalone
and a QApplication. The existing check_retop_symmetry.py also passes.

The packaged ZIP was extracted to a fresh directory, checked through
install_model_pack.validate_package, and used to run the same 32 tests.
Interactive installation and production-scene frame rates remain unverified.
