"""Install only the digest-locked Linux and emulator payload under the image workdir."""
import hashlib
import pathlib
import platform
import re
import subprocess
import tempfile
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
SOURCES = {
    'bochs': 'bochs', 'bochs-term': 'bochs', 'bochsbios': 'bochs',
    'genisoimage': 'cdrkit', 'isolinux': 'syslinux', 'syslinux-common': 'syslinux',
    'busybox-static': 'busybox', 'vgabios': 'vgabios',
    'linux-image-6.12.117+deb13-cloud-amd64': 'linux-signed-amd64',
}
SNAPSHOT = '20261211T020000Z'
ARCHIVE = f'https://snapshot.debian.org/archive/debian/{SNAPSHOT}/'
SECURITY_ARCHIVE = f'https://snapshot.debian.org/archive/debian-security/{SNAPSHOT}/'


def obtain(path, digest):
    package, version = path.name.split('_', 1)
    source = SOURCES[package]
    filename = package + '_' + re.sub(r'^\d+%3a', '', version)
    piece = f'pool/main/{source[0]}/{source}/{filename}'
    mirrors = ['https://deb.debian.org/debian/' + piece, ARCHIVE + piece]
    if source == 'linux-signed-amd64':
        security_piece = piece.replace('pool/main/', 'pool/updates/main/')
        mirrors += ['https://security.debian.org/debian-security/' + security_piece,
                    SECURITY_ARCHIVE + security_piece]
    for attempt in range(3):
        for url in mirrors:
            try:
                with urllib.request.urlopen(url, timeout=100) as response:
                    data = response.read()
                if hashlib.sha256(data).hexdigest() == digest:
                    path.write_bytes(data)
                    print('Verified', filename, flush=True)
                    return
            except OSError:
                pass
        time.sleep(2**attempt)
    raise RuntimeError(f'No verified Debian archive for {filename}')


def main():
    if platform.machine() != 'x86_64' or platform.python_version() != '3.13.5':
        raise RuntimeError('Expected Debian trixie amd64 with CPython 3.13.5')
    lock = (ROOT / 'debian.sha256').read_bytes()
    if hashlib.sha256(lock).hexdigest() != 'f32a93fce2d2ee56470165885a8ee524c211ef23f819cfff650d56a71aceab8a':
        raise ValueError('Debian lock changed')
    records = {name: digest for digest, name in (line.split() for line in lock.decode().splitlines())}
    with tempfile.TemporaryDirectory() as tmp:
        for name, digest in records.items():
            if name.startswith('pkgs/'):
                path = pathlib.Path(tmp) / pathlib.Path(name).name
                obtain(path, digest)
                subprocess.run(['dpkg-deb', '--extract', path, ROOT / 'run'], check=True)
    for name, digest in records.items():
        if name.startswith('run/') and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Unexpected extracted file ' + name)
    for name in ('bin/bochs-bin', 'bin/genisoimage', 'bin/isoinfo',
                 'lib/x86_64-linux-gnu/bochs/plugins/libbx_term_gui.so'):
        deps = subprocess.check_output(['ldd', ROOT / 'run/usr' / name], text=True)
        if 'not found' in deps:
            raise RuntimeError(deps)


if __name__ == '__main__':
    main()
