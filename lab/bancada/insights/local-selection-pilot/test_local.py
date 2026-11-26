"""Independent prospective target and evaluator contract tests; external execution is mocked."""
import copy
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import unicodedata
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


TARGETS = load('independent_local_targets', HERE / 'targets.py')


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

    def test_all_thirty_eight_historical_targets_excluded(self):
        old = TARGETS._old_labels()
        self.assertEqual(len(old),38)
        normal=lambda text:' '.join(unicodedata.normalize('NFKC',text).casefold().split())
        for label in TARGETS.LABELS:
            for previous in old:
                self.assertNotEqual(label['id'],previous['id'])
                self.assertNotEqual(normal(label['question']),normal(previous['question']))
                self.assertNotEqual(label['anchor'],previous['anchor'])
                if (label['corpus'],label['bundle'],label['path']) == (previous['corpus'],previous['bundle'],previous['path']):
                    self.assertFalse(label['start_line']<=previous['end_line'] and previous['start_line']<=label['end_line'])
        # Exercise exclusion from the second historical round directly.
        old = copy.deepcopy(TARGETS.LABELS[0]);old.update(id='second-round-control',question='A distinct previous query',anchor='distinct previous source')
        with patch.object(TARGETS,'_old_labels',return_value=[old]):
            with self.assertRaisesRegex(ValueError,'old interval overlap'):
                TARGETS.validate(copy.deepcopy(self.frozen))


STAGES=('final','all_cards','local_cards','global_order')


def request(items=(), question='alpha beta', familiar=(), maximum=8):
    ref=dict(owner='fixture',repo='sample',commit='b'*40)
    sources=[dict(kind=kind,ref=copy.deepcopy(ref),path=path,content=text,
                  content_hash='sha256:'+hashlib.sha256(text.encode()).hexdigest()) for path,text,kind in items]
    return dict(schema_version='1',question=question,familiar_approaches=list(familiar),max_passages=maximum,
                bundles=[dict(schema_version='1',repository=ref,items=sources,complete=True)])


def span(path='sample.txt',start=1,end=1,repository='fixture/sample',commit='b'*40):
    return dict(repository=repository,commit=commit,path=path,start_line=start,end_line=end)


def words(text):
    # Go unicode.IsLetter/IsDigit; underscores, marks and nondecimal numbers split.
    result=set();run=[]
    for c in text.lower():
        if unicodedata.category(c).startswith('L') or unicodedata.category(c)=='Nd':run.append(c)
        elif run:result.add(''.join(run));run=[]
    if run:result.add(''.join(run))
    return result


def weight(n,df):
    return math.floor(1_000_000*(1+math.log((n+1)/(df+1)))+0.5)


def local_tuple(card):
    return (len(card.get('matched_question_terms') or []),-len(card.get('familiar_substring_matches') or []),
            sum(len(w)>=3 for w in words(card['reference']['excerpt'])))


def card_key(card):
    return (card['source']['repository'],card['source']['commit'],card['reference']['path'])


def normalized_cards(cards):
    return [{k:v for k,v in card.items() if k not in ('id','method')} for card in cards]


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary=os.environ.get('BATEIA_LOCAL_BRIDGE')
        if not cls.binary:raise unittest.SkipTest('C supplies BATEIA_LOCAL_BRIDGE after independent integration')

    def invoke(self,req,spans=(),policy='current',mode='candidate',**extra):
        payload=dict(mode=mode,request=req,spans=list(spans),ranking='diversity',local_policy=policy)
        payload.update(extra)
        p=subprocess.run([self.binary],input=json.dumps(payload,ensure_ascii=False).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.assertEqual(p.returncode,0,p.stderr.decode(errors='replace'))
        return json.loads(p.stdout)

    def reject(self,payload=None,raw=None):
        p=subprocess.run([self.binary],input=raw if raw is not None else json.dumps(payload,ensure_ascii=True).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.assertNotEqual(p.returncode,0)
        self.assertEqual(p.stdout,b'','failure must not publish a partial JSON report')

    def assert_scoring(self,req,report):
        docs=[]
        for b in req['bundles']:
            for item in b['items']:
                text=item['content']
                if item['kind'] not in TARGETS.KINDS or any(unicodedata.category(c)=='Cc' and c not in '\n\r\t' for c in text):continue
                ws=words('\n'.join(text.removesuffix('\n').split('\n')[:1024]))
                if ws:docs.append(ws)
        n=len(docs);terms=report['question_terms'];df={t:sum(t in d for d in docs) for t in terms}
        self.assertEqual(report['weight_scale'],1_000_000)
        self.assertEqual(report['document_count'],n)
        self.assertEqual(report['term_document_frequency'],df)
        self.assertEqual(report['term_weights'],{t:weight(n,f) for t,f in df.items()})
        self.assertEqual(set(report['weighted_scores']),{c['id'] for c in report['all_cards']})
        for c in report['all_cards']:
            expected=sum(report['term_weights'][t] for t in set(c.get('matched_question_terms') or []))
            self.assertEqual(report['weighted_scores'][c['id']],expected)
        for v in report['term_weights'].values():self.assertGreaterEqual(v,1_000_000)

    def assert_policy(self,req,report,policy):
        self.assert_scoring(req,report)
        self.assertEqual(report['local_policy'],policy)
        grouped={}
        for c in report['all_cards']:grouped.setdefault(card_key(c),[]).append(c)
        local={card_key(c):c for c in report['local_cards']}
        self.assertEqual(set(local),set(grouped))
        for key,candidates in grouped.items():
            candidates=sorted(candidates,key=lambda c:(c['reference']['start_line'],c['reference']['end_line']))
            score=lambda c:((report['weighted_scores'][c['id']],) if policy=='idf' else ())+local_tuple(c)
            self.assertEqual(local[key]['id'],max(candidates,key=score)['id'])
        # Independent greedy global oracle: IDF never enters the global tuple.
        remaining=sorted(report['local_cards'],key=card_key);repos=set();kinds=set();excerpts=set();expected=[]
        while True:
            eligible=[c for c in remaining if c['reference']['excerpt'] not in excerpts]
            if not eligible:break
            c=max(eligible,key=lambda c:(int(c['source']['repository'].lower() not in repos),int(c['kind'] not in kinds))+local_tuple(c))
            expected.append(c['id']);repos.add(c['source']['repository'].lower());kinds.add(c['kind']);excerpts.add(c['reference']['excerpt'])
        self.assertEqual([c['id'] for c in report['global_order']],expected)
        self.assertEqual(report['cards'],report['global_order'][:req.get('max_passages',8)])

    def test_rarity_distinguishes_equal_literal_counts_and_richness(self):
        req=request([('sample.txt','alpha common\nbeta scarce','file'),('other.txt','alpha common alpha common','file')],question='alpha beta')
        spans=[span(start=2,end=2),span()]
        current=self.invoke(req,spans);idf=self.invoke(req,spans,'idf')
        self.assertEqual(current['local_cards'][0]['reference']['start_line'],1)
        self.assertEqual(idf['local_cards'][0]['reference']['start_line'],2)
        self.assertEqual(current['all_cards'],idf['all_cards'])
        self.assertEqual(current['weighted_scores'],idf['weighted_scores'])
        self.assertEqual([local_tuple(c) for c in current['all_cards']],[(1,0,2),(1,0,2)])
        for p,r in [('current',current),('idf',idf)]:self.assert_policy(req,r,p)

    def test_equal_weights_all_tiebreakers_and_absent_terms(self):
        fixtures=[('alpha common\nbeta scarce',[],1),('alpha known\nbeta scarce',['known'],2),
                  ('alpha tiny\nbeta many extra',[],2),('alpha beta\nalpha rich extra',['rich'],1),
                  ('alpha beta\nalpha beta',[],1)]
        for text,familiar,line in fixtures:
            req=request([('sample.txt',text,'file')],question='alpha beta missing',familiar=familiar)
            for policy in ('current','idf',''):
                got=self.invoke(req,[span(start=2,end=2),span()],policy)
                self.assertEqual(got['local_cards'][0]['reference']['start_line'],line)
                self.assertEqual(got['term_document_frequency']['missing'],0)
                self.assert_policy(req,got,policy or 'current')
        # Same weighted sum, different match count (weights are all one million).
        req=request([('sample.txt','alpha beta\nalpha beta gamma','file')],question='alpha beta gamma')
        got=self.invoke(req,[span(),span(start=2,end=2)],'idf');self.assertEqual(got['local_cards'][0]['reference']['start_line'],2)
        # Equal full tuple, equal start: shorter canonical end wins.
        req=request([('sample.txt','alpha\nalpha','file')],question='alpha')
        got=self.invoke(req,[span(end=2),span()],'idf');self.assertEqual(got['local_cards'][0]['reference']['end_line'],1)

    def test_document_frequency_universe_unicode_crlf_and_prefix(self):
        req=request([('sample.txt','ALPHA alpha alpha\r\nβήτα café １２３\r\n','file'),
                     ('duplicate.txt','ALPHA alpha alpha\r\nβήτα café １２３\r\n','documentation'),
                     ('one.txt','x','test'),('blank.txt',' _ ! \t\r\n','file'),
                     ('late.txt','\n'*1024+'missing','file'),('control.txt','alpha\x00beta','file'),
                     ('metadata','alpha beta missing','repository_metadata'),('license','alpha','license')],
                    question='alpha βήτα café １２３ missing')
        got=self.invoke(req,[span(end=2)],'idf');self.assert_scoring(req,got)
        self.assertEqual(got['document_count'],3)
        self.assertEqual(got['term_document_frequency']['alpha'],2)
        self.assertEqual(got['term_document_frequency']['missing'],0)
        excerpt=got['all_cards'][0]['reference']['excerpt'];self.assertIn('\r',excerpt)
        item=req['bundles'][0]['items'][0]
        self.assertEqual(got['all_cards'][0]['reference']['content_hash'],item['content_hash'])
        changed=copy.deepcopy(req);changed['bundles'][0]['items'][0]['content']='alpha\r\nβήτα café １２３\r\n'
        i=changed['bundles'][0]['items'][0];i['content_hash']='sha256:'+hashlib.sha256(i['content'].encode()).hexdigest()
        other=self.invoke(changed,[span(end=2)],'idf')
        self.assertEqual(got['term_document_frequency'],other['term_document_frequency'])
        self.assertEqual(got['term_weights'],other['term_weights'])

    def test_formula_rounding_multiple_document_counts_and_zero(self):
        for n in (0,1,2,3,7,17,31):
            req=request([(f'd{i}.txt',('alpha ' if i%2==0 else '')+('beta ' if i%3==0 else '')+'z','file') for i in range(n)],question='alpha beta absent')
            got=self.invoke(req,[],'idf');self.assert_scoring(req,got)
            self.assertEqual(got['document_count'],n)
        req=request([('alpha.txt','alpha','file')],question='alpha absent')
        got=self.invoke(req,[],'idf');self.assertEqual(got['term_weights']['absent'],1693147)

    def test_identity_distinct_duplicates_and_metadata_not_text(self):
        req=request([('sample.txt','alpha','file')],question='alpha sample owner absent')
        second=copy.deepcopy(req['bundles'][0]);second['repository']['repo']='other'
        for i in second['items']:i['ref']['repo']='other'
        req['bundles'].append(second)
        got=self.invoke(req,[span(),span(repository='fixture/other')],'idf');self.assert_scoring(req,got)
        self.assertEqual(got['document_count'],2)
        self.assertEqual(got['term_document_frequency']['sample'],0)
        self.assertEqual(len(got['local_cards']),2);self.assertEqual(len(got['cards']),1)

    def test_current_matches_real_product_and_previous_bridge(self):
        adapter=load('local_old_generator',HERE.parent/'text-splitter-ablation/ablation.py')
        req=request([('a.go','package a\n'+'// alpha beta\n'*36,'file'),('b.md','# beta\n'+'alpha documentation\n'*21,'documentation')],question='alpha beta')
        spans=adapter.generate(req,'windows',8,'omit')['spans'];baseline=self.invoke(req,mode='baseline')
        current=self.invoke(req,spans)
        self.assertEqual(normalized_cards(baseline['cards']),normalized_cards(current['cards']))
        previous=os.environ.get('BATEIA_ABLATION_BRIDGE')
        if previous:
            p=subprocess.run([previous],input=json.dumps(dict(mode='candidate',request=req,spans=spans,ranking='diversity')).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
            old=json.loads(p.stdout)
            for field in ('cards','all_cards','local_cards','global_order'):
                self.assertEqual(normalized_cards(old[field]),normalized_cards(current[field]))
        idf=self.invoke(req,spans,'idf');self.assertEqual(current['all_cards'],idf['all_cards'])
        self.assert_policy(req,current,'current');self.assert_policy(req,idf,'idf')

    def test_global_uses_literal_score_not_local_weight(self):
        req=request([('a.txt','alpha beta','file'),('b.txt','gamma','file')]+[(f'z{i}.txt','alpha beta','file') for i in range(8)],question='alpha beta gamma',maximum=1)
        spans=[span('a.txt'),span('b.txt')]
        got=self.invoke(req,spans,'idf');self.assertGreater(got['weighted_scores'][got['local_cards'][1]['id']],got['weighted_scores'][got['local_cards'][0]['id']])
        self.assertEqual(got['cards'][0]['reference']['path'],'a.txt');self.assert_policy(req,got,'idf')

    def test_order_dedup_limits_and_atomic_rejection(self):
        req=request([('sample.txt','alpha\nbeta\n'+'z\n'*1024,'file')])
        good=dict(mode='candidate',request=req,spans=[span()],ranking='diversity',local_policy='idf')
        for field,value in [('ranking','lexical'),('ranking','anything'),('local_policy','manual'),('mode','other')]:
            bad=copy.deepcopy(good);bad[field]=value;self.reject(bad)
        for s in [span('absent'),span(start=0),span(start=2,end=1),span(end=17),span(start=1025,end=1025),span(repository='wrong/repo'),span(commit='c'*40)]:
            bad=copy.deepcopy(good);bad['spans'].append(s);self.reject(bad)
        for change in [('review_alternatives',True),('algorithm_ideas',True),('max_passages',65),('question','')]:
            bad=copy.deepcopy(good);bad['request'][change[0]]=change[1];self.reject(bad)
        for text in ('雪'*700,'alpha\x00beta'):
            bad=copy.deepcopy(good);item=bad['request']['bundles'][0]['items'][0];item['content']=text;item['content_hash']='sha256:'+hashlib.sha256(text.encode()).hexdigest();self.reject(bad)
        bad=copy.deepcopy(good);bad['request']['bundles'][0]['items'][0]['content_hash']='sha256:'+'0'*64;self.reject(bad)
        bad=copy.deepcopy(good);bad['spans']=[span()]*65537;self.reject(bad)
        for raw in (json.dumps(good).encode()+b' {}',b'\xff',b'{"request":{"question":"\\ud800"}}',b' '*((16<<20)+1)):
            self.reject(raw=raw)
        a=self.invoke(req,[span(start=2,end=2),span(),span()],'idf')
        b=self.invoke(req,[span(),span(start=2,end=2)],'idf')
        self.assertEqual(a,b)


def measurement(covered=0,size=100,cuts=0,intersections=1,cards=1):
    return dict(targets=1,targets_covered=covered,target_files_present=1,cards=cards,valid_cards=cards,
                invalid_card_indices=[],integrity_rate=1.0 if cards else None,excerpt_bytes=size,
                repeated_exact_excerpt_bytes=0,eligible_short_units=1,
                short_unit_full_intersections=intersections-cuts,short_unit_partial_intersections=cuts,
                short_unit_intersections=intersections,short_unit_cut_rate=cuts/intersections if intersections else None)


def row(id='gain',current=0,idf=1,corpus='0136',stratum='code'):
    result=dict(id=id,corpus=corpus,stratum=stratum,baseline=measurement(current),arms={})
    for policy,covered in [('current',current),('idf',idf)]:
        result['arms'][policy]={s:measurement(covered) for s in STAGES}
        result['arms'][policy].update(diversity=dict(repositories=2,kinds=1),diagnostics={},trace=[],scoring={},local_scoring=[])
    return result


class SummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.runner=load('independent_local_summary',HERE/'evaluate_local.py')

    def test_fixed_arms_pairs_groups_diversity_and_purity(self):
        self.assertEqual(self.runner.ARMS,('current','idf'))
        rows=[row('win'),row('loss',1,0,'xerj-2026-11-08','documentation'),row('tie',0,0)]
        rows[0]['arms']['idf']['final']['excerpt_bytes']=105
        before=copy.deepcopy(rows);out=self.runner.summarize(rows)
        self.assertEqual(rows,before);self.assertEqual(out['cases'],rows);self.assertEqual(out['status'],'measured')
        self.assertEqual(set(out['groups']),{'all','corpus:0136','corpus:xerj-2026-11-08','stratum:code','stratum:documentation'})
        self.assertEqual(out['pairs'],dict(wins=['win'],losses=['loss'],ties=['tie'],targets_delta=0,local_targets_delta=0,excerpt_bytes_delta=5))
        for policy in ('current','idf'):
            g=out['groups']['all'][policy]
            self.assertEqual(g['diversity'],dict(repository_total=6,kind_total=3,responses=3,repository_mean=2,kind_mean=1))
            for stage in STAGES:self.assertEqual(g[stage]['targets'],3)
        self.assertEqual(out['advisory'],'keep_current');self.assertTrue(out['limitations'])
        with self.assertRaises(ValueError):self.runner.summarize([])
        with self.assertRaises(ValueError):self.runner.summarize([rows[0],copy.deepcopy(rows[0])])

    def test_advisory_checks_all_integrity_stages_of_both_arms_and_baseline(self):
        good=row();self.assertEqual(self.runner.summarize([good])['advisory'],'extend_pilot')
        for policy in ('current','idf'):
            for stage in STAGES:
                bad=copy.deepcopy(good);bad['arms'][policy][stage].update(valid_cards=0,invalid_card_indices=[0],integrity_rate=0)
                with self.subTest(policy=policy,stage=stage):
                    self.assertEqual(self.runner.summarize([bad])['advisory'],'keep_current')
        bad=copy.deepcopy(good);bad['baseline'].update(valid_cards=0,invalid_card_indices=[0],integrity_rate=0)
        self.assertEqual(self.runner.summarize([bad])['advisory'],'keep_current')

    def test_advisory_coverage_local_corpus_ast_and_byte_conjuncts(self):
        self.assertEqual(self.runner.summarize([row()])['advisory'],'extend_pilot')
        no_final=row(current=1,idf=1)
        self.assertEqual(self.runner.summarize([no_final])['advisory'],'keep_current')
        bad=row();bad['arms']['current']['local_cards']['targets_covered']=1;bad['arms']['idf']['local_cards']['targets_covered']=0
        self.assertEqual(self.runner.summarize([bad])['advisory'],'keep_current')
        rows=[row('gain1'),row('gain2'),row('loss',1,0,'xerj-2026-11-08')]
        self.assertEqual(self.runner.summarize(rows)['advisory'],'keep_current')
        for value,expected in [(110,'extend_pilot'),(111,'keep_current')]:
            r=row();r['arms']['idf']['final']['excerpt_bytes']=value
            self.assertEqual(self.runner.summarize([r])['advisory'],expected)
        r=row();r['arms']['idf']['final'].update(short_unit_partial_intersections=1,short_unit_full_intersections=0,short_unit_cut_rate=1)
        self.assertEqual(self.runner.summarize([r])['advisory'],'keep_current')
        for field in ('baseline','idf'):
            r=row();m=r['baseline'] if field=='baseline' else r['arms']['idf']['final']
            m.update(short_unit_intersections=0,short_unit_partial_intersections=0,short_unit_full_intersections=0,short_unit_cut_rate=None)
            self.assertEqual(self.runner.summarize([r])['advisory'],'keep_current')
        r=row();r['baseline']['excerpt_bytes']=0
        self.assertEqual(self.runner.summarize([r])['advisory'],'keep_current')
        for policy in ('current','idf'):
            r=row();r['arms'][policy]['all_cards']=measurement(0,0,0,0,0)
            self.assertEqual(self.runner.summarize([r])['advisory'],'keep_current')


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner=load('independent_local_runner',HERE/'evaluate_local.py')
        cls.case=TARGETS.cases(ROOT)[0]

    def report(self):
        t=self.case['targets'][0];req=self.case['request']
        item=next(i for b in req['bundles'] for i in b['items'] if i['path']==t['path'] and b['repository']['owner']+'/'+b['repository']['repo']==t['repository'])
        card=dict(id='mock',method='lab',kind=item['kind'],source=dict(repository=t['repository'],commit=t['commit']),
                  reference=dict(path=t['path'],start_line=t['start_line'],end_line=t['end_line'],excerpt='\n'.join(item['content'].removesuffix('\n').split('\n')[t['start_line']-1:t['end_line']]),content_hash=item['content_hash']),
                  matched_question_terms=[],familiar_substring_matches=[],distinct_excerpt_words=len(words(item['content'])))
        return dict(cards=[card],all_cards=[card],local_cards=[card],global_order=[card],diagnostics={},
                    question_terms=[],familiar_approaches=[],method='local-lab',local_policy='current',document_count=1,
                    term_document_frequency={},term_weights={},weight_scale=1000000,weighted_scores={'mock':0})

    def contexts(self,fake=None):
        r=self.runner;rep=self.report()
        def default_bridge(bridge_path,request,spans=None,mode='baseline',local_policy='current'):
            result=copy.deepcopy(rep);result['local_policy']=local_policy;return result
        import contextlib
        stack=contextlib.ExitStack()
        stack.enter_context(patch.object(r.TARGETS,'validate',return_value=None))
        stack.enter_context(patch.object(r.METRICS.OLD,'short_units',return_value=[]))
        stack.enter_context(patch.object(r.ABLATION,'generate',return_value=dict(spans=copy.deepcopy(self.case['targets']),diagnostics={})))
        stack.enter_context(patch.object(r,'bridge',side_effect=fake or default_bridge))
        return stack

    def test_batch_validation_precedes_every_execution(self):
        r=self.runner
        with patch.object(r.TARGETS,'validate',side_effect=ValueError('bad batch')),patch.object(r,'bridge') as bridge,patch.object(r.ABLATION,'generate') as generate:
            with self.assertRaises(ValueError):r.evaluate_cases([self.case],'unused')
            bridge.assert_not_called();generate.assert_not_called()

    def test_runner_seams_same_spans_admission_order_metadata_and_purity(self):
        r=self.runner;events=[];calls=[];rep=self.report();cases=[copy.deepcopy(self.case)];before=copy.deepcopy(cases)
        def fake(path,request,spans=None,mode='baseline',local_policy='current'):
            events.append(mode);calls.append((copy.deepcopy(request),copy.deepcopy(spans),mode,local_policy))
            out=copy.deepcopy(rep);out['local_policy']=local_policy;return out
        def gen(req,*options):
            events.append('generate');self.assertEqual(options,('windows',8,'omit'))
            return dict(spans=copy.deepcopy(self.case['targets']),diagnostics={})
        with self.contexts(fake),patch.object(r.ABLATION,'generate',side_effect=gen):
            rows=r.evaluate_cases(cases,'mock')
        self.assertEqual(events,['baseline','generate','candidate','candidate'])
        self.assertEqual(cases,before);self.assertEqual(len(calls),3)
        self.assertEqual([c[3] for c in calls[1:]],['current','idf'])
        self.assertEqual(calls[1][1],calls[2][1]);self.assertEqual(calls[1][1],self.case['targets'])
        self.assertEqual(len(rows),1);result=rows[0]
        for k in ('id','corpus','stratum'):self.assertEqual(result[k],self.case[k])
        for policy in ('current','idf'):
            a=result['arms'][policy]
            for stage in STAGES:self.assertEqual(a[stage]['integrity_rate'],1)
            self.assertEqual(a['diversity'],dict(repositories=1,kinds=1))
            self.assertEqual(a['scoring'],dict(document_count=1,term_document_frequency={},term_weights={},weight_scale=1000000))
            self.assertEqual(len(a['trace']),1);self.assertEqual(a['trace'][0]['first_loss'],'selected')
            self.assertEqual(a['trace'][0]['global_position'],1);self.assertEqual(a['trace'][0]['final_position'],1)
            self.assertEqual(a['local_scoring'],[dict(span=self.case['targets'][0],card_id='mock',weighted_coverage=0,literal_score=r.METRICS.score(rep['cards'][0]),is_local_winner=True,contains_target=True)])

    def test_admission_bridge_and_late_case_failure_abort(self):
        r=self.runner
        with self.contexts(),patch.object(r,'bridge',side_effect=RuntimeError('admission failed')),patch.object(r.ABLATION,'generate') as gen:
            with self.assertRaises(RuntimeError):r.evaluate_cases([self.case],'mock')
            gen.assert_not_called()
        count=[0]
        def fake(*args,**kw):
            count[0]+=1
            if count[0]>3:raise RuntimeError('late case failed')
            out=copy.deepcopy(self.report());out['local_policy']=kw.get('local_policy','current');return out
        with self.contexts(fake):
            with self.assertRaises(RuntimeError):r.evaluate_cases([self.case,self.case],'mock')

    def test_current_checks_all_card_fields_except_id_and_method(self):
        r=self.runner
        # Fields beyond selection() must be checked against the actual product.
        for field,value in [('origin','changed'),('selection_reasons',['changed']),('distinct_excerpt_words',-1),('familiar_substring_matches',['invented'])]:
            def fake(path,req,spans=None,mode='baseline',local_policy='current'):
                out=copy.deepcopy(self.report());out['local_policy']=local_policy
                if mode=='candidate' and local_policy=='current':
                    out['cards'][0][field]=value
                return out
            with self.subTest(field=field),self.contexts(fake):
                with self.assertRaises(ValueError):r.evaluate_cases([self.case],'mock')
        def allowed(path,req,spans=None,mode='baseline',local_policy='current'):
            out=copy.deepcopy(self.report());out['local_policy']=local_policy
            if mode=='baseline':out['cards'][0].update(id='productive',method='productive')
            return out
        with self.contexts(allowed):self.assertEqual(len(r.evaluate_cases([self.case],'mock')),1)

    def test_integrity_all_stages_policy_metadata_and_candidates_must_match(self):
        r=self.runner
        mutations=[]
        for stage in ('cards','all_cards','local_cards','global_order'):
            def corrupt(out,stage=stage):out[stage][0]['reference']['content_hash']='sha256:wrong'
            mutations.append(corrupt)
        mutations.extend([
            lambda out:out['all_cards'].clear(),
            lambda out:out.update(document_count=2),
            lambda out:out.update(term_document_frequency={'alpha':1}),
            lambda out:out.update(term_weights={'alpha':1000000}),
            lambda out:out.update(weight_scale=7),
        ])
        for mutate in mutations:
            def fake(path,req,spans=None,mode='baseline',local_policy='current'):
                out=copy.deepcopy(self.report());out['local_policy']=local_policy
                if mode=='candidate' and local_policy=='idf':mutate(out)
                return out
            with self.subTest(mutate=mutate),self.contexts(fake):
                with self.assertRaises(ValueError):r.evaluate_cases([self.case],'mock')

    def test_evaluate_factory_and_bridge_payload(self):
        r=self.runner
        with patch.object(r.TARGETS,'cases',return_value=['sentinel']) as factory,patch.object(r,'evaluate_cases',return_value=['rows']) as run,patch.object(r,'summarize',return_value={'status':'measured'}) as summary:
            self.assertEqual(r.evaluate(ROOT,'mock'),{'status':'measured'})
            factory.assert_called_once_with(ROOT);run.assert_called_once_with(['sentinel'],'mock');summary.assert_called_once_with(['rows'])
        proc=type('Proc',(),{'stdout':b'{}','stderr':b'','returncode':0})()
        with patch.object(r.subprocess,'run',return_value=proc) as call:
            r.bridge('mock',{'x':1},[{'s':2}],mode='candidate',local_policy='idf')
        sent=json.loads(call.call_args.kwargs['input'])
        self.assertEqual(sent,dict(mode='candidate',request={'x':1},spans=[{'s':2}],ranking='diversity',local_policy='idf'))

    def test_cli_exclusive_success_failure_and_creation_race(self):
        r=self.runner
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'result.json';dest.write_text('preserve')
            argv=['evaluate_local.py','--repo-root',str(ROOT),'--bridge','mock','--output',str(dest)]
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',return_value={}) as evaluate:
                with self.assertRaises((ValueError,FileExistsError)):r.main()
            self.assertEqual(dest.read_text(),'preserve')
            dest.unlink()
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',side_effect=ValueError('late failure')):
                with self.assertRaises(ValueError):r.main()
            self.assertFalse(dest.exists())
            def racing(*args):dest.write_text('concurrent exact bytes\n');return dict(status='measured',cases=[])
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',side_effect=racing):
                with self.assertRaises((ValueError,FileExistsError)):r.main()
            self.assertEqual(dest.read_text(),'concurrent exact bytes\n')
            dest.unlink();expected=dict(status='measured',cases=['done'])
            with patch.object(sys,'argv',argv),patch.object(r,'evaluate',return_value=expected):r.main()
            self.assertEqual(json.loads(dest.read_text()),expected)


if __name__=='__main__':unittest.main()
