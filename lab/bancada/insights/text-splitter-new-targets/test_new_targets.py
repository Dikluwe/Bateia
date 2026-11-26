"""Independent prospective target and evaluator contract tests; external execution is mocked."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TARGETS = load('independent_new_targets', HERE / 'targets.py')


class TargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = TARGETS.cases(ROOT)

    def test_quotas_literal_anchors_and_known_corpora(self):
        from collections import Counter
        self.assertEqual(len(self.frozen), 24)
        self.assertEqual(Counter(c['corpus'] for c in self.frozen), {'0136':12, 'xerj-2026-11-08':12})
        self.assertEqual(Counter(c['stratum'] for c in self.frozen), {'code':16, 'documentation':8})
        identities = set()
        for label, case in zip(TARGETS.LABELS, self.frozen):
            with self.subTest(id=case['id']):
                req = case['request']
                bundle = req['bundles'][label['bundle']]
                item = next(i for i in bundle['items'] if i['path'] == label['path'])
                lines = item['content'].removesuffix('\n').split('\n')
                self.assertEqual(label['anchor'], '\n'.join(lines[label['start_line']-1:label['end_line']]))
                self.assertLessEqual(label['end_line']-label['start_line']+1,16)
                self.assertLessEqual(label['end_line'],1024)
                self.assertLessEqual(len(label['anchor'].encode()),2048)
                self.assertEqual(len(case['targets']),1)
                identities.add(tuple(case['targets'][0][k] for k in ('repository','commit','path')))
                self.assertEqual(req['max_passages'],8)
                self.assertEqual(req['familiar_approaches'],[])
                self.assertFalse(req['review_alternatives'])
                self.assertFalse(req['algorithm_ideas'])
                original = json.loads((ROOT/'lab/bancada/insights'/case['corpus']/'exploration-bundles.json').read_text())
                self.assertEqual(req['bundles'],original)
        self.assertGreaterEqual(len(identities),12)
        for corpus in ('0136','xerj-2026-11-08'):
            for stratum in ('code','documentation'):
                self.assertGreaterEqual(sum(c['corpus']==corpus and c['stratum']==stratum for c in self.frozen),3)

    def test_validate_is_pure_and_cases_have_independent_requests(self):
        cases = copy.deepcopy(self.frozen)
        before = copy.deepcopy(cases)
        self.assertIsNone(TARGETS.validate(cases))
        self.assertEqual(cases,before)
        cases[0]['request']['bundles'][0]['items'][0]['content'] = 'changed'
        self.assertNotEqual(cases[0]['request']['bundles'],cases[1]['request']['bundles'])
        self.assertEqual(TARGETS.cases(ROOT),before)

    def test_reject_every_case_metadata_and_source_mutation(self):
        changes = [
            lambda c: c.pop(),
            lambda c: c[0].update(id=c[1]['id']),
            lambda c: c[0]['request'].update(question=c[1]['request']['question']),
            lambda c: c[0].update(stratum='documentation'),
            lambda c: c[0]['targets'].clear(),
            lambda c: c[0]['targets'][0].update(start_line=0),
            lambda c: c[0]['targets'][0].update(end_line=1025),
            lambda c: c[0]['targets'][0].update(path='missing.go'),
            lambda c: c[0]['request'].update(max_passages=9),
            lambda c: c[0]['request'].update(familiar_approaches=['hint']),
            lambda c: c[0]['request'].update(review_alternatives=True),
            lambda c: c[0]['request'].update(algorithm_ideas=True),
            lambda c: c[0]['request']['bundles'].pop(),
            lambda c: c[0]['request']['bundles'][0]['items'][1].update(content='corrupt'),
        ]
        for change in changes:
            with self.subTest(change=change):
                cases=copy.deepcopy(self.frozen)
                change(cases)
                with self.assertRaises(ValueError): TARGETS.validate(cases)

    def test_rehashed_outside_anchor_source_change_rejected(self):
        cases=copy.deepcopy(self.frozen)
        item=cases[0]['request']['bundles'][0]['items'][1]
        item['content'] += '\n// adversarial change outside target\n'
        item['content_hash']='sha256:'+hashlib.sha256(item['content'].encode()).hexdigest()
        with self.assertRaises(ValueError): TARGETS.validate(cases)

    def test_label_changes_duplicates_overlaps_anchor_and_caps_rejected(self):
        mutations=[dict(id=TARGETS.LABELS[1]['id']),dict(question=TARGETS.LABELS[1]['question']),
                   dict(anchor='not source'),dict(start_line=1,end_line=17),dict(start_line=1025,end_line=1025),
                   dict(bundle=0,path='pool/context_pool.go',start_line=38,end_line=47),
                   dict(path='missing.go'),dict(anchor='x'*2049)]
        for values in mutations:
            labels=copy.deepcopy(TARGETS.LABELS); labels[0].update(values)
            with self.subTest(values=values), patch.object(TARGETS,'LABELS',labels):
                with self.assertRaises(ValueError): TARGETS.validate(copy.deepcopy(self.frozen))
        labels=copy.deepcopy(TARGETS.LABELS); labels[1]=copy.deepcopy(labels[0]); labels[1]['id']='new-overlap'
        with patch.object(TARGETS,'LABELS',labels):
            with self.assertRaises(ValueError): TARGETS.validate(copy.deepcopy(self.frozen))

    def test_old_interval_overlap_rejected_without_changing_frozen_labels(self):
        # A distinct historical label must still exclude its occupied interval.
        old = copy.deepcopy(TARGETS.LABELS[0])
        old.update(id='synthetic-old-interval', question='Which historical interval was reserved?',
                   anchor='A distinct historical anchor, used only to test interval admission.')
        with patch.object(TARGETS,'_old_labels',return_value=[old]):
            with self.assertRaisesRegex(ValueError,'old interval overlap'):
                TARGETS.validate(copy.deepcopy(self.frozen))

    def test_new_interval_overlap_rejected_in_otherwise_consistent_frozen_batch(self):
        # Two distinct anchors overlap in one file; matching metadata and frozen
        # setup ensure the interval rule itself, rather than label drift, rejects it.
        labels = copy.deepcopy(TARGETS.LABELS)
        cases = copy.deepcopy(self.frozen)
        first = labels[0]
        second = labels[1]
        bundle = cases[0]['request']['bundles'][first['bundle']]
        item = next(i for i in bundle['items'] if i['path'] == first['path'])
        start, end = first['start_line'] + 1, first['end_line']
        anchor = '\n'.join(item['content'].removesuffix('\n').split('\n')[start-1:end])
        second.update(bundle=first['bundle'],path=first['path'],start_line=start,end_line=end,anchor=anchor)
        target = copy.deepcopy(cases[0]['targets'][0])
        target.update(start_line=start,end_line=end)
        cases[1]['targets'] = [target]
        with patch.object(TARGETS,'LABELS',labels),patch.object(TARGETS,'_FROZEN_LABELS',copy.deepcopy(labels)):
            with self.assertRaisesRegex(ValueError,'new interval overlap'):
                TARGETS.validate(cases)

    def test_missing_empty_corrupt_and_hash_changed_sources_abort(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(ValueError): TARGETS.cases(root)
            for corpus in ('0136','xerj-2026-11-08'):
                path=root/'lab/bancada/insights'/corpus/'exploration-bundles.json'
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text('[]')
            with self.assertRaises(ValueError): TARGETS.cases(root)
            for corpus in ('0136','xerj-2026-11-08'):
                path=root/'lab/bancada/insights'/corpus/'exploration-bundles.json'
                original=json.loads((ROOT/'lab/bancada/insights'/corpus/'exploration-bundles.json').read_text())
                original[0]['items'][1]['content']+='\ncorrupt'
                path.write_text(json.dumps(original))
            with self.assertRaises(ValueError): TARGETS.cases(root)
            path.write_text('{invalid')
            with self.assertRaises(ValueError): TARGETS.cases(root)


ARMS = {'current_windows':('windows',8,'omit','diversity'),
        'splitter_overlap':('splitter',8,'omit','diversity'),
        'splitter_lexical':('splitter',0,'omit','lexical')}
STAGES = ('final','all_cards','local_cards','global_order')


def measurement(covered=0, size=100, cuts=0, intersections=1, cards=1):
    return dict(targets=1,targets_covered=covered,target_files_present=1,cards=cards,valid_cards=cards,
                invalid_card_indices=[],integrity_rate=1.0 if cards else None,excerpt_bytes=size,
                repeated_exact_excerpt_bytes=0,eligible_short_units=1,
                short_unit_full_intersections=intersections-cuts,short_unit_partial_intersections=cuts,
                short_unit_intersections=intersections,short_unit_cut_rate=cuts/intersections if intersections else None)


def result_row(id, base, overlap, lexical, corpus='0136', stratum='code', size=100):
    row=dict(id=id,corpus=corpus,stratum=stratum,baseline=measurement(base,size),arms={})
    for name,covered in zip(ARMS,(base,overlap,lexical)):
        row['arms'][name]={s:measurement(covered,size) for s in STAGES}
        row['arms'][name].update(diagnostics={},trace=[dict(first_loss='selected' if covered else 'global_ranking')],diversity=dict(repositories=2,kinds=1))
    return row


class SummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner=load('independent_new_target_runner_summary',HERE/'evaluate_new_targets.py')

    def test_fixed_arms(self):
        self.assertEqual(self.runner.ARMS,ARMS)

    def test_pairs_groups_diversity_and_no_case_exclusion(self):
        rows=[result_row('win',0,1,0),result_row('loss',1,0,1,'xerj-2026-11-08','documentation'),result_row('tie',0,0,1)]
        before=copy.deepcopy(rows)
        out=self.runner.summarize(rows)
        self.assertEqual(rows,before)
        self.assertEqual(out['status'],'measured')
        self.assertEqual(out['cases'],rows)
        self.assertEqual(set(out['groups']),{'all','corpus:0136','corpus:xerj-2026-11-08','stratum:code','stratum:documentation'})
        p=out['pairs']['splitter_overlap']
        self.assertEqual(p['wins'],['win']);self.assertEqual(p['losses'],['loss']);self.assertEqual(p['ties'],['tie'])
        self.assertEqual(p['targets_delta'],0);self.assertEqual(p['excerpt_bytes_delta'],0)
        p=out['pairs']['splitter_lexical']
        self.assertEqual(set(p['wins']),{'tie'});self.assertEqual(p['losses'],[])
        for name in ARMS:
            g=out['groups']['all'][name]
            self.assertEqual(g['diversity'],dict(repository_total=6,kind_total=3,responses=3,repository_mean=2,kind_mean=1))
            for stage in STAGES:
                self.assertEqual(g[stage]['targets'],3)
                self.assertEqual(g[stage]['excerpt_bytes'],300)
        self.assertEqual(out['advisory']['splitter_overlap'],'keep_current')
        self.assertEqual(out['advisory']['splitter_lexical'],'extend_pilot')
        self.assertTrue(out['limitations'])

    def test_advisory_requires_every_conjunct_and_each_integrity_stage(self):
        good=result_row('gain',0,1,1)
        self.assertEqual(self.runner.summarize([good])['advisory']['splitter_overlap'],'extend_pilot')
        scenarios=[]
        for stage in STAGES:
            bad=copy.deepcopy(good);bad['arms']['splitter_overlap'][stage]['valid_cards']=0
            bad['arms']['splitter_overlap'][stage]['integrity_rate']=0
            scenarios.append(bad)
        for bytes_ in (111,):
            bad=copy.deepcopy(good);bad['arms']['splitter_overlap']['final']['excerpt_bytes']=bytes_;scenarios.append(bad)
        for rate in (1,None):
            bad=copy.deepcopy(good);m=bad['arms']['splitter_overlap']['final'];m.update(short_unit_cut_rate=rate,short_unit_intersections=0 if rate is None else 1,short_unit_partial_intersections=0 if rate is None else 1);scenarios.append(bad)
        bad=copy.deepcopy(good);bad['baseline'].update(short_unit_intersections=0,short_unit_full_intersections=0,short_unit_cut_rate=None);scenarios.append(bad)
        for bad in scenarios:
            with self.subTest(bad=bad):
                self.assertEqual(self.runner.summarize([bad])['advisory']['splitter_overlap'],'keep_current')
        boundary=copy.deepcopy(good);boundary['arms']['splitter_overlap']['final']['excerpt_bytes']=110
        self.assertEqual(self.runner.summarize([boundary])['advisory']['splitter_overlap'],'extend_pilot')

    def test_empty_rows_fail_and_unknown_denominators_are_not_perfect(self):
        with self.assertRaises(ValueError): self.runner.summarize([])
        row=result_row('unknown',0,1,1)
        for arm in row['arms'].values():
            for stage in STAGES:arm[stage]=measurement(1,0,0,0,0)
        out=self.runner.summarize([row])
        self.assertEqual(out['advisory']['splitter_overlap'],'keep_current')
        g=out['groups']['all']['splitter_overlap']['final']
        self.assertIn(g['integrity_rate'],(None,'Unknown'))
        self.assertIn(g['short_unit_cut_rate'],(None,'Unknown'))


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner=load('independent_new_target_runner',HERE/'evaluate_new_targets.py')
        cls.case=TARGETS.cases(ROOT)[0]

    def report(self):
        t=self.case['targets'][0];req=self.case['request']
        item=next(i for b in req['bundles'] for i in b['items'] if i['path']==t['path'] and b['repository']['owner']+'/'+b['repository']['repo']==t['repository'])
        card=dict(id='mock',kind=item['kind'],source=dict(repository=t['repository'],commit=t['commit']),
                  reference=dict(path=t['path'],start_line=t['start_line'],end_line=t['end_line'],excerpt='\n'.join(item['content'].removesuffix('\n').split('\n')[t['start_line']-1:t['end_line']]),content_hash=item['content_hash']),matched_question_terms=[],familiar_substring_matches=[])
        return dict(cards=[card],all_cards=[card],local_cards=[card],global_order=[card],diagnostics={})

    def test_validate_precedes_all_execution(self):
        r=self.runner
        with patch.object(r.TARGETS,'validate',side_effect=ValueError('bad input')),patch.object(r.METRICS,'bridge') as bridge,patch.object(r.ABLATION,'run_arm') as arm:
            with self.assertRaises(ValueError):r.evaluate_cases([self.case],'unused')
            bridge.assert_not_called();arm.assert_not_called()

    def test_mocked_runner_metadata_trace_purity_and_fixed_arm_calls(self):
        r=self.runner;report=self.report();cases=[copy.deepcopy(self.case)];before=copy.deepcopy(cases)
        with patch.object(r.TARGETS,'validate',return_value=None) as valid,patch.object(r.METRICS,'bridge',return_value=copy.deepcopy(report)) as bridge,patch.object(r.ABLATION,'run_arm',side_effect=lambda *a,**k:copy.deepcopy(report)) as arm,patch.object(r.METRICS.OLD,'short_units',return_value=[]):
            rows=r.evaluate_cases(cases,'mock-bridge')
        valid.assert_called_once();self.assertEqual(cases,before);self.assertEqual(bridge.call_count,1);self.assertEqual(arm.call_count,3)
        self.assertEqual({tuple(c.args[2:]) for c in arm.call_args_list},set(ARMS.values()))
        row=rows[0]
        for key in ('id','corpus','stratum'):self.assertEqual(row[key],self.case[key])
        self.assertEqual(row['baseline']['targets_covered'],1)
        for a in row['arms'].values():
            for stage in STAGES:self.assertEqual(a[stage]['integrity_rate'],1)
            self.assertEqual(a['diversity'],dict(repositories=1,kinds=1))
            self.assertEqual(len(a['trace']),1);self.assertEqual(a['trace'][0]['first_loss'],'selected')
            self.assertEqual(a['trace'][0]['global_position'],1);self.assertEqual(a['trace'][0]['final_position'],1)
            self.assertTrue(a['trace'][0]['containing_candidates']);self.assertIsNotNone(a['trace'][0]['local_winner'])

    def test_integrity_equivalence_caps_and_execution_failures_abort(self):
        r=self.runner;report=self.report()
        variants=[]
        bad=copy.deepcopy(report);bad['cards'][0]['reference']['excerpt']='fabricated';variants.append(bad)
        bad=copy.deepcopy(report);bad['cards']=[];bad['global_order']=[];variants.append(bad)
        bad=copy.deepcopy(report);bad['local_cards']=bad['local_cards']*2;variants.append(bad)
        bad=copy.deepcopy(report);bad['global_order']=bad['global_order']*9;bad['cards']=bad['cards']*9;variants.append(bad)
        for field in ('all_cards','local_cards','global_order'):
            bad=copy.deepcopy(report);bad[field][0]['reference']['content_hash']='sha256:wrong';variants.append(bad)
        for bad in variants:
            with self.subTest(bad=bad),patch.object(r.TARGETS,'validate',return_value=None),patch.object(r.METRICS,'bridge',return_value=copy.deepcopy(report)),patch.object(r.ABLATION,'run_arm',return_value=bad),patch.object(r.METRICS.OLD,'short_units',return_value=[]):
                with self.assertRaises(ValueError):r.evaluate_cases([copy.deepcopy(self.case)],'mock')
        with patch.object(r.TARGETS,'validate',return_value=None),patch.object(r.METRICS,'bridge',side_effect=RuntimeError('bridge failed')),patch.object(r.ABLATION,'run_arm') as arm,patch.object(r.METRICS.OLD,'short_units',return_value=[]):
            with self.assertRaises(Exception):r.evaluate_cases([self.case],'mock')
            arm.assert_not_called()

    def test_evaluate_uses_target_factory(self):
        r=self.runner
        rows = [result_row('delegated',0,1,1)]
        aggregated = dict(status='measured',cases=rows)
        with patch.object(r.TARGETS,'cases',return_value=['sentinel']) as factory,patch.object(r,'evaluate_cases',return_value=rows) as run,patch.object(r,'summarize',return_value=aggregated) as summarize:
            self.assertEqual(r.evaluate(ROOT,'mock'),aggregated)
            factory.assert_called_once_with(ROOT);run.assert_called_once_with(['sentinel'],'mock')
            summarize.assert_called_once_with(rows)

    def test_cli_does_not_overwrite_existing_or_publish_on_failure(self):
        r=self.runner
        with tempfile.TemporaryDirectory() as tmp:
            existing=Path(tmp)/'existing.json';existing.write_text('keep')
            argv=['evaluate_new_targets.py','--repo-root',str(ROOT),'--bridge','mock','--output',str(existing)]
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',return_value=[]) as evaluate:
                with self.assertRaises((ValueError,FileExistsError)):r.main()
            self.assertEqual(existing.read_text(),'keep')
            dest=Path(tmp)/'new.json';argv[-1]=str(dest)
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',side_effect=ValueError('late case failed')):
                with self.assertRaises(ValueError):r.main()
            self.assertFalse(dest.exists())


    def test_cli_refuses_output_created_during_evaluation(self):
        r=self.runner
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'raced.json'
            protected='created concurrently; preserve these exact bytes\n'
            def evaluate(*args,**kwargs):
                dest.write_text(protected)
                return dict(status='measured',cases=[])
            argv=['evaluate_new_targets.py','--repo-root',str(ROOT),'--bridge','mock','--output',str(dest)]
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',side_effect=evaluate):
                with self.assertRaises((ValueError,FileExistsError)):
                    r.main()
            self.assertEqual(dest.read_text(),protected)


if __name__ == '__main__':
    unittest.main()
