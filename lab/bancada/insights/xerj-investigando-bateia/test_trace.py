"""Independent synthetic contract tests for the local context-selection diagnosis."""
import copy
import hashlib
import importlib.util
from pathlib import Path
import socket
import subprocess
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
COMMIT = 'b' * 40


def load_trace():
    spec = importlib.util.spec_from_file_location('independent_context_trace', HERE / 'trace.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def span(start=1, end=1, path='sample.txt'):
    return dict(repository='fixture/sample', commit=COMMIT, path=path,
                start_line=start, end_line=end)


def request(text='alpha beta', maximum=8, familiar=None, extra=()):
    ref = dict(owner='fixture', repo='sample', commit=COMMIT)
    items = []
    for path, content in [('sample.txt', text), *extra]:
        items.append(dict(kind='file', ref=copy.deepcopy(ref), path=path,
                          content=content, content_hash='sha256:' + hashlib.sha256(content.encode()).hexdigest()))
    return dict(schema_version='1', question='alpha beta', familiar_approaches=familiar or [],
                max_passages=maximum, review_alternatives=False, algorithm_ideas=False,
                bundles=[dict(schema_version='1', repository=ref, items=items, complete=True)])


def card(req, start=1, end=1, path='sample.txt', matched=('alpha', 'beta'), familiar=(), richness=2):
    item = next(i for i in req['bundles'][0]['items'] if i['path'] == path)
    # The historical API preserves CR in CRLF excerpts and hashes the whole file.
    lines = item['content'].removesuffix('\n').split('\n') if item['content'] else []
    return dict(id='real:' + path + ':' + str(start) + ':' + str(end),
                source=dict(repository='fixture/sample', commit=COMMIT), kind='file',
                origin='UNINTERPRETED_EXCERPT',
                reference=dict(path=path, content_hash=item['content_hash'], start_line=start,
                               end_line=end, excerpt='\n'.join(lines[start-1:end])),
                matched_question_terms=list(matched), familiar_substring_matches=list(familiar),
                distinct_excerpt_words=richness, selection_reasons=[])


def reports(all_cards, local=None, order=None, final=None, terms=('alpha', 'beta'), familiar=()):
    local = all_cards if local is None else local
    order = local if order is None else order
    final = order if final is None else final
    baseline = dict(question_terms=list(terms), familiar_approaches=list(familiar),
                    cards=copy.deepcopy(final), method='current-windows')
    instrumented = dict(question_terms=list(terms), familiar_approaches=list(familiar),
                        all_cards=copy.deepcopy(all_cards), local_cards=copy.deepcopy(local),
                        global_order=copy.deepcopy(order), cards=copy.deepcopy(final),
                        method='text-splitter-ablation-diversity')
    for field in ('all_cards', 'local_cards', 'global_order', 'cards'):
        for c in instrumented[field]:
            c['id'] = 'experimental:' + c['id']
    return baseline, instrumented


class TraceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace = load_trace()

    def analyze(self, req, target, base, instrumented):
        original = copy.deepcopy((req, target, base, instrumented))
        with mock.patch.object(subprocess, 'run', side_effect=AssertionError('process')), \
             mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('process')), \
             mock.patch.object(socket, 'socket', side_effect=AssertionError('network')), \
             mock.patch.object(Path, 'write_text', side_effect=AssertionError('write')), \
             mock.patch.object(Path, 'write_bytes', side_effect=AssertionError('write')):
            try:
                return self.trace.analyze(req, target, base, instrumented)
            finally:
                self.assertEqual((req, target, base, instrumented), original)

    def invalid(self, req, target, base, instrumented):
        with self.assertRaises(ValueError):
            self.analyze(req, target, base, instrumented)

    def test_metrics_exposes_the_previous_measurement_contract(self):
        self.assertTrue(callable(self.trace.METRICS.OLD.measure))
        self.assertTrue(callable(self.trace.METRICS.measure_arm))
        self.assertTrue(callable(self.trace.METRICS.trace_target))

    def test_import_does_not_execute_processes_network_or_write_outputs(self):
        with mock.patch.object(subprocess, 'run', side_effect=AssertionError('process')), \
             mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('process')), \
             mock.patch.object(socket, 'socket', side_effect=AssertionError('network')), \
             mock.patch.object(Path, 'write_text', side_effect=AssertionError('write')), \
             mock.patch.object(Path, 'write_bytes', side_effect=AssertionError('write')):
            module = load_trace()
            self.assertTrue(callable(module.analyze))

    def test_selected_exact_result_and_baseline_ids_bytes(self):
        req = request('alpha beta\r\ntrailer\r\n')
        c = card(req)
        base, ins = reports([c])
        out = self.analyze(req, span(), base, ins)
        self.assertEqual(set(out), {'question', 'question_terms', 'familiar_approaches',
                                    'target', 'trace', 'local_candidates', 'final_cards'})
        self.assertEqual(out['question'], 'alpha beta')
        self.assertEqual(out['question_terms'], ['alpha', 'beta'])
        self.assertEqual(out['familiar_approaches'], [])
        self.assertEqual(out['target'], span())
        self.assertEqual(out['final_cards'], base['cards'])
        self.assertEqual(out['final_cards'][0]['reference']['excerpt'], 'alpha beta\r')
        self.assertEqual(out['trace'], dict(target=span(),
            containing_candidates=[dict(span=span(), score=[2, 0, 2])],
            local_winner=dict(span=span(), score=[2, 0, 2]), global_position=1,
            final_position=1, first_loss='selected', target_file_selected=True))
        self.assertEqual(out['local_candidates'], [dict(span=span(), score=[2, 0, 2],
            matched_terms=['alpha', 'beta'], familiar_matches=[], contains_target=True,
            is_local_winner=True, comparison_to_winner='winner')])

    def test_first_comparison_criterion_and_canonical_candidate_order(self):
        req = request('alpha beta\nalpha novel extra broad sample\nalpha beta familiar broad sample\nalpha beta extra\nalpha beta extra', familiar=['familiar'])
        cs = [card(req, 1, 1), card(req, 2, 2, matched=['alpha'], richness=5),
              card(req, 3, 3, familiar=['familiar'], richness=5),
              card(req, 4, 4, richness=3), card(req, 5, 5, richness=3)]
        base, ins = reports(list(reversed(cs)), local=[cs[3]], familiar=['familiar'])
        out = self.analyze(req, span(4, 4), base, ins)
        self.assertEqual([x['span']['start_line'] for x in out['local_candidates']], [1, 2, 3, 4, 5])
        self.assertEqual([x['comparison_to_winner'] for x in out['local_candidates']],
                         ['distinct_words', 'matched_terms', 'familiarity', 'winner', 'canonical_tie'])
        self.assertEqual([x['score'] for x in out['local_candidates']],
                         [[2, 0, 2], [1, 0, 5], [2, -1, 5], [2, 0, 3], [2, 0, 3]])
        self.assertEqual([x['contains_target'] for x in out['local_candidates']], [False, False, False, True, False])

    def test_equal_score_uses_end_after_start_and_rejects_late_tie(self):
        req = request('alpha beta\nalpha beta\nalpha beta')
        cs = [card(req, 1, 2), card(req, 1, 1), card(req, 2, 2)]
        base, ins = reports(cs, local=[cs[1]])
        out = self.analyze(req, span(), base, ins)
        self.assertEqual([x['span'] for x in out['local_candidates']], [span(), span(1, 2), span(2, 2)])
        self.assertEqual([x['comparison_to_winner'] for x in out['local_candidates']],
                         ['winner', 'canonical_tie', 'canonical_tie'])
        for wrong in (cs[0], cs[2]):
            base, ins = reports(cs, local=[wrong])
            self.invalid(req, span(), base, ins)

    def test_unicode_go_words_literal_matches_familiar_normalization(self):
        text = 'ALPHA_beta CAFÉ cafe\u0301 foo_bar ١٢٣ Ⅻ 雪雪雪 ² xyz\r\n  Prior\t\t ART\r\n'
        req = request(text, familiar=['FOO_BAR', 'prior art'])
        req['question'] = 'alpha beta café cafe foo bar ١٢٣ 雪雪雪 xyz snow'
        terms = ['alpha', 'bar', 'beta', 'cafe', 'café', 'foo', 'snow', 'xyz', '١٢٣', '雪雪雪']
        matched = ['alpha', 'bar', 'beta', 'cafe', 'café', 'foo', 'xyz', '١٢٣', '雪雪雪']
        c = card(req, 1, 2, matched=matched, familiar=['FOO_BAR', 'prior art'], richness=11)
        base, ins = reports([c], terms=terms, familiar=['FOO_BAR', 'prior art'])
        out = self.analyze(req, span(1, 2), base, ins)
        self.assertEqual(out['local_candidates'][0]['score'], [9, -2, 11])
        self.assertEqual(out['local_candidates'][0]['matched_terms'], matched)
        self.assertEqual(out['local_candidates'][0]['familiar_matches'], ['FOO_BAR', 'prior art'])

    def test_literal_terms_are_words_not_substrings_and_distinct_not_frequency(self):
        req = request('alphabet beta beta beta x 12', familiar=['pha'])
        c = card(req, matched=['beta'], familiar=['pha'], richness=2)
        base, ins = reports([c], familiar=['pha'])
        out = self.analyze(req, span(), base, ins)
        self.assertEqual(out['local_candidates'][0]['score'], [1, -1, 2])

    def test_four_loss_stages_and_no_fragment_union(self):
        req = request('alpha\nbeta\nnovel', maximum=1, extra=[('other.txt', 'alpha beta gamma')])
        a = card(req, 1, 1, matched=['alpha'], richness=1)
        b = card(req, 2, 2, matched=['beta'], richness=1)
        full = card(req, 1, 2)
        richer = card(req, 1, 3, richness=3)
        other = card(req, path='other.txt', richness=3)
        scenarios = [
            ([a, b], [a], [a], [a], 'segmentation', True, 1, 1),
            ([full, richer], [richer], [richer], [richer], 'selected', True, 1, 1),
            ([a, b], [a], [a], [a], 'segmentation', True, 1, 1),
            ([full, other], [full, other], [other, full], [other], 'global_ranking', False, 2, None),
            ([full], [full], [], [], 'global_ranking', False, None, None),
            ([], [], [], [], 'segmentation', False, None, None),
        ]
        for all_c, local, order, final, stage, selected, gp, fp in scenarios:
            with self.subTest(stage=stage, gp=gp):
                base, ins = reports(all_c, local, order, final)
                out = self.analyze(req, span(1, 2), base, ins)
                self.assertEqual(out['trace']['first_loss'], stage)
                self.assertEqual(out['trace']['target_file_selected'], selected)
                self.assertEqual(out['trace']['global_position'], gp)
                self.assertEqual(out['trace']['final_position'], fp)
        req = request('alpha beta\nnovel\nalpha beta extra')
        target_card = card(req, 1, 2, richness=3)
        winner = card(req, 3, 3, richness=3)
        # Same score: earlier start is the winner, so give the later candidate
        # a real third word and an additional literal term instead.
        req['question'] = 'alpha beta extra'
        winner['matched_question_terms'] = ['alpha', 'beta', 'extra']
        base, ins = reports([target_card, winner], [winner], terms=['alpha', 'beta', 'extra'])
        out = self.analyze(req, span(1, 2), base, ins)
        self.assertEqual(out['trace']['first_loss'], 'local_ranking')
        self.assertTrue(out['trace']['target_file_selected'])
        self.assertEqual(out['local_candidates'][0]['comparison_to_winner'], 'matched_terms')

    def test_global_order_is_observed_without_new_lexical_ranking(self):
        req = request(maximum=1, extra=[('other.txt', 'novel')])
        a = card(req)
        b = card(req, path='other.txt', matched=[], richness=1)
        base, ins = reports([a, b], order=[b, a], final=[b])
        out = self.analyze(req, span(), base, ins)
        self.assertEqual(out['trace']['first_loss'], 'global_ranking')
        self.assertEqual(out['trace']['global_position'], 2)
        self.assertEqual(out['final_cards'], base['cards'])

    def test_wrong_or_missing_local_winner_and_duplicate_target_spans(self):
        req = request('alpha\nalpha beta')
        a, b = card(req, matched=['alpha'], richness=1), card(req, 2, 2)
        for local in ([a], [], [a, b]):
            base, ins = reports([a, b], local)
            self.invalid(req, span(), base, ins)
        base, ins = reports([a, b, copy.deepcopy(b)], [b])
        self.invalid(req, span(), base, ins)
        base, ins = reports([], [a])
        self.invalid(req, span(), base, ins)

    def test_false_score_in_every_stage_and_baseline_is_rejected(self):
        req = request()
        c = card(req)
        mutations = [('matched_question_terms', []), ('matched_question_terms', ['alpha', 'beta', 'absent']),
                     ('matched_question_terms', ['alpha', 'alpha']),
                     ('familiar_substring_matches', ['absent']), ('distinct_excerpt_words', 999)]
        for field in ('baseline', 'all_cards', 'local_cards', 'global_order', 'cards'):
            for key, bad in mutations:
                base, ins = reports([c])
                target_card = base['cards'][0] if field == 'baseline' else ins[field][0]
                target_card[key] = bad
                with self.subTest(field=field, key=key, bad=bad):
                    self.invalid(req, span(), base, ins)

    def test_scores_of_unselected_foreign_file_candidates_are_also_validated(self):
        req = request(extra=[('other.txt', 'alpha novel')])
        a = card(req)
        b = card(req, path='other.txt', matched=['alpha'])
        base, ins = reports([a, b], local=[a, b], order=[a], final=[a])
        self.analyze(req, span(), base, ins)
        for field in ('all_cards', 'local_cards'):
            bad = copy.deepcopy(ins)
            bad[field][1]['distinct_excerpt_words'] = 90
            self.invalid(req, span(), base, bad)

    def test_familiar_match_must_be_present_when_normalized_substring_exists(self):
        req = request('alpha beta Prior\t ART', familiar=['prior art'])
        c = card(req, familiar=['prior art'], richness=4)
        base, ins = reports([c], familiar=['prior art'])
        self.analyze(req, span(), base, ins)
        for field in ('all_cards', 'local_cards', 'global_order', 'cards'):
            bad = copy.deepcopy(ins)
            bad[field][0]['familiar_substring_matches'] = []
            self.invalid(req, span(), base, bad)

    def test_integrity_source_excerpt_kind_hash_at_all_stages(self):
        req = request('alpha beta\nnot in excerpt')
        c = card(req)
        for stage in ('baseline', 'all_cards', 'local_cards', 'global_order', 'cards'):
            for part, key, value in [('source', 'repository', 'other/sample'), ('source', 'commit', 'c'*40),
                                     ('reference', 'path', 'absent.txt'), ('reference', 'start_line', 0),
                                     ('reference', 'end_line', 3), ('reference', 'excerpt', 'forged'),
                                     ('reference', 'content_hash', 'sha256:' + hashlib.sha256(b'alpha beta').hexdigest())]:
                base, ins = reports([c])
                chosen = base['cards'][0] if stage == 'baseline' else ins[stage][0]
                chosen[part][key] = value
                with self.subTest(stage=stage, key=key):
                    self.invalid(req, span(), base, ins)
            base, ins = reports([c])
            chosen = base['cards'][0] if stage == 'baseline' else ins[stage][0]
            chosen['kind'] = 'documentation'
            self.invalid(req, span(), base, ins)

    def test_target_source_hash_readability_and_line_contract_without_cards(self):
        req = request('alpha beta')
        base, ins = reports([])
        for key, value in [('repository', 'Fixture/sample'), ('commit', 'c'*40), ('path', 'absent'),
                           ('start_line', 0), ('start_line', True), ('start_line', 1.0),
                           ('end_line', 0), ('end_line', False), ('end_line', 2), ('end_line', '1')]:
            target = span(); target[key] = value
            with self.subTest(key=key, value=value):
                self.invalid(req, target, base, ins)
        for text in ('', ' \t\r\n', 'alpha\x00beta', 'alpha\x01beta'):
            self.invalid(request(text), span(), base, ins)
        bad = copy.deepcopy(req)
        bad['bundles'][0]['items'][0]['content_hash'] = 'sha256:' + '0'*64
        self.invalid(bad, span(), base, ins)
        bad = copy.deepcopy(req); bad['bundles'][0]['items'][0]['kind'] = 'license'
        self.invalid(bad, span(), base, ins)

    def test_target_and_cards_exact_byte_line_prefix_limits(self):
        for text, target, richness in [('é'*1024, span(), 1), ('x\n'*16, span(1,16), 0),
                                       ('x\n'*1024, span(1024,1024), 0)]:
            req = request(text)
            c = card(req, target['start_line'], target['end_line'], matched=[], richness=richness)
            base, ins = reports([c])
            self.assertEqual(self.analyze(req, target, base, ins)['trace']['first_loss'], 'selected')
        for text, target in [('é'*1025, span()), ('x\n'*17, span(1,17)),
                             ('x\n'*1025, span(1025,1025))]:
            req = request(text)
            base, ins = reports([])
            self.invalid(req, target, base, ins)
            c = card(req, target['start_line'], target['end_line'], matched=[], richness=0)
            base, ins = reports([c])
            self.invalid(req, span(), base, ins)

    def test_baseline_equivalence_ignores_only_id_and_report_method(self):
        req = request()
        c = card(req)
        base, ins = reports([c])
        self.analyze(req, span(), base, ins)
        for key, value in [('origin', 'INTERPRETED'), ('selection_reasons', ['invented'])]:
            bad = copy.deepcopy(ins)
            for field in ('all_cards', 'local_cards', 'global_order', 'cards'):
                bad[field][0][key] = copy.deepcopy(value)
            with self.subTest(key=key):
                self.invalid(req, span(), base, bad)
        base, ins = reports([c]); base['cards'] = []
        self.invalid(req, span(), base, ins)

    def test_terms_and_familiarity_must_agree_between_reports(self):
        req = request()
        c = card(req)
        for field, value in [('question_terms', ['different']), ('familiar_approaches', ['different'])]:
            for side in ('baseline', 'instrumented'):
                base, ins = reports([c])
                (base if side == 'baseline' else ins)[field] = value
                self.invalid(req, span(), base, ins)

    def test_prefix_cap_membership_unique_file_and_excerpt_invariants(self):
        req = request(maximum=1, extra=[('other.txt', 'alpha novel')])
        a = card(req)
        b = card(req, path='other.txt', matched=['alpha'])
        bad_reports = [reports([a,b], order=[a,b], final=[b]),
                       reports([a,b], order=[a,b], final=[]),
                       reports([a,b], order=[a,b], final=[a,b]),
                       reports([a], local=[a,b], order=[a], final=[a]),
                       reports([a,b], local=[a], order=[a,b], final=[a]),
                       reports([a,b], local=[a,a,b], order=[a], final=[a]),
                       reports([a,b], local=[a,b], order=[a,a], final=[a])]
        for base, ins in bad_reports:
            self.invalid(req, span(), base, ins)
        req = request(extra=[('other.txt', 'alpha beta')])
        a, b = card(req), card(req, path='other.txt')
        base, ins = reports([a,b])
        self.invalid(req, span(), base, ins)


    def test_coherently_false_literal_term_matches_are_rejected(self):
        req = request('alpha beta')
        for wrong in ([], ['alpha'], ['alpha', 'beta', 'absent'], ['alpha', 'alpha']):
            # Every stage and baseline carries the same false assertion. The
            # source, excerpt, richness and cross-stage equivalence stay valid.
            c = card(req, matched=wrong, richness=2)
            base, ins = reports([c])
            with self.subTest(wrong=wrong):
                self.invalid(req, span(), base, ins)

    def test_coherently_false_familiar_substring_matches_are_rejected(self):
        req = request('alpha beta Prior\t ART', familiar=['prior art', 'unseen'])
        for wrong in ([], ['unseen'], ['prior art', 'unseen']):
            # In particular ['unseen'] preserves the true match count while
            # replacing its identity, so cardinality alone cannot validate it.
            c = card(req, familiar=wrong, richness=4)
            base, ins = reports([c], familiar=['prior art', 'unseen'])
            with self.subTest(wrong=wrong):
                self.invalid(req, span(), base, ins)

if __name__ == '__main__':
    unittest.main()
