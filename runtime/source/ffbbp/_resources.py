"""Find installed FFBBP inputs without searching the working directory.

Every caller still checks its own frozen digests before using these inputs.
The service and precision helpers require real filesystem paths, hence
installation is by pip extraction, never direct zipimport.
"""
from importlib.resources import files
from pathlib import Path, PurePosixPath


def data_file(name: str) -> Path:
    item = PurePosixPath(name)
    if (item.is_absolute() or len(item.parts) != 2 or '..' in item.parts
            or '\\' in name or name != item.as_posix()
            or item.parts[0] not in {'release', 'records', 'frozen'}):
        raise ValueError('unsupported FFBBP resource path')
    package = Path(files('ffbbp'))
    assets = package / '_assets'
    if item.parts[0] == 'release':
        # The byte-pinned C1/C2 readers explicitly use this sibling path.
        folder = package.parent / 'release'
    elif assets.is_dir() or assets.is_symlink():
        folder = assets / item.parts[0]
        if assets.is_symlink() or folder.is_symlink():
            raise ValueError('unexpected resource directory symlink')
    else:
        source = package.parent
        if not (source / 'pyproject.toml').is_file():
            raise FileNotFoundError('missing installed FFBBP resources')
        folder = source / item.parts[0]
        if item.parts[0] == 'records':
            # The bundle binds the study directly to its sealed records.
            if (source.parent / 'ffbbp_build.py').is_file() and item.name == 'science_r83_fixture.json':
                folder = source.parent / 'records'
            else:
                folder = source / 'runtime_fixtures'
    path = folder / item.name
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError(f'missing or indirect FFBBP resource {name}')
    return path
