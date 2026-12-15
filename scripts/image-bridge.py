#!/usr/bin/env python3
"""One-shot image transfer over SSH; no daemon or clipboard hook."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shlex
import subprocess
import struct
import sys
import tempfile
import uuid
import zlib

SCRIPT = os.environ.get('BRIDGE_REMOTE_SCRIPT', 'agent-image-bridge/scripts/image-bridge.py')


def png_bytes(path):
    """Check PNG framing and chunk CRCs without a platform-specific dependency."""
    data = path.read_bytes()
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('not PNG; export/convert the image on a Mac first')
    offset = 8
    first = True
    has_data = False
    while offset + 12 <= len(data):
        length = struct.unpack_from('>I', data, offset)[0]
        end = offset + 12 + length
        if end > len(data):
            break
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:end - 4]
        crc = struct.unpack_from('>I', data, end - 4)[0]
        if zlib.crc32(kind + payload) != crc:
            raise ValueError('corrupt PNG chunk CRC')
        if first:
            if kind != b'IHDR' or length != 13 or not all(struct.unpack('>II', payload[:8])):
                raise ValueError('invalid PNG header')
            first = False
        has_data = has_data or kind == b'IDAT'
        if kind == b'IEND':
            if length or end != len(data) or not has_data:
                raise ValueError('invalid PNG end')
            return data
        offset = end
    raise ValueError('truncated PNG')


def run(args, **kwargs):
    return subprocess.run(args, check=True, timeout=90, **kwargs)


def connection_aliases(peer):
    if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]*', peer):
        raise ValueError('use a configured SSH alias')
    return [peer]


def connect(peer):
    aliases = connection_aliases(peer)
    for alias in aliases:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=2', alias]
        try:
            run(cmd + ['true'], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            return cmd
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            continue
    raise RuntimeError('SSH unavailable: ' + ', '.join(aliases))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', help='specific image path, on source Mac')
    parser.add_argument('--clipboard', action='store_true', help='read source Mac clipboard')
    direction = parser.add_mutually_exclusive_group()
    direction.add_argument('--to', metavar='HOST', help='push to SSH host (default: local)')
    direction.add_argument('--from', dest='source', metavar='MAC', help='pull from Mac')
    args = parser.parse_args()
    if bool(args.path) == args.clipboard:
        parser.error('provide either an image path or --clipboard')
    os.umask(0o077)
    output = Path('/tmp') / (str(uuid.uuid4()) + '.png')
    with tempfile.TemporaryDirectory(prefix='image-bridge-') as scratch:
        stage = Path(scratch) / 'image.png'
        if args.source:
            ssh = connect(args.source)
            if args.clipboard:
                # Export on the source using its installed bridge. No clipboard substitution.
                command = shlex.join(['/usr/bin/env', 'python3', SCRIPT, '--clipboard'])
                result = json.loads(run(ssh + [command], stdout=subprocess.PIPE).stdout)
                source_path = result['path']
            else:
                source_path = args.path
            command = shlex.join(['/bin/cat', '--', source_path])
            with stage.open('wb') as stream:
                run(ssh + [command], stdout=stream)
        elif args.clipboard:
            if sys.platform != 'darwin':
                raise RuntimeError('local clipboard requires macOS; use --from HOST --clipboard')
            helper = Path(__file__).with_name('clipboard.swift')
            try:
                run(['/usr/bin/swift', str(helper), str(stage)])
            except subprocess.CalledProcessError as error:
                raise RuntimeError('no readable image on this clipboard') from error
        else:
            source = Path(args.path).expanduser().resolve(strict=True)
            stage.write_bytes(source.read_bytes())
        # Preserve PNG bytes across platforms. Macs can also normalize other formats.
        if not stage.read_bytes().startswith(b'\x89PNG\r\n\x1a\n') and sys.platform == 'darwin':
            normalized = Path(scratch) / 'normalized.png'
            run(['/usr/bin/sips', '-s', 'format', 'png', str(stage), '--out', str(normalized)],
                stdout=subprocess.DEVNULL)
            stage = normalized
        data = png_bytes(stage)
        digest = hashlib.sha256(data).hexdigest()
        if args.to:
            ssh = connect(args.to)
            # A random path, exclusive create, private permissions, verified before rename.
            part = str(output) + '.part'
            command = (f'umask 077; set -e; set -C; /bin/cat > {shlex.quote(part)}; '
                       f'actual=$(/usr/bin/shasum -a 256 {shlex.quote(part)}); '
                       f'test "${{actual%% *}}" = {digest}; '
                       f'/bin/mv -n {shlex.quote(part)} {shlex.quote(str(output))}')
            run(ssh + [command], input=data)
            host = args.to
        else:
            with output.open('xb') as stream:
                stream.write(data)
            host = os.uname().nodename
        print(json.dumps({'host': host, 'path': str(output), 'sha256': digest,
                          'bytes': len(data)}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f'image-bridge: {error}', file=sys.stderr)
        sys.exit(1)
