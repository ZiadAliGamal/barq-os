#!/usr/bin/env python3
"""Texts in a finished system module (.apex): changed in place, sealed and signed again with the same public test keys.

A module is a zip with a file system in it, uncompressed. Texts get others that are not longer, so no file in it changes its size or
place. Then its hash tree and seal are made again (avbtool, from Android's source), and the module is signed as an app is.
BARQ_AVBTOOL is the path of avbtool.py; scripts/image/keys has NAME.pem for the seal and NAME.pk8 and NAME.x509.pem for the module.
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

KEYS = Path(__file__).resolve().parent / 'keys'
PAYLOAD, PAGE = 'apex_payload.img', 4096


def run(*command):
    quiet = {k: v for k, v in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}
    done = subprocess.run([str(c) for c in command], env=quiet, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if done.returncode:
        raise SystemExit(f'{" ".join(str(c) for c in command[:4])}...: exit {done.returncode}\n{done.stdout[-3000:]}')
    return done.stdout


def change(apex, texts, out, tools, work):
    """texts: ((old, new), ...), each old one there at least once."""
    name, tool = Path(apex).stem, os.environ.get('BARQ_AVBTOOL', 'avbtool.py')
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    payload = work / PAYLOAD
    with zipfile.ZipFile(apex) as z:
        payload.write_bytes(z.read(PAYLOAD))
        size, public = payload.stat().st_size, z.read('apex_pubkey')
    made = work / 'public'
    run(sys.executable, '-I', tool, 'extract_public_key', '--key', KEYS / f'{name}.pem', '--output', made)
    if made.read_bytes() != public:
        raise SystemExit(f'{name}: sealed with another key')
    seal = run(sys.executable, '-I', tool, 'info_image', '--image', payload)
    salt = re.search(r'Salt:\s+([0-9a-f]+)', seal)[1]
    run(sys.executable, '-I', tool, 'erase_footer', '--image', payload)
    data = payload.read_bytes()
    for old, new in texts:
        if old not in data or len(new) > len(old):
            raise SystemExit(f'{name}: {data.count(old)} times {old!r}, {len(new)} for {len(old)} bytes')
        data = data.replace(old, new.ljust(len(old), b'\0'))
    payload.write_bytes(data)
    run(sys.executable, '-I', tool, 'add_hashtree_footer', '--do_not_generate_fec', '--algorithm', 'SHA256_RSA4096',
        '--hash_algorithm', 'sha256', '--key', KEYS / f'{name}.pem', '--prop', f'apex.key:{name}', '--salt', salt, '--image', payload)
    if payload.stat().st_size != size:
        raise SystemExit(f'{name}: the size changed')
    with zipfile.ZipFile(apex) as old, zipfile.ZipFile(work / 'new.apex', 'w') as new:
        for item in old.infolist():
            info = zipfile.ZipInfo(item.filename, (2009, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = item.compress_type, item.external_attr
            new.writestr(info, payload.read_bytes() if item.filename == PAYLOAD else old.read(item))
    run(tools / 'zipalign', '-f', PAGE, work / 'new.apex', out)
    run(tools / 'apksigner', 'sign', '--key', KEYS / f'{name}.pk8', '--cert', KEYS / f'{name}.x509.pem', '--v1-signing-enabled', 'false',
        '--v2-signing-enabled', 'false', '--v4-signing-enabled', 'false', '--alignment-preserved', 'true', '--align-file-size', out)
    with zipfile.ZipFile(out) as z, open(out, 'rb') as f:
        item = z.getinfo(PAYLOAD)
        f.seek(item.header_offset + 26)
        start = item.header_offset + 30 + sum(int.from_bytes(f.read(2), 'little') for _ in range(2))
    if start % PAGE or Path(out).stat().st_size % PAGE:
        raise SystemExit(f'{name}: not aligned, so it could not be mounted')
    shutil.rmtree(work)
