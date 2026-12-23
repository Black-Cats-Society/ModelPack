"""Run with mayapy and a release ZIP. Exercise the actual Qt install handler."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import zipfile

from PySide6.QtWidgets import QApplication
import maya.standalone

app = QApplication.instance() or QApplication([])
maya.standalone.initialize()
archive = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp) / "ModelPack"
    with zipfile.ZipFile(archive) as package:
        package.extractall(temp)
    sys.path.insert(0, str(root))
    import install_model_pack
    import model_pack_release_install as installer
    import model_pack_release_check as ui
    install_model_pack.validate_package(root)
    target = root / "model_pack_help.py"
    target.write_bytes(b"# previous")
    plan = {"version": install_model_pack.VERSION}
    digest = installer._sha256_file(archive)
    with patch.object(installer, "busy_reason", return_value=None), patch.object(
            installer, "schedule_exit_install") as schedule, patch.object(ui, "_show_result"):
        with patch.object(installer, "_other_maya_processes", return_value=[
                {"name": "maya.exe", "pid": 19728}]), patch.object(installer, "_pid_alive", return_value=True):
            job = ui._InstallJob(installer, plan, root, None)
            job._apply(str(archive), digest)
            assert job._outcome["state"] == "scheduled", job._outcome
            assert "19728" in job._outcome["detail"]
            schedule.assert_called_once_with(str(archive), str(root), digest, plan["version"])
        with patch.object(installer, "_other_maya_processes", side_effect=OSError("probe failed")):
            job = ui._InstallJob(installer, plan, root, None)
            job._apply(str(archive), digest)
            assert job._outcome["state"] == "busy", job._outcome
            assert schedule.call_count == 1
        assert target.read_bytes() == b"# previous"
print("MULTI SESSION OK")
