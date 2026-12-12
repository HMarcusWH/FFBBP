"""Finite error/quotient calculations whose prerequisites are checked explicitly.

These utilities do not turn a particle diagnostic into a certified posterior.
Exact rational lumpability applies to supplied finite joint observation-transition
laws, not automatically to a continuous hidden-field posterior.
"""
from __future__ import annotations
from fractions import Fraction
from dataclasses import dataclass
import math
import numpy as np
from .common import Refusal,check_rows


def posterior_box(lower,upper):
    lo=np.asarray(lower,float);hi=np.asarray(upper,float)
    if lo.ndim!=1 or lo.shape!=hi.shape or not len(lo) or not np.all(np.isfinite(lo)) or not np.all(np.isfinite(hi)) or np.any(lo<0) or np.any(hi<lo) or lo.sum()<=0:raise Refusal('positive-denominator weight enclosures required')
    lb=[];ub=[]
    for i in range(len(lo)):
        ld=lo[i]+sum(hi[j] for j in range(len(lo)) if j!=i);ud=hi[i]+sum(lo[j] for j in range(len(lo)) if j!=i)
        if not math.isfinite(ld+ud) or ld<=0 or ud<=0:raise Refusal('posterior denominator arithmetic inconclusive')
        lb.append(lo[i]/ld);ub.append(hi[i]/ud)
    return {'lower':lb,'upper':ub,'premise':'provided unnormalized weight intervals contain true weights','arithmetic':'binary64, not independently outward-rounded'}


def prior_pruning_tv(prior_discarded_mass,likelihood_upper,evidence_lower):
    if not 0<=prior_discarded_mass<=1 or likelihood_upper<0 or evidence_lower<=0 or not all(math.isfinite(x) for x in (prior_discarded_mass,likelihood_upper,evidence_lower)):raise Refusal('pruning bound premises')
    return min(1.,prior_discarded_mass*likelihood_upper/evidence_lower)


def finite_kernel_path_tv(K,L,steps):
    K=np.asarray(K,float);L=np.asarray(L,float)
    if K.ndim!=2 or K.shape!=L.shape or K.shape[0]!=K.shape[1] or type(steps) is not int or steps<0:raise Refusal('finite kernel shapes/horizon')
    check_rows(K,'K');check_rows(L,'L');epsilon=float(np.max(np.sum(abs(K-L),axis=1)/2))
    return {'one_step_uniform_tv':epsilon,'path_tv_upper':min(1.,1-(1-epsilon)**steps),'same_initial_law_required':True}


def exact_joint_quotient(joint,decision_partition):
    """Coarsest refinement respecting decisions and all actions/observations.

joint[a][x][o][y] is a rational joint observation-next-state probability.
Refinement compares sums into *each* block, for every observation and action.
"""
    A=len(joint);S=len(decision_partition)
    if A<1 or S<1:raise Refusal('empty finite law')
    J=[[[[Fraction(str(v)) for v in row] for row in state] for state in action] for action in joint]
    O=len(J[0][0])
    if O<1 or any(len(a)!=S for a in J) or any(len(x)!=O for a in J for x in a) or any(len(r)!=S for a in J for x in a for r in x):raise Refusal('joint kernel dimensions')
    for a in J:
        for x in a:
            if any(v<0 for r in x for v in r) or sum(v for r in x for v in r)!=1:raise Refusal('joint rows not rational stochastic')
    labels=list(decision_partition)
    for _ in range(S+1):
        blocks=sorted(set(labels),key=str);signatures=[]
        for x in range(S):
            signatures.append((labels[x],tuple(sum(J[a][x][o][y] for y in range(S) if labels[y]==b) for a in range(A) for o in range(O) for b in blocks)))
        unique={};new=[]
        for key in signatures:
            if key not in unique:unique[key]=len(unique)
            new.append(unique[key])
        # Equality of equivalence relations, not arbitrary numeric class IDs.
        if all((new[x]==new[y])==(labels[x]==labels[y]) for x in range(S) for y in range(S)):
            labels=new;break
        labels=new
    B=max(labels)+1;Q=[]
    for a in range(A):
        qa=[]
        for b in range(B):
            members=[x for x in range(S) if labels[x]==b];row=[[sum(J[a][members[0]][o][y] for y in range(S) if labels[y]==c) for c in range(B)] for o in range(O)]
            for x in members:
                if row!=[[sum(J[a][x][o][y] for y in range(S) if labels[y]==c) for c in range(B)] for o in range(O)]:raise Refusal('joint quotient verification failed')
            qa.append([[str(v) for v in r] for r in row])
        Q.append(qa)
    return {'partition':labels,'joint_quotient':Q,'original_states':S,'quotient_states':B,'all_actions_and_observations_checked':True,'arithmetic':'EXACT_RATIONAL','scope':'supplied finite controlled law only'}


@dataclass
class BoundedTestMartingale:
    """Product(1+lambda X), valid when E[X_t|past]<=0, |X_t|<=1.

The class checks numeric ranges, not the conditional null premise. Use of this
calculator is not certification that a supplied stream is a valid e-process.
"""
    stake:float=.5
    log_value:float=0.
    count:int=0
    def update(self,x):
        if not 0<=self.stake<1 or not math.isfinite(x) or not -1<=x<=1:raise Refusal('bounded martingale parameters')
        self.log_value+=math.log1p(self.stake*x);self.count+=1
        return {'log_e_value':self.log_value,'null_conditional_mean_premise_checked':False,'steps':self.count}
