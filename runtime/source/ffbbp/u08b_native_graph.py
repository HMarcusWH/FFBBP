"""Source-pinned genuine PyG local execution, independent dense GCN arithmetic.

The wheel is an upstream master CI build, NOT an independently accredited release.
No learned checkpoint, physical measurement, GPyTorch execution or production
permission is implied. Load in a dedicated process, not the baseline interpreter.
"""
from __future__ import annotations
from pathlib import Path
import hashlib, importlib.util, json, math, os, sys
import numpy as np
from .common import Refusal, digest

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'release' / 'U08B_NATIVE_GRAPH_LOCK.json'


def checked_tree(root, mapping):
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise Refusal('U08B_DEPENDENCY_ROOT')
    prefixes = {Path(name).parts[0] for name in mapping}
    actual = {str(p.relative_to(root)) for prefix in prefixes for p in (root / prefix).rglob('*')
              if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    if actual != set(mapping):
        raise Refusal('U08B_DEPENDENCY_MEMBERSHIP')
    for name, expected in mapping.items():
        p = root / name
        if p.is_symlink() or any(parent.is_symlink() for parent in p.parents if parent != root.parent):
            raise Refusal('U08B_DEPENDENCY_SYMLINK')
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            raise Refusal('U08B_DEPENDENCY_CONTENT:' + name)
    return digest(mapping)


def admit_native(*, allow_master_ci=False):
    if allow_master_ci is not True:
        raise Refusal('U08B_EXPLICIT_RESEARCH_CI_ADMISSION_REQUIRED')
    import torch
    lock = json.loads(LOCK.read_text())
    if '.'.join(map(str, sys.version_info[:2])) != lock['python_minor'] or torch.__version__ != lock['torch_version']:
        raise Refusal('U08B_RUNTIME_LOCK_MISMATCH')
    roots = {name: Path(os.environ.get(env, '')) for name, env in
             (('torch_geometric', 'U08B_PYG_ROOT'), ('xxhash', 'U08B_XXHASH_ROOT'))}
    if any(not os.environ.get(e) for e in ('U08B_PYG_ROOT', 'U08B_XXHASH_ROOT')):
        raise Refusal('U08B_DEPENDENCY_ENVIRONMENT_REQUIRED')
    identities = {name: checked_tree(root, lock['packages'][name]) for name, root in roots.items()}
    for name, root in roots.items():
        if name in sys.modules:
            path = Path(sys.modules[name].__file__).resolve()
            if not path.is_relative_to((root / name).resolve()):
                raise Refusal('U08B_PRELOADED_MODULE_SUBSTITUTION')
    for root in reversed(list(roots.values())):
        sys.path.insert(0, str(root))
    import xxhash, torch_geometric
    for name, root in roots.items():
        module = sys.modules[name]
        if not Path(module.__file__).resolve().is_relative_to((root / name).resolve()):
            raise Refusal('U08B_IMPORT_ORIGIN_SUBSTITUTION')
    return {'schema': 'U08B_NATIVE_GRAPH_RUNTIME_RECEIPT_V1', 'python': sys.version.split()[0],
            'torch': torch.__version__, 'pyg': torch_geometric.__version__,
            'xxhash': xxhash.VERSION, 'dependency_source_maps': identities,
            'xxhash_origin': lock['xxhash_origin'], 'hermetic_environment': False,
            'source_hashes_verified': True, 'native_import_executed': True,
            'trained_checkpoint': False, 'production_authorized': False}


def independent_graph(model, world):
    """Separate graph assembly; does not call the adapter's graph helper."""
    field, birth_counter, entities, partition = world
    context = list(model.base.field_values[field])
    features = [[1., *context, 0., 0., 0.]]
    ids = {}
    for entity_id, site, weights in entities:
        ids[entity_id] = len(features)
        weights = weights if model.continuous else model.base.influence_options[weights]
        features.append([0., *context, site / max(1, model.base.site_count - 1), *weights])
    n = len(features)
    adjacency = np.eye(n, dtype=np.float64)
    for index in ids.values():
        adjacency[0, index] = adjacency[index, 0] = 1.
    for block in partition:
        for source in block:
            for destination in block:
                adjacency[ids[destination], ids[source]] = 1.
    degrees = adjacency.sum(axis=1)
    normalization = 1 / np.sqrt(degrees)
    normalized = normalization[:, None] * adjacency * normalization[None, :]
    return np.asarray(features, dtype=np.float64), normalized


def dense_parity(model, worlds, *, seed=17, tolerance=2e-6):
    """Compare actual GCNConv output to independent NumPy graph/dense algebra."""
    import torch
    from torch_geometric.nn import GCNConv
    from .u06b_native_adapters import native_pyg_logits
    with torch.random.fork_rng(devices=[]):
        actual = native_pyg_logits(model, list(worlds), seed=seed, allow_untrained_research=True)
        torch.manual_seed(seed)
        first, second = GCNConv(6, 12), GCNConv(12, 1)
        parameters = [x.detach().cpu().numpy().astype(np.float64) for x in
                      (first.lin.weight, first.bias, second.lin.weight, second.bias)]
    w1, b1, w2, b2 = parameters
    expected = []
    for world in worlds:
        x, a = independent_graph(model, world)
        h = np.maximum(a @ (x @ w1.T) + b1, 0)
        expected.append(float((a @ (h @ w2.T) + b2).mean()))
    error = max(abs(a - b) for a, b in zip(expected, actual['graph_logits']))
    if error > tolerance:
        raise Refusal('U08B_NATIVE_DENSE_GCN_PARITY')
    return {'worlds': len(worlds), 'seed': seed, 'max_abs_logit_error': error,
            'tolerance': tolerance, 'numpy_logits': expected, 'native_logits': actual['graph_logits'],
            'trained_checkpoint': False, 'calibrated_measurements': False}
