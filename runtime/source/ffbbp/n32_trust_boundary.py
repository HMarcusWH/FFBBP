"""N32 Linux local, source-scoped *synthetic* trust boundary (add-only over N31).

Non-deterministic Ed25519 keys are generated at runtime outside the release ZIP.
Proof of possession, key rotation, revocation and private external-to-DB anchors
are tested; neither real instrumentation nor off-host HSM custody is claimed.
"""
from __future__ import annotations
import hashlib,json,os,re,stat,time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

SCHEMA='FFBBP_N32_LOCAL_BOUNDARY_V1'; CLAIM='SOFT_ONLY'
IDENT=re.compile(r'^[a-z][a-z0-9_]{1,45}$')
class Refusal(ValueError):pass

def canon(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(v):return hashlib.sha256(v).hexdigest()
def digest(v):return sha(canon(v))
def public(k):return k.public_key().public_bytes(encoding=serialization.Encoding.Raw,format=serialization.PublicFormat.Raw).hex()
def sign(k,v):return k.sign(canon(v)).hex()
def verify(pub,v,sig):
    if type(pub)!=str or type(sig)!=str or len(pub)!=64 or len(sig)!=128:raise Refusal('bad key/signature length')
    try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(bytes.fromhex(sig),canon(v))
    except (ValueError,InvalidSignature,TypeError) as exc:raise Refusal('Ed25519 verification failed') from exc

def _secure_dir(p):
    p=Path(p)
    if p.is_symlink():raise Refusal('symlink secret directory')
    p.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=p.stat()
    if not stat.S_ISDIR(s.st_mode) or (s.st_mode&0o077) or s.st_uid!=os.geteuid():raise Refusal('insecure secret directory')
    return p

class KeyStore:
    """Runtime-only private keys, no hardcoded/derivable key seeds, mode 0600."""
    def __init__(self,root):self.root=_secure_dir(root)
    def _path(self,name):
        if type(name)!=str or not IDENT.fullmatch(name):raise Refusal('invalid key identifier')
        return self.root/(name+'.key')
    def new(self,name):
        p=self._path(name)
        k=Ed25519PrivateKey.generate()
        b=k.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption())
        flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC
        fd=os.open(p,flags,0o600)
        try:
            os.fchmod(fd,0o600);os.write(fd,b);os.fsync(fd)
        finally:os.close(fd)
        return public(k)
    def load(self,name):
        p=self._path(name)
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            s=os.fstat(fd)
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or stat.S_IMODE(s.st_mode)!=0o600 or s.st_size!=32:raise Refusal('insecure secret key')
            b=os.read(fd,64)
        finally:os.close(fd)
        return Ed25519PrivateKey.from_private_bytes(b)
    def pub(self,name):return public(self.load(name))

class TrustRegistry:
    """Root-signed, history-verified source authority policy; root pub is supplied outside DB.

    Key transitions are **external ingress policy**, NOT an in-place modification
    of N31's static trust root. A new key epoch requires an explicitly linked
    new N31 journal/root if it will sign N31 native revisions.
    """
    def __init__(self,root_pub,initial,events=()):
        if type(root_pub)!=str or len(root_pub)!=64:raise Refusal('missing external root')
        if type(initial)!=dict or not initial:raise Refusal('missing initial public source registry')
        self.root_pub=root_pub;self.initial=json.loads(canon(initial));self.events=list(events)
        self._replay()
    def _replay(self):
        s={}
        for name,v in self.initial.items():
            if not IDENT.fullmatch(name) or type(v)!=dict or set(v)!={'pub','slots'} or len(v['pub'])!=64 or type(v['slots'])!=list or not v['slots'] or any(type(x)!=str for x in v['slots']):raise Refusal('invalid source scope')
            s[name]={'pub':v['pub'],'epoch':1,'slots':tuple(v['slots']),'revoked':False}
        head=digest({'schema':SCHEMA,'root_pub':self.root_pub,'initial':self.initial})
        for i,item in enumerate(self.events,1):
            if type(item)!=dict or set(item)!={'message','signature'}:raise Refusal('malformed authority event')
            m=item['message'];signature=item['signature']
            if type(m)!=dict or set(m)!={'schema','seq','previous','action','source_id','old_pub','new_pub','next_epoch','claim'}:raise Refusal('bad authority event schema')
            if m['schema']!='N32_SOURCE_KEY_POLICY_V1' or m['claim']!=CLAIM or m['seq']!=i or m['previous']!=head or m['action'] not in ('ROTATE','REVOKE') or m['source_id'] not in s:raise Refusal('authority event mismatch')
            prev=s[m['source_id']]
            if m['old_pub']!=prev['pub'] or m['next_epoch']!=prev['epoch']+(m['action']=='ROTATE'):raise Refusal('invalid epoch or old public key')
            if m['action']=='ROTATE' and (type(m['new_pub'])!=str or len(m['new_pub'])!=64 or m['new_pub']==prev['pub']):raise Refusal('bad rotated key')
            if m['action']=='REVOKE' and (m['new_pub'] is not None or prev['revoked']):raise Refusal('bad revocation')
            verify(self.root_pub,m,signature)
            if m['action']=='ROTATE':prev.update(pub=m['new_pub'],epoch=m['next_epoch'],revoked=False)
            else:prev['revoked']=True
            head=sha(b'N32_AUTHORITY_EVENT:'+canon({'message':m,'signature':signature,'previous':head}))
        self.active=s;self.head=head;self.seq=len(self.events)
    def new_policy(self,key,source_id,action,new_pub=None):
        self._replay()
        if source_id not in self.active:raise Refusal('unknown source')
        row=self.active[source_id]
        m={'schema':'N32_SOURCE_KEY_POLICY_V1','seq':self.seq+1,'previous':self.head,'action':action,'source_id':source_id,
           'old_pub':row['pub'],'new_pub':new_pub,'next_epoch':row['epoch']+(action=='ROTATE'),'claim':CLAIM}
        verify(self.root_pub,m,sign(key,m)) # signer must be pinned root
        out={'message':m,'signature':sign(key,m)}
        TrustRegistry(self.root_pub,self.initial,self.events+[out])
        self.events.append(out);self._replay();return out
    def authorize(self,m,signature,n31_root=None,now=None):
        self._replay()
        if type(m)!=dict or set(m)!={'schema','source_id','epoch','registry_head','n31_source','origin','rights','issued_ns','expires_ns','claim'}:raise Refusal('bad ingress envelope')
        if m['schema']!='N32_SIGNED_SOURCE_INGRESS_V1' or m['claim']!=CLAIM or m['rights']!='SYNTHETIC_ONLY' or m['registry_head']!=self.head:raise Refusal('unqualified or stale ingress')
        src=m['source_id'];a=self.active.get(src)
        if a is None or a['revoked'] or m['epoch']!=a['epoch']:raise Refusal('source revoked, unknown or epoch mismatch')
        inner=m['n31_source']
        if type(inner)!=dict or inner.get('source_id')!=src or inner.get('slot') not in a['slots'] or inner.get('schema')!='N31_SOURCE_EVENT_V1':raise Refusal('source slot not authorized')
        if type(m['origin'])!=str or len(m['origin'])<5 or type(m['issued_ns'])!=int or type(m['expires_ns'])!=int or m['issued_ns']>=m['expires_ns']:raise Refusal('invalid provenance/clock')
        if now is None:now=time.time_ns()
        if not (now-60_000_000_000 <= m['issued_ns'] <= now+5_000_000_000 and now <= m['expires_ns']):raise Refusal('locally stale signed source')
        verify(a['pub'],m,signature)
        if n31_root is not None:
            r=n31_root.get('source_keys',{}).get(src)
            if r is None or r.get('pub')!=a['pub'] or inner['slot'] not in r.get('slots',[]):raise Refusal('N31 static root cannot accept changed key without epoch handoff')
        return {'source_id':src,'epoch':a['epoch'],'origin':m['origin'],'source_message_sha256':digest(inner),'registry_head':self.head,'trust_scope':'SYNTHETIC_ONLY'}
    def public_ledger(self):return {'schema':SCHEMA,'root_pub':self.root_pub,'initial':self.initial,'events':self.events,'current_head':self.head,'current_seq':self.seq,'active':self.active,'claim':CLAIM,'classification':'PRIVATE'}

class ExternalHeadStore:
    """Separate root-signed append-only checkpoint copies; NOT off-host trusted storage."""
    def __init__(self,directory):self.dir=_secure_dir(directory)
    def pin(self,root_key,root_pub,registry_head,n31_anchor,previous_digest=None):
        if public(root_key)!=root_pub:raise Refusal('wrong external signing root')
        if type(n31_anchor)!=dict or not {'root_sha256','governance_head','source_head','source_generation'}<=set(n31_anchor):raise Refusal('invalid journal anchor')
        idx=len(list(self.dir.glob('checkpoint-*.json')))
        if idx==0 and previous_digest is not None:raise Refusal('first checkpoint must have no prior')
        if idx>0:
            prior=self.dir/f'checkpoint-{idx-1:04}.json'
            if not prior.is_file() or previous_digest!=sha(prior.read_bytes()):raise Refusal('checkpoint chain missing or stale')
        m={'schema':'N32_EXTERNAL_TO_SQLITE_HEAD_V1','seq':idx,'previous_digest':previous_digest,
           'root_pub':root_pub,'registry_head':registry_head,'n31_anchor':n31_anchor,'claim':CLAIM,'classification':'PRIVATE'}
        body={'message':m,'signature':sign(root_key,m)};content=canon(body);h=sha(content)
        p=self.dir/f'checkpoint-{idx:04}.json'
        fd=os.open(p,os.O_WRONLY|os.O_EXCL|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:os.write(fd,content);os.fsync(fd)
        finally:os.close(fd)
        return {'path':str(p),'sha256':h,'seq':idx}
    def check(self,pinned_sha,root_pub,registry_head,n31_anchor):
        if type(pinned_sha)!=str or len(pinned_sha)!=64:raise Refusal('missing independent pin')
        matched=[]
        for p in self.dir.glob('checkpoint-*.json'):
            b=p.read_bytes()
            if sha(b)==pinned_sha:matched.append(json.loads(b))
        if len(matched)!=1:raise Refusal('pinned checkpoint missing or rewritten')
        item=matched[0];m=item['message'];verify(root_pub,m,item['signature'])
        if m['n31_anchor']!=n31_anchor or m['registry_head']!=registry_head or m['root_pub']!=root_pub:raise Refusal('root/registry/journal head mismatch')
        return True
