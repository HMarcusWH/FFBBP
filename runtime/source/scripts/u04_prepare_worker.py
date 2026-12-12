#!/usr/bin/env python3
"""Fixed local prepare-only worker. No native commit or source-correction API."""
import sys,os,json,base64,resource,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp import p1p2_r81_transaction as J

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(30,30))
    resource.setrlimit(resource.RLIMIT_FSIZE,(32_000_000,32_000_000))
    # Linux no_new_privs is helpful but not malicious-code confinement.
    if sys.platform!='linux' or ctypes.CDLL(None,use_errno=True).prctl(38,1,0,0,0)!=0:
        raise ValueError('U04_NO_NEW_PRIVS_REQUIRED')
    line=sys.stdin.buffer.readline(1_000_001)
    if len(line)>1_000_000:raise ValueError('U04_GRANT_SIZE')
    r=json.loads(line)
    if set(r)!={'schema','journal','output','expected'} or r['schema']!='FFBBP_U04_CURRENT_FUNCTIONAL_JOB_SERVICE_V1':
        raise ValueError('U04_GRANT_SCHEMA')
    db=Path(r['journal']);out=Path(r['output'])
    if db.parent!=Path.cwd() or out.parent!=Path.cwd() or db.is_symlink() or out.exists() or out.is_symlink():
        raise ValueError('U04_GRANT_PRIVATE_PATH')
    j=J.Transaction(db)
    try:p=j.prepare(r['expected'])
    finally:j.close()
    p=dict(p);p['posterior_blob_base64']=base64.b64encode(p.pop('posterior_blob')).decode('ascii')
    payload=J.canonical(p)
    if len(payload)>32_000_000:raise ValueError('U04_PREPARED_LIMIT')
    fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
    print(json.dumps({'prepared_digest':p['prepared_digest'],'native_commit_performed':False}))
if __name__=='__main__':main()
