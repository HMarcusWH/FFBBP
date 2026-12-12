"""Independent D24BG reference: exact integer corner enumeration, reversed factor assembly.

Not an independent proof of inherited pre-D24BG source-factor interval primitives;
those are re-used from immutable source. Producer Bellman code is never imported.
"""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from itertools import product
from fractions import Fraction as Q
from functools import lru_cache
from ffbbp.d24ax_two_survivor_tensor import setup,second_tensor
from ffbbp.d24aw_k2_one_survivor import (
    f,source_masks,source_group_weights,quarter_parent_cells,
    quarter_parent_box,parent_joint_birth_mass,extent_weight,cell_epoch_emission,
    Refusal,PROTOCOL_SHA,CASES,
)
from ffbbp.d24at_birth_cell_envelopes import cell_sites
from ffbbp.d24av_survivor_parent_quarter import survivor_axis0_parent_quarter_cell
from ffbbp.d24au_survivor_beta_cells import conditional_survivor_cell_mass
from ffbbp.d24ar_global_envelope import _source_pop_first_bounds
from ffbbp.d24ay_error_budget import HISTORY_COUNTS

S=1<<144
HIST='2_births_two_survive_no_late'


def enc(a,b=None):
    a=Q(a);b=a if b is None else Q(b)
    if not 0<=a<=b:raise Refusal('review input bounds invalid')
    return (a.numerator*S//a.denominator,-(-(b.numerator*S)//b.denominator))

def mul(x,y):return x[0]*y[0]//S,-(-(x[1]*y[1])//S)
def add(x,y):return x[0]+y[0],x[1]+y[1]

def ps(codes):
    out=[]
    for a,b in codes:
        for op,j in ((survivor_axis0_parent_quarter_cell,a),
                     (lambda x,i:conditional_survivor_cell_mass(1,x,i),b)):
            left=op(j,0);right=op(j,1)
            l=max(Q(left[0]),1-Q(right[1]))
            h=min(Q(left[1]),1-Q(right[0]))
            if not 0<=l<=h<=1:raise Refusal('review conditional law invalid')
            out.append((l.numerator*S//l.denominator,-(-(h.numerator*S)//h.denominator)))
    if len(out)!=4:return None
    return tuple(out)


def full_vertex_extrema(tensors,ranges):
    """Direct enumerate 2**4 shared probability corners and all 2**4 child cells.

    This does NOT relax an axis differently across branches, unlike Bellman.
    """
    lo=[];hi=[]
    for corners in product((0,1),repeat=4):
        prob=[ranges[j][corners[j]] for j in range(4)]
        L=H=0
        for bits,t in zip(product((0,1),repeat=4),tensors):
            weight=1
            for j,v in enumerate(bits):weight*=prob[j] if v==0 else S-prob[j]
            L+=weight*t[0];H+=weight*t[1]
        den=S**4
        lo.append(L//den);hi.append(-(-H//den))
    return min(lo),max(hi)


def recompute(root:Path,case:str):
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA or case not in CASES:raise Refusal('protocol mismatch')
    model,pr,ep,base=setup(proto,case)
    a,b,c=tuple(f(z) for z in base.group_event_weights)
    group0=((True,c),(False,a+b))  # reverse order relative to producer
    raw={}
    for g1,ext0,sites0,f1 in product((True,False),product((1,0),repeat=2),product((1,0),repeat=2),(1,0)):
        raw[(f1,sites0,ext0,g1)]=tuple(enc(*x) for x in second_tensor(model,pr,ep[1],base,f1,sites0,ext0,g1))
    assert len(raw)==64
    combined={}
    for g0,ext0,sites0,f1 in product((True,False),product((1,0),repeat=2),product((1,0),repeat=2),(1,0)):
        weights=source_group_weights(base,g0,2)
        if len(weights)!=2 or {g for g,_ in weights}!={False,True}:
            raise Refusal('independent group alternatives incomplete')
        gA,wA=weights[0];gB,wB=weights[1]
        # Source group mixing occurs BEFORE conditional child-corner enumeration.
        # Reversed source enumeration relative to the producer is deliberate.
        combined[(f1,sites0,ext0,g0)]=tuple(
            add(mul(enc(wB),raw[(f1,sites0,ext0,gB)][j]),
                mul(enc(wA),raw[(f1,sites0,ext0,gA)][j]))
            for j in range(16))
        if len(combined[(f1,sites0,ext0,g0)])!=16:raise Refusal('independent group mixing not exhaustive')
    @lru_cache(None)
    def fst(f0,codes,g0):return cell_sites(base,f0,quarter_parent_box(codes),g0)
    @lru_cache(None)
    def emit(f0,codes,g0,sites,ext):return enc(*cell_epoch_emission(model,pr,ep[0],fst(f0,codes,g0)[1],sites,ext))
    @lru_cache(None)
    def child(codes,ranges,f1,sites,ext,g0):
        return full_vertex_extrema(combined[(f1,sites,ext,g0)],ranges)
    fields={};total=(0,0)
    parents=[(codes,enc(*parent_joint_birth_mass(codes)),ps(codes)) for codes in quarter_parent_cells(2)]
    assert len(parents)==64
    for f0,f1 in ((1,1),(1,0),(0,1),(0,0)):
        subtotal=(0,0)
        for codes,pold,ranges in reversed(parents):
            for g0,gw in group0:
                probs,_=fst(f0,codes,g0)
                for s0 in product((1,0),repeat=2):
                    mask=source_masks(base,s0,g0,2)
                    if len(mask)!=1 or mask[0][0]!=(0,1):raise Refusal('source mask changed')
                    for e0 in product((1,0),repeat=2):
                        extw=f(model.extent_initial_by_site[s0[1]][e0[1]])*f(model.extent_initial_by_site[s0[0]][e0[0]])
                        # Different outward multiplication order from producer.
                        fact=mul(enc(*mask[0][1]),enc(*probs[s0]))
                        fact=mul(fact,enc(extw))
                        fact=mul(fact,emit(f0,codes,g0,s0,e0))
                        fact=mul(fact,enc(gw))
                        fact=mul(fact,pold)
                        fact=mul(fact,child(codes,ranges,f1,s0,e0,g0))
                        subtotal=add(subtotal,fact)
        prior=enc(f(base.field_transition[f0][f1])*f(base.field_initial[f0]))
        mass=mul(prior,mul(subtotal,enc(*_source_pop_first_bounds(base)[2])))
        fields[f'{f0},{f1}']=(str(Q(mass[0],S)),str(Q(mass[1],S)))
        total=add(total,mass)
    return {'lower_exact':str(Q(total[0],S)),'upper_exact':str(Q(total[1],S)),
            'field_pairs':fields,'source_second_contexts':len(raw),'parent_cells':len(parents),
            'direct_shared_corner_count_per_context':16,'precision_bits':144}


def exact_box_vertex_review(certificate):
    entries=certificate['history_intervals']
    q=[Q(x) for x in certificate['finite_q2_count_posterior_exact']]
    if len(entries)!=10 or len(q)!=3 or sum(q)!=1:raise Refusal('review q2/count corruption')
    counts=[e['terminal_count'] for e in entries]
    if {e['history'] for e in entries}!=set(HISTORY_COUNTS):raise Refusal('source histories changed')
    maximum=(-Q(1),-1,'')
    for flips in product((0,1),repeat=10):
        masses=[Q(entry['upper_exact'] if bit else entry['lower_exact']) for entry,bit in zip(entries,flips)]
        denom=sum(masses)
        if denom<=0:raise Refusal('zero evidence vertex')
        for n in range(3):
            z=sum(m for m,k in zip(masses,counts) if k==n)/denom
            d=abs(z-q[n])
            if d>maximum[0]:maximum=(d,n,'UPPER' if z>=q[n] else 'LOWER')
    return {'TV_upper_exact':str(maximum[0]),'active_terminal_count':maximum[1],
            'active_endpoint':maximum[2],'vertices':1024}


def verify(root,docsdir,case):
    root=Path(root);docsdir=Path(docsdir)
    certfile=docsdir/(case+'.D24BG_CERT.json')
    cert=json.loads(certfile.read_bytes())
    from hashlib import sha256
    parent=root/'evidence/d24bf_count2_sixteenth'/(case+'.D24BF_CERT.json')
    if cert.get('parent_D24BF_cert_sha256')!=sha256(parent.read_bytes()).hexdigest():raise Refusal('parent cert replacement')
    orig=json.loads(parent.read_bytes())
    if cert.get('case_id')!=case or (cert.get('classification'),cert.get('claim'))!=('PRIVATE','SOFT_ONLY'):
        raise Refusal('false classification')
    for forbidden in ('full_source_exact_real_instruction_DAG_proved','one_percent_or_high_fidelity_accuracy_proved',
        'continuous_atomic_W_full_TV_small_proved','independently_qualified_continuous_Beta_accuracy',
        'real_world_identity_causality_or_operational_actions_allowed'):
        if cert.get(forbidden) is not False:raise Refusal('unauthorized certificate')
    doc=recompute(root,case)
    pr=cert['new_source_history']
    a,b=Q(pr['lower_exact']),Q(pr['upper_exact'])
    u,v=Q(doc['lower_exact']),Q(doc['upper_exact'])
    if not 0<a<=u<=v<=b:raise Refusal('producer Bellman envelope did not contain independent vertex enclosure')
    if pr['source_second_contexts']!=64 or pr['parent_cells']!=64:raise Refusal('source dimensions differ')
    h=next((r for r in cert['history_intervals'] if r['history']==HIST),None)
    o=next((r for r in orig['history_intervals'] if r['history']==HIST),None)
    if h is None or o is None:raise Refusal('target history absent')
    for item in cert['history_intervals']:
        name=item['history']
        if name!=HIST:
            prev=next(r for r in orig['history_intervals'] if r['history']==name)
            if item['lower_exact']!=prev['lower_exact'] or item['upper_exact']!=prev['upper_exact']:
                raise Refusal('unrelated source history rewritten')
    if not (Q(h['lower_exact'])==max(Q(o['lower_exact']),a) and Q(h['upper_exact'])==min(Q(o['upper_exact']),b)):
        raise Refusal('target intersection changed')
    vtx=exact_box_vertex_review(cert)
    if vtx['TV_upper_exact']!=cert['count_TV_new_upper_exact'] or Q(vtx['TV_upper_exact'])>=Q(cert['count_TV_previous_upper_exact']):
        raise Refusal('box vertex bound not independently reproduced')
    return {'case_id':case,'source_independent_interval':doc,'producer_encloses_direct_vertex_review':True,
        'exact_count_box_review':vtx,'claim':'SOFT_ONLY','classification':'PRIVATE',
        'external_source_factor_instruction_DAG_audit_passed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--certificates',required=True);p.add_argument('--output',required=True);p.add_argument('--case',choices=tuple(CASES),required=True)
    args=p.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    for case in (args.case,):
        x=verify(Path(args.source),Path(args.certificates),case)
        (out/(case+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
        print('PASS',case,'TV',float(Q(x['exact_count_box_review']['TV_upper_exact'])),flush=True)
