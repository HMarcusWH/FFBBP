"""PEP 517 hooks for installing DEV61 from a repository checkout."""
from contextlib import contextmanager
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edition


@contextmanager
def _project():
    # Keep setuptools' build, metadata and egg-info out of the verified sources.
    from setuptools import build_meta
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work) / "runtime"
        edition.materialize(stage)
        original = Path.cwd()
        previous = sys.path[:]
        try:
            sys.path.insert(0, str(stage))
            os.chdir(stage)
            yield build_meta
        finally:
            os.chdir(original)
            sys.path[:] = previous


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    output = os.path.abspath(metadata_directory)
    with _project() as backend:
        return backend.prepare_metadata_for_build_wheel(output, config_settings)


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    output = os.path.abspath(wheel_directory)
    metadata = os.path.abspath(metadata_directory) if metadata_directory else None
    with _project() as backend:
        return backend.build_wheel(output, config_settings, metadata)


def build_sdist(sdist_directory, config_settings=None):
    output = os.path.abspath(sdist_directory)
    with _project() as backend:
        return backend.build_sdist(output, config_settings)
