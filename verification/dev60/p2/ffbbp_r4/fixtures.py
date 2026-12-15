"""Deterministic synthetic worlds, with exact normalized finite distributions."""
from __future__ import annotations
from fractions import Fraction as F
from .model import World,Sensor,Opportunity,ABSENT


def build_world(labels=('A','B'),sensors=('s1','s2'),fields=('quiet','active'),nuisances=('low','high')):
    positions=(0,1)
    field_prior={h:F(1,len(fields)) for h in fields}
    field_transition={}
    for a in fields:
        for b in fields:
            field_transition[a,b]=F(3,4) if a==b else F(1,4) if len(fields)==2 else F(1,4)/(len(fields)-1)
    if len(fields)==1: field_transition={(fields[0],fields[0]):F(1)}
    nuisance_prior={z:F(1,len(nuisances)) for z in nuisances}
    initial={};trans={}
    for lab in labels:
        for h in fields:
            absent=F(1,2) if lab=='A' else F(2,3)
            if h=='active': absent-=F(1,12)
            initial[lab,h,ABSENT]=absent
            initial[lab,h,0]=(1-absent)*F(2,3)
            initial[lab,h,1]=(1-absent)*F(1,3)
            for h2 in fields:
                b=F(1,6) if h2=='active' else F(1,8)
                if lab=='B': b=b/F(2)
                trans[lab,h,h2,ABSENT,ABSENT]=1-b
                trans[lab,h,h2,ABSENT,0]=b*F(2,3)
                trans[lab,h,h2,ABSENT,1]=b*F(1,3)
                for pos in positions:
                    death=F(1,5) if h2=='quiet' else F(1,10)
                    trans[lab,h,h2,pos,ABSENT]=death
                    trans[lab,h,h2,pos,pos]=(1-death)*F(3,4)
                    trans[lab,h,h2,pos,1-pos]=(1-death)*F(1,4)
    ss=[]
    for name in sensors:
        intensities={'x':F(1,3) if name=='s1' else F(1,7),
                     'y':F(1,5) if name=='s1' else F(1,3)}
        detect={};emission={};missing={}
        for h in fields:
            for z in nuisances:
                missing[h,z]=F(1,8) if z=='low' else F(1,4)
                if h=='active': missing[h,z]+=F(1,16)
                for pos in positions:
                    det=F(3,5) if pos==0 else F(1,2)
                    if z=='high':det-=F(1,5)
                    if h=='active':det+=F(1,10)
                    detect[h,z,pos]=det
                    xrate=F(3,4) if pos==0 else F(1,4)
                    if h=='active':xrate-=F(1,12)
                    emission[h,z,pos,'x']=xrate
                    emission[h,z,pos,'y']=1-xrate
        ss.append(Sensor(name,intensities,detect,emission,missing))
    return World(tuple(labels),tuple(fields),tuple(nuisances),positions,field_prior,field_transition,
                 initial,trans,nuisance_prior,tuple(ss)).validate()


def sample_episodes():
    return {
        'empty': ((Opportunity('s1','observed',()),Opportunity('s2','observed',())),
                  (Opportunity('s1','observed',()),Opportunity('s2','observed',()))),
        'mixed': ((Opportunity('s1','observed',('x',)),Opportunity('s2','observed',('y',))),
                  (Opportunity('s1','observed',('y','x')),Opportunity('s2','scheduled_missing'))),
        'duplicate_marks': ((Opportunity('s1','observed',('x','x')),Opportunity('s2','unavailable')),
                            (Opportunity('s1','observed',('y',)),Opportunity('s2','observed',('x',)))),
        'missing': ((Opportunity('s1','scheduled_missing'),Opportunity('s2','unavailable')),
                    (Opportunity('s1','observed',()),Opportunity('s2','scheduled_missing'))),
        'clutter': ((Opportunity('s1','observed',('y','y','x')),Opportunity('s2','observed',('x',))),
                    (Opportunity('s1','observed',('x',)),Opportunity('s2','unavailable'))),
    }
