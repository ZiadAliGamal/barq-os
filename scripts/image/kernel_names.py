#!/usr/bin/env python3
"""Barq OS' name in a finished kernel and its modules, and the modules signed with a key of this build.

  scripts/image/kernel_names.py KEYS                 make the key: KEYS/modules.pem and modules.der, once for each build
  scripts/image/kernel_names.py KEYS --check KO...   does the key fit what is on these modules?

The base's kernel calls itself after the base, and says who built it, when in his time zone, and in which of his folders. It trusts
the modules that are signed with his key. kernel_screen.py puts our names into the kernel and this build's certificate in the place of
his; remaster.py does the names in the modules and signs them again. All texts keep their length, so nothing moves.

Nobody needs the key when the kernel and the modules are done. build.sh deletes it: whoever has the source can make both once more,
and nobody can sign a module for a kernel that is out already.
"""
import argparse
import gzip
import hashlib
import re
import struct
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSION = '7.2.15'
SOURCE = b'/usr/src/barq-os/kernel/linux-' + VERSION.encode() + b'/'
WORDS = (
    (b'/mnt/dados/android/lineage/kernel/pc/', SOURCE),
    (b'/mnt/dados/android/lineage/', b'/usr/src/barq-os/workspace/'),
    (f'{VERSION}-lineage-pc'.encode(), f'{VERSION}-barq-os-pc'.encode()),
    (b'mateusseiboth@lineage-pc', b'barq-os-build@barq-os-pc'),
)
# Lineage Power's CPL PEM is a power supply for servers, with a driver in every Linux.
LEFT = re.compile(rb'mateus|seiboth|lineage(?!.pem| CPL)|capiva', re.I)
# The builder's clock, in the kernel's version: "Wed Dec 23 09:58:08 -04 2026".
LOCAL_TIME = re.compile(rb'\w{3} \w{3} [ \d]\d \d\d:\d\d:\d\d -04 \d{4}')
OLD_SIGNER, SIGNER = b'LineageOS for PCs Secure Boot key', b'Barq OS kernel modules signer key'
CERTIFICATE = 829           # bytes in the kernel for it
MARK = b'~Module signature appended~\n'
CONFIG = (b'IKCFG_ST', b'IKCFG_ED')


def die(text):
    raise SystemExit(f'kernel_names: {text}')


def renamed(data):
    for old, new in WORDS:
        if len(old) != len(new):
            die(f'{new!r} has another length')
        data = data.replace(old, new)
    return data


def in_utc(text):
    then = datetime.strptime(text.decode().replace('-04', '-0400'), '%a %b %d %H:%M:%S %z %Y').astimezone(timezone.utc)
    return then.strftime('%a %b %e %H:%M:%S UTC %Y').encode()


def new_config(old):
    """The kernel keeps the settings it was built with, packed. Ours go into the same room: a gzip file may have a field with anything."""
    settings = gzip.decompress(old)
    for before, after in ((rb'(CONFIG_LOCALVERSION=)"[^"]*"', rb'\1"-barq-os-pc"'),
                          (rb'(CONFIG_MODULE_SIG_KEY=)"[^"]*"', rb'\1"/usr/src/barq-os/keys/modules.pem"')):
        settings, count = re.subn(before, after, settings)
        if count != 1:
            die(f'{before.decode()}: {count} times in the settings')
    # The program that the kernel's build uses; Python's packs a little worse.
    packed = subprocess.run(['gzip', '-n', '-9', '-c'], input=settings, stdout=subprocess.PIPE, check=True).stdout
    spare = len(old) - len(packed)
    if spare == 0:
        return packed
    if spare < 2:
        die(f'the settings are {-spare} bytes too large')
    return packed[:3] + bytes([packed[3] | 4]) + packed[4:10] + struct.pack('<H', spare - 2) + bytes(spare - 2) + packed[10:]


def change(kernel, keys):
    """In the unpacked kernel (kernel_screen.Kernel)."""
    data = bytes(kernel.data)
    start, end = (kernel.once(word) for word in CONFIG)
    data = data[:start + 8] + new_config(data[start + 8:end]) + data[end:]
    data = LOCAL_TIME.sub(lambda m: in_utc(m[0]), renamed(data))
    name = data.index(OLD_SIGNER)
    at = data.rindex(b'\x30\x82' + struct.pack('>H', CERTIFICATE - 4), 0, name)
    if name - at > 100 or data.count(OLD_SIGNER) != 2:
        die('the certificate is not where it was')
    data = data[:at] + (keys / 'modules.der').read_bytes() + data[at + CERTIFICATE:]
    if len(data) != len(kernel.data) or (left := LEFT.search(data)):
        die(f'still there: {data[left.start() - 60:left.end() + 60]!r}' if left else 'the size changed')
    kernel.data = bytearray(data)


def change_header(image):
    """The name that the start program shows, before the kernel is unpacked."""
    at = struct.unpack_from('<H', image, 0x20e)[0] + 0x200
    end = image.index(0, at)
    old = bytes(image[at:end])
    new = LOCAL_TIME.sub(lambda m: in_utc(m[0]), renamed(old))
    if new == old or len(new) != len(old):
        die(f'the header says {old!r}')
    image[at:end] = new


def make_key(folder):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, SIGNER.decode())])
    now = datetime.now(timezone.utc).replace(microsecond=0)
    usage = dict.fromkeys(('content_commitment', 'key_encipherment', 'data_encipherment', 'key_agreement', 'key_cert_sign', 'crl_sign',
                           'encipher_only', 'decipher_only'), False)
    while True:
        serial = x509.random_serial_number()
        if serial.bit_length() <= 152:      # shorter than the room for it
            continue
        certificate = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(serial)
                       .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=36500))
                       .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                       .add_extension(x509.KeyUsage(digital_signature=True, **usage), critical=False)
                       .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CODE_SIGNING]), critical=False)
                       .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
                       .sign(key, hashes.SHA256()))
        der = certificate.public_bytes(serialization.Encoding.DER)
        if len(der) == CERTIFICATE:
            break
        die(f'the certificate has {len(der)} bytes instead of {CERTIFICATE}')
    pem = folder / 'modules.pem'
    pem.touch(mode=0o600)
    pem.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (folder / 'modules.der').write_bytes(der)


def content(module):
    """A module without its signature."""
    if not module.endswith(MARK):
        return module
    size, = struct.unpack('>I', module[-len(MARK) - 4:-len(MARK)])
    return module[:-len(MARK) - 12 - size]


class Signer:
    """Signs as the kernel's scripts/sign-file does. Without attributes, a signature file is the same for every module but for the
    signature proper at its end, so openssl only makes the first."""

    def __init__(self, keys):
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, utils
        self.key = serialization.load_pem_private_key((keys / 'modules.pem').read_bytes(), None)
        self.how = padding.PKCS1v15(), utils.Prehashed(hashes.SHA512())
        with tempfile.TemporaryDirectory() as work:
            work = Path(work)
            (work / 'data').write_bytes(b'Barq OS')
            subprocess.run(['openssl', 'x509', '-inform', 'DER', '-in', keys / 'modules.der', '-out', work / 'cert.pem'], check=True)
            subprocess.run(['openssl', 'cms', '-sign', '-binary', '-noattr', '-nocerts', '-nosmimecap', '-md', 'sha512', '-outform', 'DER',
                            '-signer', work / 'cert.pem', '-inkey', keys / 'modules.pem', '-in', work / 'data', '-out', work / 'sig'], check=True)
            made = (work / 'sig').read_bytes()
        if made[-256:] != self.proper(b'Barq OS'):
            die('openssl signs in another way')
        self.frame = made[:-256]

    def proper(self, data):
        return self.key.sign(hashlib.sha512(data).digest(), *self.how)

    def signed(self, module):
        data = renamed(content(module))
        if left := LEFT.search(data):
            die(f'still there: {data[max(0, left.start() - 60):left.end() + 60]!r}')
        signature = self.frame + self.proper(data)
        # struct module_signature: PKCS#7 (2), nothing else, and the size
        return data + signature + struct.pack('>BBBBBxxxI', 0, 0, 2, 0, 0, len(signature)) + MARK


def check(keys, modules):
    for path in modules:
        module = path.read_bytes()
        data = content(module)
        signature = module[len(data):-len(MARK) - 12]
        with tempfile.TemporaryDirectory() as work:
            work = Path(work)
            (work / 'data').write_bytes(data)
            (work / 'sig').write_bytes(signature)
            subprocess.run(['openssl', 'x509', '-inform', 'DER', '-in', keys / 'modules.der', '-out', work / 'cert.pem'], check=True)
            done = subprocess.run(['openssl', 'cms', '-verify', '-binary', '-inform', 'DER', '-in', work / 'sig', '-content', work / 'data',
                                   '-certfile', work / 'cert.pem', '-CAfile', work / 'cert.pem', '-purpose', 'any', '-out', '/dev/null'],
                                  capture_output=True, text=True)
        if done.returncode:
            die(f'{path.name}: {done.stderr.strip()}')
    print(f'{len(modules)} modules: signed with this key')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('keys', type=Path)
    ap.add_argument('--check', type=Path, nargs='+', metavar='KO')
    a = ap.parse_args()
    if a.check:
        return check(a.keys, a.check)
    if (a.keys / 'modules.pem').exists():
        die(f'{a.keys} has a key already')
    make_key(a.keys)


if __name__ == '__main__':
    sys.exit(main())
