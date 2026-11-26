"""Independent segmentation, bridge and loss-attribution contract tests."""
import copy
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


E = load('independent_ablation_evaluator', HERE / 'evaluate_ablation.py')
PILOT = E.PILOT


def request(items=None, maximum=8, question='alpha beta', familiar=None):
    ref = dict(owner='fixture', repo='sample', commit='b'*40)
    collected = [dict(kind=kind, ref=copy.deepcopy(ref), path=path, content=text, content_hash='sha256:' + hashlib.sha256(text.encode()).hexdigest()) for path, text, kind in (items or [])]
    return dict(schema_version='1', question=question, familiar_approaches=familiar or [], max_passages=maximum, bundles=[dict(schema_version='1', repository=ref, items=collected, complete=True)])


def span(path='sample.txt', start=1, end=1, repo='fixture/sample', commit='b'*40):
    return dict(repository=repo, commit=commit, path=path, start_line=start, end_line=end)


def card(req, start=1, end=1, path=None):
    item = next(i for i in req['bundles'][0]['items'] if path is None or i['path'] == path)
    text = '\n'.join(E.OLD.lines(item['content'])[start-1:end])
    return dict(source=dict(repository='fixture/sample', commit='b'*40), kind=item['kind'], reference=dict(path=item['path'], content_hash=item['content_hash'], start_line=start, end_line=end, excerpt=text), matched_question_terms=[], familiar_substring_matches=[], distinct_excerpt_words=sum(len(w) >= 3 for w in E.words(text)))


def report(all_cards, local=None, order=None, final=None):
    local = all_cards if local is None else local
    order = local if order is None else order
    return dict(all_cards=all_cards, local_cards=local, global_order=order, cards=order if final is None else final)


class GenerateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapter = load('independent_adapter_under_test', HERE / 'ablation.py')

    def generated(self, req, segmentation='windows', overlap=0, discard='omit'):
        before = copy.deepcopy(req)
        result = self.adapter.generate(req, segmentation, overlap, discard)
        self.assertEqual(before, req)
        self.assertIsInstance(result['diagnostics'], dict)
        keys = [tuple(s[k] for k in ('repository', 'commit', 'path', 'start_line', 'end_line')) for s in result['spans']]
        self.assertEqual(keys, sorted(set(keys)))
        items = E.OLD.source_items(req)
        for s in result['spans']:
            lines = E.OLD.lines(items[(s['repository'], s['commit'], s['path'])]['content'])
            start, end = s['start_line'], s['end_line']
            self.assertTrue(1 <= start <= end <= min(1024, len(lines)))
            self.assertLessEqual(end-start+1, 16)
            self.assertLessEqual(len('\n'.join(lines[start-1:end]).encode()), 2048)
            self.assertTrue(lines[start-1].strip() and lines[end-1].strip())
        return result

    def test_strict_options(self):
        for args in [('invented', 0, 'omit'), ('windows', 1, 'omit'), ('splitter', 16, 'omit'), ('windows', '8', 'omit'), ('windows', False, 'omit'), ('windows', 0, 'repair')]:
            with self.subTest(args=args), self.assertRaises((ValueError, TypeError)):
                self.adapter.generate(request(), *args)

    def test_windows_exact_starts_and_overlap(self):
        req = request([('sample.txt', '\n'.join('line %d' % i for i in range(1, 41)), 'file')])
        self.assertEqual(self.generated(req)['spans'], [span(start=1,end=16), span(start=17,end=32), span(start=33,end=40)])
        self.assertEqual(self.generated(req, overlap=8)['spans'], [span(start=1,end=16), span(start=9,end=24), span(start=17,end=32), span(start=25,end=40), span(start=33,end=40)])

    def test_windows_bytes_prune_end_not_split_text(self):
        req = request([('sample.txt', '\n'.join(['雪'*200]*20), 'file')])
        self.assertEqual(self.generated(req)['spans'], [span(start=1,end=3), span(start=17,end=19)])
        rescued = self.generated(req, discard='rescue')['spans']
        covered = {n for s in rescued for n in range(s['start_line'],s['end_line']+1)}
        self.assertEqual(covered, set(range(1,21)))

    def test_rescue_without_targets_greedy_missing_runs(self):
        # Window 1 loses lines 3..16 to the impossible second line. Rescue must
        # find representable lines after that line, without changing the source.
        text = 'alpha\r\n' + '雪'*900 + '\r\n' + '\r\n'.join('line %d 雪' % i for i in range(3,34)) + '\r\n'
        req = request([('sample.txt', text, 'file')])
        omitted = self.generated(req)
        rescued = self.generated(req, discard='rescue')
        before = {n for s in omitted['spans'] for n in range(s['start_line'],s['end_line']+1)}
        after = {n for s in rescued['spans'] for n in range(s['start_line'],s['end_line']+1)}
        self.assertEqual(after, set(range(1,34)) - {2})
        self.assertTrue(before < after)
        self.assertIn(span(start=3,end=16), rescued['spans'])
        for name, expected in [('missing_nonblank_before',33-len(before)), ('missing_nonblank_after',1), ('rescued_nonblank_lines',len(after)-len(before))]:
            self.assertEqual(rescued['diagnostics'][name], expected)

    def test_blank_edges_prefix_readability_and_order(self):
        text = '\n\t\nalpha\r\nbeta 雪\r\n  \n' + 'line\n'*1100
        req = request([('z.txt',text,'file'), ('a.md','# alpha\n','documentation'), ('bad.txt','alpha\0beta','file'), ('license','alpha','license')])
        for segmentation, overlap, discard in itertools.product(('windows','splitter'), (0,8), ('omit','rescue')):
            got = self.generated(req,segmentation,overlap,discard)
            self.assertEqual({s['path'] for s in got['spans']}, {'z.txt','a.md'})
            changed = copy.deepcopy(req); changed['bundles'][0]['items'].reverse()
            self.assertEqual(got['spans'], self.generated(changed,segmentation,overlap,discard)['spans'])
        self.assertEqual(self.generated(request())['spans'], [])

    def test_splitter_zero_exact_old_candidates(self):
        for path, text in [('sample.py','def f():\n    return "雪"\n'*10), ('sample.md','# Header\n\nalpha beta\n'*20), ('sample.txt','alpha beta\n'*50)]:
            req = request([(path,text,'file')])
            self.assertEqual(self.generated(req,'splitter')['spans'], PILOT.split_candidates(req)['spans'])

    def test_splitter_overlap_retains_original_and_adds_exact_boundaries(self):
        req = request([('sample.txt','\n'.join('line %d' % n for n in range(1,61)),'file')])
        original = PILOT.split_candidates(req)['spans']
        expected = {tuple(s[k] for k in ('repository','commit','path','start_line','end_line')) for s in original}
        for s in original:
            if s['end_line'] < 60:
                extra = span(start=max(1,s['end_line']-7),end=min(60,s['end_line']+8))
                expected.add(tuple(extra[k] for k in ('repository','commit','path','start_line','end_line')))
        got = self.generated(req,'splitter',8)['spans']
        self.assertEqual({tuple(s[k] for k in ('repository','commit','path','start_line','end_line')) for s in got}, expected)
        self.assertGreater(len(got),len(original))

    def test_all_eight_generators_and_no_target_dependency(self):
        req=request([('sample.go','package p\nfunc F() {\n println("alpha")\n}\n'*20,'file')])
        for segmentation, overlap, discard in itertools.product(('windows','splitter'),(0,8),('omit','rescue')):
            a=self.generated(req,segmentation,overlap,discard)
            changed=copy.deepcopy(req); changed['question']='unrelated'; changed['familiar_approaches']=['alpha']
            self.assertEqual(a,self.generated(changed,segmentation,overlap,discard))

    def test_run_arm_validates_before_generation(self):
        # A rejecting executable is enough: no segmentation may occur after
        # baseline admission fails. C creates executable in task-specific RAM.
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            executable=Path(directory)/'reject'
            executable.write_text('#!/bin/sh\nexit 3\n')
            executable.chmod(0o700)
            with mock.patch.object(self.adapter,'generate',side_effect=AssertionError('segmented invalid input')) as generated:
                with self.assertRaises(subprocess.CalledProcessError):
                    self.adapter.run_arm(request(),str(executable),'windows',0,'omit','diversity')
                generated.assert_not_called()


class MeasurementTests(unittest.TestCase):
    def test_all_four_loss_stages_and_file_selected(self):
        req=request([('sample.txt','one\ntwo\nthree\nfour','file')],maximum=1)
        target=span(start=2,end=3)
        full=card(req,1,4); fragment=card(req,1,2)
        cases=[(report([fragment]),'segmentation',True), (report([full,fragment],[fragment]),'local_ranking',True), (report([full],[full],[full],[]),'global_ranking',False), (report([full]),'selected',True)]
        for out,stage,present in cases:
            trace=E.trace_target(req,target,out)
            self.assertEqual(trace['first_loss'],stage)
            self.assertEqual(trace['target_file_selected'],present)
        trace=E.trace_target(req,target,report([full],[full],[],[]))
        self.assertEqual(trace['first_loss'],'global_ranking')
        self.assertIsNone(trace['global_position'])
        self.assertIsNone(trace['final_position'])
        self.assertEqual(trace['local_winner']['span'],span(start=1,end=4))

    def test_global_position_continues_beyond_cap_and_rank_is_one_based(self):
        req=request([('sample.txt','alpha\nbeta\ngamma','file'),('other.txt','other','file')],maximum=1)
        other=card(req,path='other.txt'); targetcard=card(req,1,3)
        trace=E.trace_target(req,span(start=2,end=3),report([other,targetcard],order=[other,targetcard],final=[other]))
        self.assertEqual(trace['global_position'],2)
        self.assertIsNone(trace['final_position'])
        self.assertEqual(trace['first_loss'],'global_ranking')
        trace=E.trace_target(req,span(start=2,end=3),report([targetcard]))
        self.assertEqual((trace['global_position'],trace['final_position']),(1,1))

    def test_fragments_never_summed_bytes_and_ast_original_denominator(self):
        req=request([('sample.txt','álpha\nbeta 雪\nthird\nfourth','file')])
        cards=[card(req,1,2),card(req,3,4)]
        measured=E.OLD.measure(req,[span(start=1,end=4)],dict(cards=cards),[('fixture/sample','b'*40,'sample.txt',1,4)])
        self.assertEqual(measured['targets_covered'],0)
        self.assertEqual(measured['target_files_present'],1)
        self.assertEqual(measured['short_unit_intersections'],2)
        self.assertEqual(measured['short_unit_partial_intersections'],2)
        self.assertEqual(measured['excerpt_bytes'],sum(len(c['reference']['excerpt'].encode()) for c in cards))
        self.assertNotEqual(measured['excerpt_bytes'],sum(len(c['reference']['excerpt']) for c in cards))
        self.assertEqual(E.trace_target(req,span(start=1,end=4),report(cards))['first_loss'],'segmentation')

    def test_trace_literal_scores_familiarity_and_short_words(self):
        req=request([('sample.txt','alpha beta beta x 雪 123 familiar','file')])
        c=card(req); c.update(matched_question_terms=['alpha','beta'],familiar_substring_matches=['familiar'])
        trace=E.trace_target(req,span(),report([c]))
        self.assertEqual(trace['containing_candidates'][0]['score'],[2,-1,4])
        self.assertEqual(trace['local_winner']['score'],[2,-1,4])

    def test_invalid_integrity_all_intermediate_stages_fail(self):
        req=request([('sample.txt','alpha','file')]); c=card(req)
        for field in ('cards','all_cards','local_cards','global_order'):
            out=report([copy.deepcopy(c)])
            out=copy.deepcopy(out)
            out[field][0]['reference']['content_hash']='sha256:'+'0'*64
            with self.subTest(field=field), self.assertRaises(ValueError):
                E.measure_arm(req,[span()],out,[])

    def test_measurement_rejects_bad_prefix_duplicate_and_non_candidate(self):
        req=request([('sample.txt','alpha\nbeta','file'),('other.txt','gamma','file')],maximum=1)
        a,b=card(req),card(req,path='other.txt')
        for out in (report([a,b],order=[a,b],final=[b]),report([a,b],order=[a,b],final=[]),report([a,b],local=[a,a]),report([a],local=[b]),report([a],order=[b])):
            with self.assertRaises(ValueError): E.measure_arm(req,[],out,[])
        # Correct all/local recovery ceilings differ from the final card.
        good=report([a,b],order=[a,b],final=[a])
        measured=E.measure_arm(req,[span(path='other.txt')],good,[])
        self.assertEqual([measured[k]['targets_covered'] for k in ('all_cards','local_cards','final')],[1,1,0])

    def test_sixteen_arms_and_contrasts_hold_three_factors(self):
        self.assertEqual(len(E.ARMS),16)
        rows=[]
        for corpus in ('a','b'):
            row=dict(corpus=corpus,arms={})
            for segmentation,overlap,discard,ranking in E.ARMS:
                n=overlap+(3 if discard=='rescue' else 0)+(5 if ranking=='lexical' else 0)
                row['arms'][E.arm_key((segmentation,overlap,discard,ranking))]=dict(final=dict(targets_covered=n,target_files_present=2*n,excerpt_bytes=7*n))
            rows.append(row)
        cs=E.contrasts(rows)
        self.assertEqual(len(cs),72)
        for c in cs:
            left,right=c['before'].split('/'),c['after'].split('/')
            self.assertEqual(sum(a!=b for a,b in zip(left,right)),1)
            factor={'overlap8-0':8,'rescue-omit':3,'lexical-diversity':5}[c['factor']]
            self.assertEqual(c['delta']['targets_covered'],factor*(2 if c['group']=='all' else 1))
            self.assertEqual(c['delta']['excerpt_bytes'],7*c['delta']['targets_covered'])


@unittest.skipUnless(os.environ.get('BATEIA_ABLATION_BRIDGE'),'new bridge executable required')
class BridgeTests(unittest.TestCase):
    def call(self,req,spans=(),ranking='diversity',mode='candidate',success=True):
        proc=subprocess.run([os.environ['BATEIA_ABLATION_BRIDGE']],input=json.dumps(dict(mode=mode,request=req,spans=list(spans),ranking=ranking),ensure_ascii=False).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if not success:
            self.assertNotEqual(proc.returncode,0)
            self.assertFalse(proc.stdout.strip())
            return
        self.assertEqual(proc.returncode,0,proc.stderr.decode(errors='replace'))
        return json.loads(proc.stdout)

    def test_local_literal_scores_canonical_ties_and_all_spans(self):
        req=request([('sample.txt','alpha familiar\nalpha novel\nalpha novel extra\nalpha novel extra','file')],question='alpha',familiar=['familiar'])
        ss=[span(start=n,end=n) for n in (4,1,3,2,3)]
        for ranking in ('lexical','diversity'):
            out=self.call(req,ss,ranking)
            self.assertEqual(len(out['all_cards']),4)
            self.assertEqual([c['reference']['start_line'] for c in out['all_cards']],[1,2,3,4])
            self.assertEqual(out['local_cards'][0]['reference']['start_line'],3)
            self.assertEqual(out['cards'],out['global_order'])
            self.assertEqual(E.score(out['all_cards'][0]),[1,-1,2])
            self.assertEqual(out,self.call(req,list(reversed(ss)),ranking))
            E.measure_arm(req,[],out,[])

    def test_global_rankings_differ_complete_order_and_exact_dedup(self):
        req=request([('a.txt','alpha beta gamma','file'),('b.txt','alpha beta','file'),('c.md','other material','documentation'),('d.txt','alpha beta gamma','file')],maximum=2,question='alpha beta gamma')
        ss=[span(path=i['path']) for i in req['bundles'][0]['items']]
        lexical=self.call(req,ss,'lexical'); diversity=self.call(req,ss,'diversity')
        self.assertEqual([c['reference']['path'] for c in lexical['global_order']],['a.txt','b.txt','c.md'])
        self.assertEqual([c['reference']['path'] for c in diversity['global_order']],['a.txt','c.md','b.txt'])
        for out in (lexical,diversity):
            self.assertEqual(len(out['local_cards']),4)
            self.assertEqual(len(out['all_cards']),4)
            self.assertEqual(out['cards'],out['global_order'][:2])
            E.measure_arm(req,[],out,[])
        req['max_passages']=1
        self.assertEqual([c['reference'] for c in self.call(req,ss)['global_order']],[c['reference'] for c in diversity['global_order']])

    def test_repository_novelty_precedes_lexical_in_diversity(self):
        req=request([('a.txt','alpha beta gamma','file'),('b.txt','alpha beta','file')],maximum=2,question='alpha beta gamma')
        other=copy.deepcopy(req['bundles'][0]); other['repository']['repo']='other'; other['items']=other['items'][:1]
        other['items'][0].update(path='z.txt',content='other material',content_hash='sha256:'+hashlib.sha256(b'other material').hexdigest()); other['items'][0]['ref']['repo']='other'
        req['bundles'].append(other)
        ss=[span(path='a.txt'),span(path='b.txt'),span(path='z.txt',repo='fixture/other')]
        self.assertEqual(self.call(req,ss)['cards'][1]['source']['repository'],'fixture/other')
        self.assertEqual(self.call(req,ss,'lexical')['cards'][1]['reference']['path'],'b.txt')

    def test_atomic_validation_hash_caps_flags_and_unknown_rank(self):
        req=request([('sample.txt','alpha\nbeta\n','file')])
        for ranking in ('bad','Diversity','',None):
            # Empty means default in the bridge's Go string representation;
            # only named unknown values are strict invalid rankings.
            if ranking in ('',None): continue
            self.call(req,[span()],ranking,success=False)
        for bad in (span(start=0),span(end=3),span(path='missing'),span(commit='c'*40),span(repo='Fixture/sample')):
            self.call(req,[span(),bad],success=False)
        for content,s in [('x\n'*17,span(end=17)),('é'*1025,span()),('x\n'*1025,span(start=1025,end=1025))]:
            self.call(request([('sample.txt',content,'file')]),[s],success=False)
        for mode in ('candidate','baseline'):
            bad=copy.deepcopy(req); bad['bundles'][0]['items'][0]['content_hash']='sha256:'+'0'*64
            self.call(bad,[span()],mode=mode,success=False)
            for flag in ('review_alternatives','algorithm_ideas'):
                bad=copy.deepcopy(req); bad[flag]=True
                self.call(bad,[span()],mode=mode,success=False)
        for text,s in [('é'*1024,span()),('x\n'*16,span(end=16)),('x\n'*1024,span(start=1024,end=1024))]:
            self.assertEqual(len(self.call(request([('sample.txt',text,'file')]),[s])['cards']),1)

    def test_all_arms_ranking_pairs_receive_same_candidates(self):
        adapter=load('ablation_adapter_integration',HERE/'ablation.py')
        req=request([('sample.txt','\n'.join('alpha line %d'%n for n in range(40)),'file')])
        before=copy.deepcopy(req)
        for segmentation,overlap,discard in itertools.product(('windows','splitter'),(0,8),('omit','rescue')):
            reports=[adapter.run_arm(req,os.environ['BATEIA_ABLATION_BRIDGE'],segmentation,overlap,discard,ranking) for ranking in ('diversity','lexical')]
            self.assertEqual(reports[0]['all_cards'],reports[1]['all_cards'])
            for out in reports: E.measure_arm(req,[],out,[])
        self.assertEqual(req,before)
        with self.assertRaises((ValueError,TypeError)):
            adapter.run_arm(req,os.environ['BATEIA_ABLATION_BRIDGE'],'windows',0,'omit','unknown')

    def test_original_arms_match_real_baseline_and_old_candidate(self):
        adapter=load('ablation_adapter_original_equivalence',HERE/'ablation.py')
        req=request([('sample.py','def alpha():\n    return "beta 雪"\n'*20,'file'),('doc.md','# beta\nalpha context\n'*20,'documentation')])
        new=adapter.run_arm(req,os.environ['BATEIA_ABLATION_BRIDGE'],'windows',8,'omit','diversity')
        self.assertEqual(E.selection(new),E.selection(self.call(req,mode='baseline')))
        old_bridge=os.environ.get('BATEIA_SPLITTER_BRIDGE',os.environ['BATEIA_ABLATION_BRIDGE'])
        old=PILOT._bridge(old_bridge,'candidate',req,PILOT.split_candidates(req)['spans'])
        current=adapter.run_arm(req,os.environ['BATEIA_ABLATION_BRIDGE'],'splitter',0,'omit','diversity')
        self.assertEqual(current['cards'],old['cards'])


if __name__ == '__main__':
    unittest.main()
