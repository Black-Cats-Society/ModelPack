"""Bootstrap/status through Maya's existing local MEL command port; opens no ports."""
import argparse
import json
from pathlib import Path
import socket

ROOT = Path(__file__).resolve().parents[1] / 'ModelPack_ReCurve'


def evaluate(expression, port=5555):
    command = 'python(' + json.dumps(expression) + ');\n'
    with socket.create_connection(('127.0.0.1', port), timeout=3) as connection:
        connection.settimeout(30)
        connection.sendall(command.encode('utf-8'))
        chunks = []
        while True:
            chunk = connection.recv(65536)
            if not chunk:break
            chunks.append(chunk)
            if b'\x00' in chunk:break
    return b''.join(chunks).decode('utf-8', errors='replace').rstrip('\x00\r\n')


def install(port):
    expression = "__import__('json').dumps((__import__('sys').path.insert(0," + repr(str(ROOT)) + "),__import__('model_pack_update_bridge').install())[1])"
    return evaluate(expression, port)


def status(port):
    expression = "__import__('json').dumps({'pid':__import__('os').getpid(),'version':__import__('maya.cmds',fromlist=['about']).about(version=True),'root':getattr(__import__('sys').modules.get('tube_resection'),'__file__',None),'bridge':getattr(__import__('sys').modules.get('model_pack_update_bridge'),'__file__',None),'busy':__import__('model_pack_update_bridge').busy_reason()})"
    return evaluate(expression, port)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('status', 'install'))
    parser.add_argument('--port', type=int, default=5555)
    args = parser.parse_args()
    print(install(args.port) if args.action == 'install' else status(args.port))
