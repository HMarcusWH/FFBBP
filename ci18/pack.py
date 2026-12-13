"""Pack the supplied test source and pinned guest tools, then read the CD back."""
import gzip
import hashlib
from importlib import metadata, util
import json
import marshal
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import sources, KERNEL, canonical, identity, require, selection, sha

RUN = HERE / 'run'
CD = Path('cd')
KERNEL_FILE = RUN / 'boot/vmlinuz-6.12.117+deb13-cloud-amd64'
CFG = b"""SERIAL 0 115200
DEFAULT linux
PROMPT 0
TIMEOUT 1
LABEL linux
  KERNEL linux
  APPEND initrd=root.gz console=ttyS0,115200 quiet rdinit=/init panic=0
"""


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


class Image:
    def __init__(self, stream):
        self.target = stream
        self.members = {}

    def put(self, name, data=b'', mode=stat.S_IFDIR | 0o755, dev=(0, 0)):
        name = name.strip('/')
        require(name and '..' not in name.split('/'), 'invalid member name')
        record = [mode, *dev, sha(data)]
        if name in self.members:
            require(self.members[name] == record, 'conflicting member')
            return
        if '/' in name:
            self.put(name.rsplit('/', 1)[0])
        self.members[name] = record
        encoded = name.encode() + b'\0'
        values = (len(self.members), mode, 0, 0, 1, 1, len(data), 0, 0, *dev, len(encoded), 0)
        head = b'070701' + b''.join(('%08x' % n).encode() for n in values)
        self.target.write(head + encoded + b'\0' * (-(len(head) + len(encoded)) % 4))
        self.target.write(data + b'\0' * (-len(data) % 4))

    def host_file(self, src, dest=None):
        src = Path(src)
        name = (dest or str(src)).lstrip('/')
        if name in self.members:
            return
        data = src.read_bytes()
        self.put(name, data, 0o100755 if os.access(src, os.X_OK) else 0o100644)
        if name.startswith('usr/lib/python3.13/') and name.endswith('.py'):
            path = '/' + name
            code = compile(data, path, 'exec', dont_inherit=True, optimize=0)
            cached = util.MAGIC_NUMBER + struct.pack('<III', 0, 1, len(data)) + marshal.dumps(code)
            self.put(util.cache_from_source(path), cached, 0o100644)
        if data.startswith(b'\x7fELF') and not name.startswith(('lib/', 'lib64/')):
            libs = subprocess.run(['ldd', str(src)], capture_output=True, text=True).stdout
            for dep in re.findall(r'(/[^\s]+) \(0x', libs):
                if dep.startswith(('/lib/', '/lib64/', '/usr/lib/')):
                    self.host_file(dep)


def populate(image, root, inputs, meta, selectors):
    for folder in 'etc root proc sys tmp dev usr/bin usr/sbin usr/lib run var/tmp'.split():
        image.put(folder)
    image.put('dev/console', mode=stat.S_IFCHR | 0o600, dev=(5, 1))
    image.put('etc/passwd', b'root:x:0:0:root:/root:/bin/sh\nnobody:x:65534:65534:nobody:/nonexistent:/bin/false\n', 0o100644)
    image.put('etc/group', b'root:x:0:\nnogroup:x:65534:\n', 0o100644)
    image.host_file(RUN / 'usr/bin/busybox', 'bin/busybox')
    for command in 'sh cat sleep true false mkdir ls env id uname chmod rm touch which grep head ps readlink pwd dirname date ln'.split():
        image.put('bin/' + command, b'busybox', 0o120777)
    for f in ['/usr/bin/unshare', '/usr/sbin/ldconfig', '/lib/x86_64-linux-gnu/libseccomp.so.2',
              '/lib/x86_64-linux-gnu/libnss_files.so.2']:
        if Path(f).is_file():
            image.host_file(f)
    image.put('sbin/ldconfig', b'/usr/sbin/ldconfig', 0o120777)
    image.put('etc/ld.so.conf', b'/lib/x86_64-linux-gnu\n/usr/lib/x86_64-linux-gnu\n', 0o100644)
    image.host_file(sys.executable, 'usr/bin/python3')
    image.put('selectors', selectors, 0o100644)
    image.put('identity', ('IDENTITY ' + sha(canonical(meta)) + '\n').encode(), 0o100644)
    for f in sorted(Path('/usr/lib/python3.13').rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts and 'test' not in f.parts:
            image.host_file(f)
    for line in (HERE / 'requirements.txt').read_text().splitlines():
        name, version = line.split()[0].split('==')
        dist = metadata.distribution(name)
        require(dist.version == version, 'package version')
        for entry in sorted(dist.files):
            if entry.is_absolute() or '..' in entry.parts or '__pycache__' in entry.parts:
                continue
            if 'tests' in entry.parts and name in ('numpy', 'scipy'):
                continue
            path = dist.locate_file(entry)
            if path.is_file():
                image.host_file(path, 'usr/lib/python3/dist-packages/' + str(entry))
    # Never invoke a compiler, linker or interpreter on project inputs during assembly.
    for rel, expected in inputs.items():
        data = (root / rel).read_bytes()
        require(sha(data) == expected, 'source changed during build')
        image.put('kit/source/' + rel, data, 0o100755 if os.access(root / rel, os.X_OK) else 0o100644)
    for name in ('libdl.so.2', 'libpthread.so.0', 'librt.so.1', 'libutil.so.1', 'libresolv.so.2',
                 'libgcc_s.so.1', 'libstdc++.so.6'):
        image.host_file('/lib/x86_64-linux-gnu/' + name)
    image.put('init', (HERE / 'init').read_bytes(), 0o100755)
    image.put('cpu-profile.py', (HERE / 'launch.py').read_bytes(), 0o100644)
    image.put('TRAILER!!!', mode=0)
    del image.members['TRAILER!!!']


def iso_member(name):
    return [RUN / 'usr/bin/isoinfo', '-i', 'guest.iso', '-x', '/' + name + ';1']


def readback():
    records = {}
    with subprocess.Popen(iso_member('ROOT.GZ'), stdout=subprocess.PIPE) as process:
        with gzip.open(process.stdout, 'rb') as f:
            while True:
                head = f.read(110)
                require(len(head) == 110 and head[:6] == b'070701', 'CPIO header')
                fields = [int(head[6+i*8:14+i*8], 16) for i in range(13)]
                length, size = fields[11], fields[6]
                name = f.read(length).rstrip(b'\0').decode()
                f.read(-(110 + length) % 4)
                data = f.read(size)
                f.read(-size % 4)
                require(name not in records and len(data) == size, 'CPIO member')
                if name == 'TRAILER!!!':
                    require(not f.read(), 'CPIO trailer')
                    break
                records[name] = [fields[1], fields[9], fields[10], sha(data)]
        require(process.wait() == 0, 'ISO reader')
    return records


def main():
    require(os.geteuid() != 0 and sys.flags.isolated and sys.flags.dont_write_bytecode, 'unprivileged -I -B')
    root = Path(os.environ['SOURCE']).resolve()
    inputs = sources(root)
    group = os.environ['GROUP']
    meta = identity(group, sha(canonical(inputs)))
    _, selectors = selection(group)
    CD.mkdir()
    shutil.copyfile(RUN / 'usr/lib/ISOLINUX/isolinux.bin', CD / 'isolinux.bin')
    shutil.copyfile(RUN / 'usr/lib/syslinux/modules/bios/ldlinux.c32', CD / 'ldlinux.c32')
    shutil.copyfile(KERNEL_FILE, CD / 'linux')
    (CD / 'isolinux.cfg').write_bytes(CFG)
    with gzip.GzipFile(filename=str(CD / 'root.gz'), mode='xb', compresslevel=1, mtime=0) as f:
        image = Image(f)
        populate(image, root, inputs, meta, selectors)
    subprocess.run([RUN / 'usr/bin/genisoimage', '-quiet', '-o', 'guest.iso', '-b', 'isolinux.bin',
                    '-c', 'boot.cat', '-no-emul-boot', '-boot-load-size', '4', '-boot-info-table', 'cd'],
                   check=True)
    require(sha(subprocess.check_output(iso_member('LINUX.'))) == KERNEL, 'ISO kernel')
    require(subprocess.check_output(iso_member('ISOLINUX.CFG')) == CFG, 'ISO boot options')
    records = readback()
    require(records == image.members, 'ISO contents changed')
    print(json.dumps(dict(identity=meta, source_files=len(inputs), readback_members=len(records),
                          inventory_sha256=sha(canonical(records)), initrd_sha256=digest(CD / 'root.gz'),
                          iso_sha256=digest(Path('guest.iso'))), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
