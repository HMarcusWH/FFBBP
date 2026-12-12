"""Verify retained research inputs before native testing. No execution of vendor files."""
import argparse
import hashlib
from importlib import metadata
import io
import json
from pathlib import Path
import platform
import sys
import tempfile
import zipfile

BASE = Path(__file__).resolve().parents[1]
RELEASE = BASE/'source'/'release'
BYTE = '8e012667c60ab9cd4bda1522b3826c4286747e4a47bbfc49b5e7a0f841ea1a1d'
PARTS = ('9c8103c6cd9b6f4eeb7264cb834aa883a506560d1198eaabc11d59a6228e7562',
         '04156d93edbac6c59a28d9973e2a9626ce634caf4e8c52afa39b91822bffef5f')
INPUTS = 'dced99b6efb3d36bcdcf9fbe9adddb6b8745b7be96483b187a6b26bd93a54623'
BYTE_LOCK = '06e94a6365680adfce5da0426a2b4d0d52ed9ca7580800e8b79b9ee9e8f0db58'
MODEL_LOCK = '602956644eebe63758cc4713734760849aee0a13593a1e17a170773401ee2b6e'


def verified(data, expected):
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError('digest mismatch for '+expected)
    return data


def package_versions(expected):
    status={}
    for name,pin in expected.items():
        try:
            actual=metadata.version(name)
        except metadata.PackageNotFoundError:
            actual=None
        status[name]={'required':pin,'observed':actual,'matches':actual==pin}
    return status


def dump(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write(data)


def prepare(evidence, parts, dest):
    if (dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(BASE)
            or any(p.is_symlink() for p in dest.parents)):
        raise ValueError('use a new path outside this package')
    if len(parts)!=2:
        raise ValueError('both ordered R02 parts are required')
    byte=json.loads(verified((RELEASE/'U08C_BYTETRACK_NATIVE_LOCK.json').read_bytes(),BYTE_LOCK))
    model=json.loads(verified((RELEASE/'R02_DETECTOR_LOCK.json').read_bytes(),MODEL_LOCK))
    with zipfile.ZipFile(io.BytesIO(verified(evidence.read_bytes(),BYTE))) as z:
        native=verified(z.read('DEPENDENCIES/U08C_NATIVE_RUNTIME.zip'),byte['runtime_archive_sha256'])
    aggregate=verified(b''.join(verified(path.read_bytes(),pin) for path,pin in zip(parts,PARTS,strict=True)),INPUTS)
    with zipfile.ZipFile(io.BytesIO(aggregate)) as z:
        verified(z.read('METADATA/R02_DETECTOR_LOCK.json'),MODEL_LOCK)
        vendor=verified(z.read('DEPENDENCIES/rfdetr_32f70faa_dist.zip'),model['vendor_artifact_sha256'])
        weights=verified(z.read('DEPENDENCIES/rfdetr_upstream_checkpoint_v1_8_run43029288897.zip'),
                         model['checkpoint_artifact_sha256'])
        images={r['filename']:verified(z.read('IMAGES/'+r['filename']),r['sha256'])
                for r in json.loads(z.read('METADATA/IMAGE_PROTOCOL.json'))['images']}
        if set(images)!={'astronaut.png','camera.png','chelsea.png','coffee.png'}:
            raise ValueError('unexpected image panel')
    with zipfile.ZipFile(io.BytesIO(vendor)) as z:
        member,=[x for x in z.namelist() if x.endswith('.whl')]
        wheel=verified(z.read(member),model['wheel_sha256'])
    with zipfile.ZipFile(io.BytesIO(weights)) as z:
        if z.namelist()!=['checkpoint_v1.8.pth']:
            raise ValueError('unexpected checkpoint members')
        checkpoint=verified(z.read('checkpoint_v1.8.pth'),model['checkpoint_sha256'])
        if len(checkpoint)!=model['checkpoint_bytes']:
            raise ValueError('checkpoint size')
    dest=dest.absolute()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        stage=Path(temp)/'inputs'
        dump(stage/'U08C_NATIVE_RUNTIME.zip',native)
        dump(stage/'checkpoint.pth',checkpoint)
        for key,data in images.items():
            dump(stage/'images'/key,data)
        sources=[(wheel,model['runtime_members'],'runtime'),
                 (native,{root+'/'+k:v for root,m in byte['root_manifests'].items() for k,v in m.items()},'native')]
        for data,expected,name in sources:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sorted(z.namelist())!=sorted(expected):
                    raise ValueError('wrong archive membership')
                for path,digest in expected.items():
                    if Path(path).is_absolute() or '..' in Path(path).parts:
                        raise ValueError('unsafe path')
                    dump(stage/name/path,verified(z.read(path),digest))
        report=dict(schema='FFBBP_RESEARCH_INPUT_PREFLIGHT_V1',u08c_capture_sha256=BYTE,
            native_sha256=byte['runtime_archive_sha256'],u08c_members=len(sources[1][1]),
            ordered_parts_sha256=PARTS,detector_inputs_sha256=INPUTS,checkpoint_sha256=model['checkpoint_sha256'],
            checkpoint_bytes=len(checkpoint),vendor_wheel_sha256=model['wheel_sha256'],
            vendor_members=len(sources[0][1]),image_count=len(images),
            model_packages=package_versions(model['host_versions']),
            native_packages=package_versions({'torch':byte['torch_version'],'numpy':byte['numpy_version']}),
            native_python_minor=byte['python_minor'],native_machine=byte['machine'],
            observed_python=platform.python_version(),observed_machine=platform.machine(),
            verified_inputs_only=True,checkpoint_loaded=False,worker_executed=False,release_authorized=False)
        dump(stage/'preflight.json',(json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
        stage.rename(dest)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('evidence',type=Path)
    p.add_argument('parts',type=Path,nargs=2)
    p.add_argument('--out',type=Path,required=True)
    opt=p.parse_args()
    try:
        print(json.dumps(prepare(opt.evidence,opt.parts,opt.out),sort_keys=True,indent=2))
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as exc:
        sys.exit('Input preflight refused: '+str(exc))
