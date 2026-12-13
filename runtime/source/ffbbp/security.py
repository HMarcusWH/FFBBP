"""Local cryptographic custody, signed records and explicit disclosure policy.

AES-256-GCM and Ed25519 use cryptography/OpenSSL. These controls protect a declared
local trust boundary; they do not establish DP, causal validity or a penetration-
tested production service. Hashes by themselves do not prove source authenticity.
"""
from __future__ import annotations
import base64,hashlib,hmac,json,os,secrets
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature,InvalidTag
from .common import Refusal,canonical,digest


def b64(b):return base64.b64encode(b).decode()
def unb64(s):
    try:return base64.b64decode(s,validate=True)
    except Exception as e:raise Refusal('invalid base64') from e


class CustodyKeys:
    def __init__(self,encryption_key:bytes,signing_key:Ed25519PrivateKey):
        if len(encryption_key)!=32:raise Refusal('AES key must be 256 bits')
        self.encryption_key=encryption_key;self.signing_key=signing_key;self.public=signing_key.public_key()
    @classmethod
    def generate(cls):return cls(AESGCM.generate_key(bit_length=256),Ed25519PrivateKey.generate())
    def save(self,path):
        p=Path(path)
        if p.exists():raise Refusal('refuse overwriting custody key')
        p.parent.mkdir(parents=True,exist_ok=True)
        raw=self.signing_key.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption())
        fd=os.open(str(p),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,'wb') as f:f.write(canonical({'schema':1,'aes256':b64(self.encryption_key),'ed25519':b64(raw)}))
    @classmethod
    def load(cls,path):
        p=Path(path)
        if os.name!='nt' and p.stat().st_mode&0o077:raise Refusal('custody key permissions must exclude group/other')
        d=json.loads(p.read_bytes())
        if set(d)!={'schema','aes256','ed25519'} or d['schema']!=1:raise Refusal('key schema')
        return cls(unb64(d['aes256']),Ed25519PrivateKey.from_private_bytes(unb64(d['ed25519'])))
    def public_bytes(self):return self.public.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
    def seal(self,obj,aad):
        nonce=secrets.token_bytes(12);ct=AESGCM(self.encryption_key).encrypt(nonce,canonical(obj),canonical(aad))
        return nonce+ct
    def open(self,blob,aad):
        try:return json.loads(AESGCM(self.encryption_key).decrypt(blob[:12],blob[12:],canonical(aad)))
        except (InvalidTag,ValueError,json.JSONDecodeError) as e:raise Refusal('encrypted record authentication failed') from e
    def signed(self,obj):return {'payload':obj,'signature':b64(self.signing_key.sign(canonical(obj))),'public_key':b64(self.public_bytes())}


def verify_signed(envelope,trusted_public:bytes):
    if set(envelope)!={'payload','signature','public_key'} or unb64(envelope['public_key'])!=trusted_public:raise Refusal('untrusted signature key')
    try:Ed25519PublicKey.from_public_bytes(trusted_public).verify(unb64(envelope['signature']),canonical(envelope['payload']))
    except (InvalidSignature,ValueError) as e:raise Refusal('invalid signature') from e
    return envelope['payload']


def source_signature(scan,private_key):return b64(private_key.sign(canonical(scan.to_dict())))

def verify_source(scan,signature,public_key):
    try:Ed25519PublicKey.from_public_bytes(public_key).verify(unb64(signature),canonical(scan.to_dict()))
    except (InvalidSignature,ValueError) as e:raise Refusal('source signature invalid') from e


def redact_result(result,salt:bytes,role='analyst'):
    """Only declared aggregate fields leave local custody; analyst has no raw IDs."""
    if role not in ('analyst','auditor'):raise Refusal('disclosure role')
    r={'model_digest':result['model_digest'],'input_digest':result['input_digest'],'status':result['status'],
       'log_evidence':result['log_evidence'],'expected_live_count':result['tracking']['expected_live_count'],
       'cardinality_pmf':result['tracking']['cardinality_pmf'],'field':result['field'],
       'assurance':result['assurance'],'disclosure':'LOCAL_AGGREGATE_NOT_DIFFERENTIALLY_PRIVATE'}
    if role=='auditor':r['trace']=result['trace']
    return r
