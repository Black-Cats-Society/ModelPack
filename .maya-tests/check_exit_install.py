import sys, tempfile, subprocess, time, json, zipfile, hashlib, os
from pathlib import Path
archive = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    with zipfile.ZipFile(archive) as z:
        z.extractall(base)
    root = base / 'ModelPack'
    sys.path.insert(0, str(root))
    import install_model_pack
    install_model_pack.validate_package(root)
    manifest = root / 'package_manifest.json'
    info = json.loads(manifest.read_bytes())
    version = info['version']
    info['version'] = '0.1.200-recurve-fastdraft'
    for name in ['retired.py', 'edited.py', 'recurve.py', 'model_pack_update_bridge.py']:
        (root/name).write_bytes(b'# previous')
        info['files'][name] = hashlib.sha256(b'# previous').hexdigest()
    (root/'edited.py').write_bytes(b'# local edits')
    manifest.write_text(json.dumps(info), encoding='utf8')
    # Only the disposable copy is visible to this test. Simulate an empty
    # process table after the real parent exits, leaving other Maya sessions alone.
    script = root/'model_pack_release_install.py'
    script.write_bytes(script.read_bytes().replace(b'def _other_maya_processes():',b'def _other_maya_processes():\n    return []'))
    parent = base/'parent.py'
    parent.write_text("""
import sys, hashlib, time
from pathlib import Path
root = Path(__file__).parent/'ModelPack'
sys.path.insert(0,str(root))
import model_pack_release_install as i
archive = Path(sys.argv[1])
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert i._reload_sensitive_conflicts(['recurve.py'], type('Fake',(),{'pluginInfo':lambda *a, **k:True})())
job = i.schedule_exit_install(archive, root, digest, sys.argv[2])
time.sleep(1)
assert (root/'recurve.py').read_bytes()==b'# previous'
assert i.exit_status()['state']=='waiting'
if sys.argv[3]=='bad':
    (root.parent/'.modelpack_updates'/job['folder']/'release.zip').write_bytes(b'bad')
""",encoding='utf8')
    for case in ('bad','good'):
        subprocess.run([sys.executable,'-I','-S',str(parent),str(archive),version,case],check=True)
        for _ in range(150):
            job = json.loads((base/'.modelpack_updates/ModelPack-after-exit.json').read_bytes())
            if job['state']!='waiting':
                break
            time.sleep(.1)
        print(job)
        if case=='bad':
            assert job['state']=='failed' and 'SHA-256' in job['error']
            assert (root/'retired.py').exists()
        else:
            assert job['state']=='installed'
            assert not (root/'retired.py').exists()
            assert (root/'edited.py').read_bytes()==b'# local edits'
            install_model_pack.validate_package(root)
