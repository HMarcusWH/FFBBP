"""Build the inert research subset with reproducible archive metadata.

Use the pinned build environment for reproducibility across build backends.
SOURCE_DATE_EPOCH can select an explicit timestamp; otherwise 1980-01-01 UTC
is used for both formats. Archive metadata makes no claim about source rights.
"""
from contextlib import contextmanager
import gzip
import os
from pathlib import Path
import re
import tarfile

from setuptools.command.bdist_wheel import bdist_wheel
from setuptools.command.build_py import build_py
from setuptools.command.sdist import sdist

MODULES = {
    "ffbbp._commands": {"advance_runtime"},
    "scripts": {"d24bd_guarded_worker", "d24ba_worker", "p1_c4_native_worker"},
    "tools": {
        "verify_b017_n16_independent", "verify_b017_n18_independent",
        "verify_d24bc_independent", "verify_d24bd_independent",
        "verify_p1_d24bc_independent", "verify_p1_d24bd_independent",
        "verify_p1_product_admission_independent",
    },
}
DEFAULT_EPOCH = 315532800


def archive_epoch():
    value = os.environ.get("SOURCE_DATE_EPOCH", str(DEFAULT_EPOCH))
    if not re.fullmatch(r"[0-9]+", value, re.ASCII):
        raise ValueError("SOURCE_DATE_EPOCH must be a nonnegative integer")
    result = int(value)
    if result > 0xFFFFFFFF:
        raise ValueError("SOURCE_DATE_EPOCH exceeds the gzip timestamp range")
    return result


@contextmanager
def reproducible_epoch():
    previous = os.environ.get("SOURCE_DATE_EPOCH")
    os.environ["SOURCE_DATE_EPOCH"] = str(archive_epoch())
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("SOURCE_DATE_EPOCH", None)
        else:
            os.environ["SOURCE_DATE_EPOCH"] = previous


class RuntimeBuild(build_py):
    def find_package_modules(self, package, package_dir):
        modules = super().find_package_modules(package, package_dir)
        if package in MODULES:
            expected = MODULES[package]
            modules = [m for m in modules if m[1] in expected]
            if {m[1] for m in modules} != expected:
                raise ValueError(f"Incomplete research helper package {package}")
        elif package not in {"ffbbp", "ffbbp_research_reference"}:
            # Data locations have no Python code.
            modules = []
        return modules

    def run(self):
        super().run()
        # Package payloads are modules/data, not executable scripts. Installed
        # command wrappers are generated from the declared entry points by pip.
        for name in self.get_outputs(include_bytecode=False):
            path = Path(name)
            if path.is_file():
                path.chmod(0o644)


class RuntimeWheel(bdist_wheel):
    def run(self):
        with reproducible_epoch():
            super().run()


class RuntimeSdist(sdist):
    def make_archive(self, base_name, format, root_dir=None, base_dir=None,
                     owner=None, group=None):
        if format != "gztar":
            raise ValueError("Research source distributions use reproducible gztar archives")
        epoch = archive_epoch()
        directory = Path(root_dir or ".") / (base_dir or ".")
        if not directory.is_dir() or directory.is_symlink():
            raise ValueError("source distribution staging directory is missing or linked")
        archive = Path(str(base_name) + ".tar.gz")
        archive.parent.mkdir(parents=True, exist_ok=True)
        if self.dry_run:
            return str(archive)
        paths = [directory, *sorted(directory.rglob("*"))]
        with archive.open("wb") as raw:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=epoch) as compressed:
                with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as tar:
                    for path in paths:
                        if path.is_symlink() or not (path.is_dir() or path.is_file()):
                            raise ValueError("source distribution contains a linked or special input")
                        name = directory.name + ("/" + path.relative_to(directory).as_posix() if path != directory else "")
                        info = tarfile.TarInfo(name)
                        info.mtime = epoch
                        info.uid = info.gid = 0
                        info.uname = info.gname = ""
                        if path.is_dir():
                            info.type = tarfile.DIRTYPE
                            info.mode = 0o755
                            tar.addfile(info)
                        else:
                            info.mode = 0o644
                            info.size = path.stat().st_size
                            with path.open("rb") as stream:
                                tar.addfile(info, stream)
        return str(archive)
