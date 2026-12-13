"""Publish checked Model Pack files to the Maya bridge; no arbitrary command queue."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import time
import uuid

WORKSPACE = Path(__file__).resolve().parents[1]
ROOT = WORKSPACE / 'ModelPack'
STATE = WORKSPACE / '.modelpack_updates'


def prepare():
    manifest = ROOT / 'package_manifest.json'
    info = json.loads(manifest.read_text(encoding='utf-8'))
    names = set(info['files']) | {'model_pack_update_bridge.py', 'model_pack_update_plugin.py'}
    # Fail before publication if a new runtime module is missing.
    missing = {p.name for p in ROOT.glob('*.py') if p.name.startswith('model_pack_')} - names
    if missing:
        raise ValueError('Missing from package manifest: ' + ', '.join(sorted(missing)))
    hashes = {}
    for name in sorted(names):
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():raise ValueError(name)
        content = path.read_bytes()
        if path.suffix == '.py':ast.parse(content, filename=str(path))
        hashes[name] = hashlib.sha256(content).hexdigest()
    info['files'] = hashes
    manifest.write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest, info


def publish():
    manifest, info = prepare()
    # Cached bytecode can otherwise mask same-size source edits within one second.
    for path in ROOT.rglob('*.pyc'):
        if path.resolve().is_relative_to(ROOT):path.unlink()
    request = {'id': str(uuid.uuid4()), 'version': info['version'], 'created': time.time(),
               'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}
    STATE.mkdir(exist_ok=True)
    temporary = STATE / ('request.tmp-' + str(os.getpid()))
    temporary.write_text(json.dumps(request, indent=2), encoding='utf-8')
    temporary.replace(STATE / 'request.json')
    return request


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true', help='Publish the tested working tree.')
    parser.add_argument('--prepare', action='store_true', help='Refresh hashes without notifying Maya.')
    args = parser.parse_args()
    if args.publish:print(json.dumps(publish(), indent=2))
    elif args.prepare:print('Prepared ' + str(prepare()[0]))
    else:parser.error('Use --prepare, then run checks, then --publish.')
