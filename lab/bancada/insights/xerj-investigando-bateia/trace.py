"""Pure diagnostics of the admitted exploration bridge's lexical selection."""
import copy
import hashlib
import importlib.util
from pathlib import Path
import unicodedata

_spec = importlib.util.spec_from_file_location(
    'xerj_frozen_ablation_metrics',
    Path(__file__).resolve().parent.parent / 'text-splitter-ablation/evaluate_ablation.py')
METRICS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(METRICS)
_KINDS = frozenset(('file', 'symbol', 'documentation', 'test', 'test_implementation', 'example'))


def _lower(text):
    # Go simple rune lowercase differs from Python's contextual/expanding lower.
    return ''.join(char.lower()[0] for char in text)


def _space(char):
    return char in '\t\n\v\f\r\x85\u2028\u2029' or unicodedata.category(char) == 'Zs'


def _fold(text):
    chunks, run = [], []
    for char in text:
        if _space(char):
            if run:
                chunks.append(''.join(run))
                run = []
        else:
            run.append(char)
    if run:
        chunks.append(''.join(run))
    return _lower(' '.join(chunks))


def _words(text):
    words, run = set(), []
    for char in _lower(text):
        category = unicodedata.category(char)
        if category.startswith('L') or category == 'Nd':
            run.append(char)
        elif run:
            words.add(''.join(run))
            run = []
    if run:
        words.add(''.join(run))
    return words


def _readable(item):
    content = item.get('content')
    return (item.get('kind') in _KINDS and isinstance(content, str)
            and not any(unicodedata.category(c) in ('Cs', 'Cc') and c not in '\n\r\t' for c in content))


def _list(value, name):
    if not isinstance(value, list):
        raise ValueError(name + ' must be a list')
    return value


def _labels(value, name):
    values = _list(value, name)
    if any(not isinstance(v, str) or not v for v in values) or len(set(values)) != len(values):
        raise ValueError(name + ' must contain distinct nonempty strings')
    return values


def _score(card):
    return [len(card['matched_question_terms']), -len(card['familiar_substring_matches']), card['distinct_excerpt_words']]


def _card(card, items, terms, familiar):
    if not isinstance(card, dict):
        raise ValueError('card must be an object')
    ref, source = card['reference'], card['source']
    if not isinstance(ref, dict) or not isinstance(source, dict):
        raise ValueError('card source and reference must be objects')
    if card.get('origin') != 'UNINTERPRETED_EXCERPT':
        raise ValueError('card origin is not an uninterpreted excerpt')
    if type(ref['start_line']) is not int or type(ref['end_line']) is not int:
        raise ValueError('card line numbers must be integers')
    item = items.get(METRICS.key(card))
    if item is None or not _readable(item):
        raise ValueError('card source is absent or unreadable')
    excerpt = ref['excerpt']
    if not isinstance(excerpt, str) or not excerpt.strip():
        raise ValueError('card excerpt is empty')
    words = _words(excerpt)
    if card['matched_question_terms'] != [term for term in terms if term in words]:
        raise ValueError('card literal question matches are incorrect')
    if card['familiar_substring_matches'] != [label for label in familiar if _lower(label) in _fold(excerpt)]:
        raise ValueError('card familiar substring matches are incorrect')
    richness = sum(len(word) >= 3 for word in words)
    if type(card['distinct_excerpt_words']) is not int or card['distinct_excerpt_words'] != richness:
        raise ValueError('card distinct word count is incorrect')


def _without_experimental(card):
    return {key: value for key, value in card.items() if key not in ('id', 'method')}


def _analyze(request, target, baseline, instrumented):
    if not all(isinstance(value, dict) for value in (request, target, baseline, instrumented)):
        raise ValueError('inputs must be objects')
    if not isinstance(request['question'], str):
        raise ValueError('question must be a string')
    maximum = request.get('max_passages', 8)
    if type(maximum) is not int or not 0 <= maximum <= 8:
        raise ValueError('max_passages must be between zero and eight')
    maximum = maximum or 8
    terms = _labels(baseline['question_terms'], 'question_terms')
    familiar = _labels(baseline['familiar_approaches'], 'familiar_approaches')
    if instrumented['question_terms'] != terms or instrumented['familiar_approaches'] != familiar:
        raise ValueError('baseline and instrumentation terms or familiarity diverge')
    items = METRICS.OLD.source_items(request)
    identity = tuple(target[field] for field in ('repository', 'commit', 'path'))
    if any(not isinstance(value, str) or not value for value in identity):
        raise ValueError('target identity must be nonempty strings')
    item = items.get(identity)
    if item is None or not _readable(item):
        raise ValueError('target source is absent or unreadable')
    digest = hashlib.sha256(item['content'].encode('utf-8')).hexdigest()
    declared_hash = item.get('content_hash')
    if not isinstance(declared_hash, str) or declared_hash.removeprefix('sha256:') != digest:
        raise ValueError('target source content hash does not match its complete content')
    start, end = target['start_line'], target['end_line']
    if type(start) is not int or type(end) is not int:
        raise ValueError('target line numbers must be integers')
    lines = METRICS.OLD.lines(item['content'])
    if not 1 <= start <= end <= min(1024, len(lines)) or end - start + 1 > 16:
        raise ValueError('target exceeds line bounds')
    excerpt = '\n'.join(lines[start-1:end])
    if not excerpt.strip() or len(excerpt.encode('utf-8')) > 2048:
        raise ValueError('target is empty or exceeds byte bounds')
    probe = dict(source=dict(repository=identity[0], commit=identity[1]), kind=item['kind'],
                 reference=dict(path=identity[2], start_line=start, end_line=end, excerpt=excerpt,
                                content_hash='sha256:' + digest))
    if METRICS.OLD.measure(request, [target], dict(cards=[probe]), units=[])['invalid_card_indices']:
        raise ValueError('target integrity failed')
    baseline_cards = _list(baseline['cards'], 'baseline cards')
    if len(baseline_cards) > maximum:
        raise ValueError('baseline exceeds passage cap')
    for field in ('all_cards', 'local_cards', 'global_order', 'cards'):
        for card in _list(instrumented[field], field):
            _card(card, items, terms, familiar)
    for card in baseline_cards:
        _card(card, items, terms, familiar)
    if METRICS.OLD.measure(request, [target], baseline, units=[])['invalid_card_indices']:
        raise ValueError('baseline integrity failed')
    METRICS.measure_arm(request, [target], instrumented, units=[])
    if ([_without_experimental(c) for c in baseline_cards]
            != [_without_experimental(c) for c in instrumented['cards']]):
        raise ValueError('final baseline and instrumentation cards diverge')
    candidates = sorted((card for card in instrumented['all_cards'] if METRICS.same_file(card, target)),
                        key=lambda c: (c['reference']['start_line'], c['reference']['end_line']))
    spans = [(card['reference']['start_line'], card['reference']['end_line']) for card in candidates]
    if len(set(spans)) != len(spans):
        raise ValueError('target-file candidate spans are repeated')
    winners = [card for card in instrumented['local_cards'] if METRICS.same_file(card, target)]
    winner = max(candidates, key=_score) if candidates else None
    if len(winners) != (1 if winner is not None else 0):
        raise ValueError('target file must have exactly one local winner when candidates exist')
    if winner is not None and _without_experimental(winners[0]) != _without_experimental(winner):
        raise ValueError('target-file local winner is incorrect')
    local = []
    for card in candidates:
        score = _score(card)
        reason = 'winner'
        if card is not winner:
            reason = next((name for index, name in enumerate(('matched_terms', 'familiarity', 'distinct_words'))
                           if score[index] != _score(winner)[index]), 'canonical_tie')
        local.append(dict(span=METRICS.interval(card), score=score,
                          matched_terms=copy.deepcopy(card['matched_question_terms']),
                          familiar_matches=copy.deepcopy(card['familiar_substring_matches']),
                          contains_target=METRICS.contains(card, target), is_local_winner=card is winner,
                          comparison_to_winner=reason))
    trace = METRICS.trace_target(request, target, instrumented)
    # Keep the historical trace shape, correcting its Python lowercase richness
    # only where Go's simple Unicode rune mappings differ.
    for entry in trace['containing_candidates']:
        entry['score'] = _score(next(card for card in candidates if METRICS.interval(card) == entry['span']))
    if winner is not None:
        trace['local_winner']['score'] = _score(winner)
    return copy.deepcopy(dict(question=request['question'], question_terms=terms, familiar_approaches=familiar,
                              target=target, trace=trace, local_candidates=local, final_cards=baseline_cards))


def analyze(request, target, baseline, instrumented):
    """Verify recorded evidence and explain selection without I/O or mutation.

    Productive admission and global ordering belong to the real bridge.
    """
    try:
        return _analyze(request, target, baseline, instrumented)
    except (KeyError, TypeError, IndexError, AttributeError, UnicodeError, OverflowError) as error:
        raise ValueError('invalid trace contract: ' + str(error)) from error
