"""Authenticated bounded local HTTP API. Deploy loopback or under explicit TLS.

Input signatures authenticate configured source keys. Roles are pinned in server
configuration, never read from user-supplied role fields. No public default token.
All statistical output is SOFT_ONLY. Multi-tenant distributed operation is not
qualified by this local service.
"""
from __future__ import annotations
import asyncio,hashlib,hmac,json,time
from collections import defaultdict,deque
from fastapi import FastAPI,Request,HTTPException
from starlette.concurrency import run_in_threadpool
from .common import Refusal,BudgetExceeded,NumericInconclusive
from .observations import Scan


def token_digest(token):return hashlib.sha256(token.encode()).hexdigest()


def create_app(runtime,credentials,source_keys,max_body=1_000_000,max_requests_per_minute=120,max_scans=100,max_marks_per_scan=20):
    if not credentials:raise Refusal('no authenticated credentials configured')
    for d,v in credentials.items():
        if len(d)!=64 or v['role'] not in ('ingestor','analyst','auditor','admin'):raise Refusal('credential schema')
    app=FastAPI(title='FFBBP 2.0 local research API',version='2.0.0.post1',docs_url=None,redoc_url=None)
    windows=defaultdict(deque);stats=defaultdict(int);slots=asyncio.Semaphore(1)
    async def auth(request,roles):
        a=request.headers.get('authorization','')
        if not a.startswith('Bearer '):raise HTTPException(401,'authentication required')
        hashed=token_digest(a[7:]);match=next((v for k,v in credentials.items() if hmac.compare_digest(k,hashed)),None)
        if match is None:raise HTTPException(401,'invalid credentials')
        now=time.monotonic();q=windows[hashed]
        while q and q[0]<now-60:q.popleft()
        if len(q)>=max_requests_per_minute:raise HTTPException(429,'rate limit')
        q.append(now)
        if match['role'] not in roles:raise HTTPException(403,'role does not permit this operation')
        return match
    async def body(request):
        chunks=[];n=0
        async for chunk in request.stream():
            n+=len(chunk)
            if n>max_body:raise HTTPException(413,'request too large')
            chunks.append(chunk)
        try:value=json.loads(b''.join(chunks))
        except Exception:raise HTTPException(400,'invalid JSON')
        if not isinstance(value,dict):raise HTTPException(400,'JSON body must be an object')
        return value
    @app.exception_handler(Refusal)
    async def refusal(request,exc):
        from fastapi.responses import JSONResponse
        stats['refused']+=1
        return JSONResponse(status_code=422,content={'status':'RESOURCE_EXHAUSTED' if isinstance(exc,BudgetExceeded) else 'NUMERIC_INCONCLUSIVE' if isinstance(exc,NumericInconclusive) else 'REFUSED','reason':str(exc)})
    @app.get('/v1/health')
    async def health():return {'status':'UP','mode':'PRIVATE_RESEARCH_SOFT_ONLY'}
    @app.post('/v1/scans')
    async def ingest(request:Request):
        user=await auth(request,{'ingestor'});payload=await body(request)
        if set(payload)!={'scan','signature'}:raise Refusal('input envelope')
        scan=Scan.from_dict(payload['scan'])
        if scan.source_id not in user.get('sources',[]) or scan.source_id not in source_keys:raise HTTPException(403,'source not in credential scope')
        if scan.epoch>=max_scans:raise Refusal('service scan budget')
        if len(scan.marks)>max_marks_per_scan:raise Refusal('service measurement count budget')
        if any(len(y)!=runtime.model.M for y in scan.marks):raise Refusal('service model mark dimension')
        out=await run_in_threadpool(runtime.ingest,scan,payload['signature'],source_keys[scan.source_id]);stats['ingestions']+=1;return out
    @app.post('/v1/analyze')
    async def analysis(request:Request):
        await auth(request,{'analyst'});payload=await body(request)
        if set(payload)-{'compare_models','adaptive'}:raise Refusal('analysis options')
        compare=payload.get('compare_models',False);adaptive=payload.get('adaptive',False)
        if type(compare) is not bool or type(adaptive) is not bool:raise Refusal('analysis options must be boolean')
        if slots.locked():raise HTTPException(429,'inference already in progress')
        async with slots:
            if compare or adaptive:_,receipt=await run_in_threadpool(runtime.replay,compare,1,adaptive)
            else:_,receipt=await run_in_threadpool(runtime.incremental)
        stats['analyses']+=1;return receipt
    @app.get('/v1/result')
    async def result(request:Request):
        await auth(request,{'analyst','auditor'});return runtime.store.load_checkpoint('latest-receipt')
    @app.get('/v1/audit')
    async def audit(request:Request):
        await auth(request,{'auditor'});return runtime.store.verify()
    @app.get('/v1/metrics')
    async def metrics(request:Request):
        await auth(request,{'auditor'});return {'counters':dict(stats),'head_seq':runtime.store.head()['seq']}
    @app.post('/v1/retention')
    async def retention(request:Request):
        await auth(request,{'admin'});p=await body(request)
        if set(p)!={'before_epoch','reason'} or type(p['before_epoch']) is not int or not isinstance(p['reason'],str):raise Refusal('retention input')
        return runtime.store.purge_before_epoch(p['before_epoch'],p['reason'])
    return app
