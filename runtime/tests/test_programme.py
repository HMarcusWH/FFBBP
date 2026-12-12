"""Private programme traceability, historical paper and supplement regressions."""
from __future__ import annotations

import copy
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import advance_programme as plan
from scripts import advance_programme_supplement as paper
from scripts import advance_programme_paper as parent


class ProgrammeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backlog, _, cls.baseline, cls.overlay=plan.history(plan.ROOT)
        cls.report=json.loads((plan.ROOT/'records/programme.json').read_bytes())

    def test_replacements_and_their_histories_are_bound(self):
        rows={r['id']:r for r in self.report['tasks']}
        source={k:v['previous_sha256'] for k,v in plan.CHANGES.items()}
        self.assertEqual(set(plan.CHANGES),{p.relative_to(plan.ROOT/'parent').as_posix()
                              for p in (plan.ROOT/'parent').rglob('*') if p.is_file()})
        self.assertEqual(self.report['r93_changes'],
            [dict(path='source/'+k,parent='parent/'+k,**v) for k,v in plan.CHANGES.items()])
        for name, info in plan.CHANGES.items():
            for prefix in ('parent/','source/'):
                rel=prefix+name
                for task in info['tasks']:
                    self.assertIn(rel,rows[task]['evidence_paths'])
                original=plan.read
                def edited(root, reference):
                    return b'changed' if reference==rel else original(root,reference)
                with patch.object(plan,'read',side_effect=edited):
                    with self.assertRaises(ValueError):
                        plan.check_changes(plan.ROOT,source)
            with self.assertRaises(ValueError):
                plan.check_changes(plan.ROOT,{**source,name:info['current_sha256']})

    def test_exact_rebuild(self):
        result=plan.run()
        self.assertEqual(result['independent_acceptances'],0)
        self.assertEqual(result['in_place_unchanged'],2918-len(plan.CHANGES))
        self.assertEqual(result['parent_files_stored_separately'],len(plan.CHANGES))
        self.assertEqual(result['policy'],'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE')

    def test_current_csv_and_required_paths(self):
        with (plan.ROOT/'records/programme.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual([r['id'] for r in rows],plan.IDS)
        self.assertEqual(len(self.report['profiles']),13)
        self.assertEqual(len(self.report['math']),14)
        self.assertEqual(len(self.report['gates']),10)
        self.assertEqual(len({s['id'] for r in self.report['tasks'] for s in r['subtasks']}),370)
        for t, light in zip(self.report['tasks'],rows,strict=True):
            self.assertEqual(t['id'],light['id'])
            self.assertEqual(t['original_exit'],light['original_exit'])
            self.assertEqual(t['status'],'OPEN_UNQUALIFIED')
            self.assertIs(t['independent_acceptance'],False)
            self.assertTrue(t['evidence_paths'])
            self.assertTrue(t['required_evidence'])
            self.assertTrue(set(t['evidence_paths']).issubset(self.report['references_sha256']))

    def test_all_73_release_dependencies(self):
        rows={r['id']:r for r in self.report['tasks']}
        self.assertEqual(rows['B068']['incomplete_ancestors'],73)
        self.assertEqual(rows['B068']['topological_index'],74)
        self.assertIn('F005',rows['B068']['additional_dependencies'])

    def test_cannot_drop_prerequisite(self):
        damaged=copy.deepcopy(self.backlog)
        damaged['dependency_graphs']['integrated_proposed']['B068'].remove('F005')
        with self.assertRaises(ValueError):
            plan.row_data(damaged,self.baseline,self.overlay)

    def test_wrong_exit_and_step(self):
        b=copy.deepcopy(self.baseline)
        b[27]['original_exit']='Convergence is certification'
        with self.assertRaises(ValueError):
            plan.row_data(self.backlog,b,self.overlay)
        damaged=copy.deepcopy(self.backlog)
        damaged['tasks'][27]['proposed_execution']['subtasks'].pop()
        with self.assertRaises(ValueError):
            plan.row_data(damaged,self.baseline,self.overlay)

    def test_overlay_cannot_grant_acceptance(self):
        f=copy.deepcopy(self.overlay)
        f['requirements'][0]['full_acceptance_granted_here']=True
        with self.assertRaises(ValueError):
            plan.row_data(self.backlog,self.baseline,f)

    def test_edited_backlog_fails_pinned_check(self):
        with patch.object(plan,'read',return_value=b'{}'):
            with self.assertRaisesRegex(ValueError,'pinned input'):
                plan.history(plan.ROOT)

    def test_edited_report_fails_comparison(self):
        expected={'records/programme.json':plan.encode(self.report)}
        forged=copy.deepcopy(self.report)
        forged['tasks'][0]['independent_acceptance']=True
        with patch.object(plan,'compile_register',return_value=expected), patch.object(plan,'read',return_value=plan.encode(forged)):
            with self.assertRaisesRegex(ValueError,'evidence changed'):
                plan.run()

    def test_missing_and_external_link(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work).resolve()
            with self.assertRaises(ValueError):
                plan.read(folder,'absent')
            (folder/'alias').symlink_to(plan.ROOT/'records/programme.json')
            with self.assertRaises(ValueError):
                plan.read(folder,'alias')

    def test_historical_evidence(self):
        review=json.loads((plan.ROOT/'records/programme_parent.json').read_bytes())
        self.assertEqual(review['source_zip_sha256'],parent.ZIP)
        self.assertEqual(review['historical_pdf_sha256'],parent.PDF)
        self.assertEqual(set(review['variants']),{'original','modular','standalone'})
        self.assertEqual({v['pages'] for v in review['variants'].values()},{53})
        for field in ('layout_sha256','all_pages_ppm_sha256'):
            self.assertEqual(len({v[field] for v in review['variants'].values()}),1)

    def test_report_and_rounded_bound(self):
        result=paper.run()
        self.assertEqual(result['modular'],result['standalone'])
        self.assertEqual(result['modular']['pages'],3)
        self.assertEqual(paper.upper('0.0000000000003168440203'),r'$3.169\times 10^{-13}$')
        for bad in ['0','NaN','0.0000200001','-0.1']:
            with self.assertRaises(ValueError):
                paper.upper(bad)

    def test_separate_b15_and_b16_dispositions(self):
        data=[json.loads((plan.ROOT/'records'/f'{k}.json').read_bytes()) for k in paper.FILES]
        self.assertIn('records/precision.json',self.report['tasks'][27]['evidence_paths'])
        for key,value in [('b15_historical_decision','PASS'),('b16_decimal_mean_widths',['0.1','0.2','1.1']),
                          ('b16_mpfr_evidence_width','0.00101'),('per_route_leaves',12001),
                          ('formal_implementation_proof',True)]:
            altered=copy.deepcopy(data)
            altered[paper.FILES.index('precision')][key]=value
            with self.assertRaises(ValueError):
                paper.make_tables(altered)

    def test_incomplete_or_unqualified_records(self):
        for index, key in [(0,'journey'),(1,'matched_target_work')]:
            data=[json.loads((plan.ROOT/'records'/f'{k}.json').read_bytes()) for k in paper.FILES]
            data[index][key].pop()
            with self.assertRaises(ValueError):
                paper.make_tables(data)
        data=[json.loads((plan.ROOT/'records'/f'{k}.json').read_bytes()) for k in paper.FILES]
        data[3]['full_release_authorized']=True
        with self.assertRaises(ValueError):
            paper.make_tables(data)


if __name__=='__main__':
    unittest.main()
