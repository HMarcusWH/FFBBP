import hashlib
import io
import itertools
import json
from pathlib import Path
import sys
import unittest
import zipfile
from fractions import Fraction as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev55_partition_bounds as bounds
import dev55_recovery as recovery


class PartitionTests(unittest.TestCase):
    def test_linear_grid(self):
        # Exhaustive rational-grid oracle, including signed coefficients.
        grid = [F(i,4) for i in range(5)]
        boxes = [(a,b) for a in grid for b in grid if a <= b]
        vectors = [p for p in itertools.product(grid, repeat=3) if sum(p)==1]
        count = 0
        for p in itertools.product(boxes, repeat=3):
            feasible = [w for w in vectors if all(a<=v<=b for v,(a,b) in zip(w,p))]
            if not feasible:
                continue
            for values in ((-3,1,7),(2,2,-1),(0,0,0)):
                direct = [sum(w*v for w,v in zip(row,values)) for row in feasible]
                self.assertEqual(bounds.integral_bounds(p,[(x,x) for x in values]),(min(direct),max(direct)))
                count += 1
        self.assertGreater(count,1000)

    def test_ratio_grid(self):
        p = [(F(1,4),F(3,4)),(F(1,4),F(3,4))]
        f = [(1,3),(2,4)]
        g = [(-2,1),(3,5)]
        result = bounds.posterior_bounds(p,f,g,steps=40)
        values=[]
        for w in [F(i,16) for i in range(4,13)]:
            for f0,f1,g0,g1 in itertools.product(range(1,4),range(2,5),range(-2,2),range(3,6)):
                z = w*f0+(1-w)*f1
                q = (w*f0*g0+(1-w)*f1*g1)/z
                values.append(q)
                self.assertLessEqual(result['evidence'][0],z)
                self.assertGreaterEqual(result['evidence'][1],z)
                self.assertLessEqual(result['posterior'][0],q)
                self.assertGreaterEqual(result['posterior'][1],q)
        self.assertLess(min(values)-result['posterior'][0],F(1,2**35))
        self.assertLess(result['posterior'][1]-max(values),F(1,2**35))
        self.assertFalse(result['scientific_qualification'])

    def test_continuous_example(self):
        # Uniform x in [0,1], f(x)=1+x, g(x)=x; exact ratio 5/9.
        previous = None
        for n in (1,4,16,64):
            p = [(F(1,n),F(1,n))]*n
            f = [(1+F(i,n),1+F(i+1,n)) for i in range(n)]
            g = [(F(i,n),F(i+1,n)) for i in range(n)]
            result = bounds.posterior_bounds(p,f,g)
            lo,hi=result['posterior']
            self.assertLessEqual(lo,F(5,9)); self.assertGreaterEqual(hi,F(5,9))
            if previous is not None:
                self.assertLess(hi-lo,previous)
            previous=hi-lo
        self.assertLess(previous,F(1,20))

    def test_refusals(self):
        for p in ([],[(0,F(1,2))],[(2,3)],[(1,0)],[(False,1)],[(0.0,1)]):
            with self.assertRaises(ValueError):
                bounds.integral_bounds(p,[(1,1)])
        with self.assertRaises(ValueError): bounds.posterior_bounds([(0,1),(0,1)],[(0,1),(0,1)],[(0,1),(0,1)])
        with self.assertRaises(ValueError): bounds.posterior_bounds([(1,1)],[(1,1)],[(0,1)],steps=True)
        with self.assertRaises(ValueError): bounds.integral_bounds([(1,1)],[(1,1),(1,1)])


class RecoveryTests(unittest.TestCase):
    def make_archive(self, *, payload=b'fixture', extra=None):
        meta={'schema':'PRIVATE_FFBBP_PACKAGE_1','release':'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE',
              'files':{'fixture.txt':hashlib.sha256(b'fixture').hexdigest()}}
        raw=json.dumps(meta).encode()
        memory=io.BytesIO()
        with zipfile.ZipFile(memory,'w') as archive:
            archive.writestr('root/MANIFEST.json',raw)
            archive.writestr('root/fixture.txt',payload)
            if extra: archive.writestr(extra,b'unexpected')
        return zipfile.ZipFile(memory),hashlib.sha256(raw).hexdigest()

    def test_archive_membership(self):
        archive,sha=self.make_archive()
        with archive: self.assertEqual(len(recovery.verify_members(archive,sha)[1]),1)
        for kw in ({'payload':b'changed'},{'extra':'root/extra'},{'extra':'root/../escape'}):
            archive,sha=self.make_archive(**kw)
            with archive,self.assertRaises(ValueError): recovery.verify_members(archive,sha)

    def test_owner_identity(self):
        self.assertEqual(recovery.owner_partition({'a':'1','b':'2','c':'3'},
            {'source/a':'1','source/b':'wrong','parent/b':'2'}),
            {'unchanged_source':1,'separate_parent':1,'unresolved':1})

    def test_classification_pin(self):
        root=Path(__file__).resolve().parents[2]
        path=root/'verification/evidence/DEV54_SWEEP_CLASSIFICATION.json'
        catalog=recovery.parse(path.read_bytes())['reason_catalog']
        rows=recovery.reason_inventory(catalog,{})
        self.assertEqual(sum(r['identities'] for r in rows.values()),458)
        self.assertFalse(any(r['new_test_passes'] for r in rows.values()))
        catalog['N29_OBSERVATIONS']['input_checks']={}
        with self.assertRaises(ValueError): recovery.reason_inventory(catalog,{})


if __name__ == '__main__':
    unittest.main()
