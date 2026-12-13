"""Build the manual installer and the ZIP expected by existing Maya clients."""
import hashlib
import zipfile
from publish_model_pack import ROOT, WORKSPACE, prepare


def build():
    manifest, info = prepare()
    output = WORKSPACE / "dist"
    output.mkdir(exist_ok=True)
    names = sorted(info["files"]) + [manifest.name]
    for name in names:
        if name.lower().startswith("vendor/extrudex/"):
            raise ValueError(name)
    for filename, folder in (
        ("ModelPack.zip", "ModelPack"),
        ("ModelPack_" + info["version"] + ".zip", "ModelPack_ReCurve"),
    ):
        archive = output / filename
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
            for name in names:
                bundle.write(ROOT / name, folder + "/" + name)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        (output / (filename + ".sha256")).write_bytes(
            (digest + "  " + filename + chr(10)).encode("ascii"))
        print(filename, digest)


if __name__ == "__main__":
    build()
