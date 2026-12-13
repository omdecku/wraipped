"""Synthetic, dependency-free pricing checks. No discovery, network, or logs."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from signal_price import PRICE_AS_OF, SignalPrice, validate_estimate

NOW = datetime(2026, 12, 12, tzinfo=timezone.utc)
HUMANS = {('claude', 'synthetic'): [NOW], ('claude', 'mirror'): [NOW]}


def usage(fresh=1_000, five=400, hour=100, reads=5_000, out=200):
    return {'input_tokens': fresh, 'output_tokens': out,
            'cache_read_input_tokens': reads, 'cache_creation_input_tokens': five + hour,
            'cache_creation': {'ephemeral_5m_input_tokens': five,
                               'ephemeral_1h_input_tokens': hour}}


def feed(price, mid, use, model='claude-opus-5-5', sid='synthetic', t=NOW, **row_fields):
    price.feed('claude', sid, t, {'type': 'assistant', 'message': {
        'id': mid, 'role': 'assistant', 'model': model, 'usage': use,
        'content': ['synthetic message should not be retained'],
    }, **row_fields})


def check(value):
    return validate_estimate(value)['agents']['claude']


class SignalPriceTests(unittest.TestCase):
    def test_exact_five_rate_calculation_dedup_and_api_snapshot(self):
        price = SignalPrice(2026)
        feed(price, 'one', usage(out=100))
        feed(price, 'one', usage(out=200))
        feed(price, 'one', usage(out=200), sid='mirror')
        actual = price.result(HUMANS)
        self.assertEqual(actual['as_of'], PRICE_AS_OF)
        self.assertEqual(check(actual), {
            'status': 'priced', 'priced': 1, 'excluded': 0,
            'models': {'claude-opus-5-5': {'usd_micros': 11_800, 'records': 1}},
        })

    def test_haiku_threshold_includes_all_input_buckets_and_rounds_once(self):
        price = SignalPrice(2026)
        for id, data in [('threshold', usage(99_998, 1, 0, 1, 1)),
                         ('long', usage(99_998, 1, 1, 1, 1))]:
            feed(price, id, data, model='claude-haiku-5-5')
        model = check(price.result(HUMANS))['models']['claude-haiku-5-5']
        self.assertEqual(model, {'usd_micros': 60_004, 'records': 2})

    def test_explicit_zero_writes_needs_no_breakdown(self):
        price = SignalPrice(2026)
        u = usage(five=0, hour=0)
        del u['cache_creation']
        feed(price, 'no-writes', u)
        self.assertEqual(check(price.result(HUMANS))['models']['claude-opus-5-5']['usd_micros'], 9_000)

    def test_rejects_missing_ttl_inconsistent_writes_and_unknown_or_retired_models(self):
        price = SignalPrice(2026)
        u = usage()
        del u['cache_creation']
        feed(price, 'missing-ttl', u)
        feed(price, 'mismatched-sum', {**usage(), 'cache_creation_input_tokens': 1000})
        feed(price, 'missing-cache-read', {k: v for k, v in usage().items() if k != 'cache_read_input_tokens'})
        feed(price, 'negative', {**usage(), 'output_tokens': -1})
        feed(price, 'boolean', {**usage(), 'output_tokens': True})
        feed(price, 'malformed-model', usage(), ['should not be hashed'])
        feed(price, 'retired', usage(), 'claude-sonnet-4-5-20250929')
        feed(price, 'pretend', usage(), 'C:\\private\\secret-model')
        self.assertEqual(check(price.result(HUMANS)), {
            'status': 'unpriceable', 'priced': 0, 'excluded': 8, 'models': {},
        })
        self.assertNotIn('secret-model', json.dumps(price.result(HUMANS)))

    def test_nonstandard_explicit_mode_and_conflicting_mirrors_are_excluded(self):
        price = SignalPrice(2026)
        feed(price, 'conflict', usage(), model='claude-sonnet-4-6')
        feed(price, 'conflict', usage(), sid='mirror')
        feed(price, 'conflict2', usage(fresh=1000))
        feed(price, 'conflict2', usage(fresh=1001))
        feed(price, 'region', usage(), inference_geo='us')
        feed(price, 'fast', {**usage(), 'speed': 'fast'})
        feed(price, 'complex', {**usage(), 'iterations': [{}, {}]})
        self.assertEqual(check(price.result(HUMANS))['excluded'], 5)

    def test_unsupported_and_not_observed_do_not_imply_zero_spend(self):
        price = SignalPrice(2026)
        feed(price, 'orphan', usage(), sid='no-human')
        feed(price, 'other-year', usage(), t=NOW.replace(year=2025))
        feed(price, 'subagent', usage(), isSidechain=True)
        feed(price, 'meta', usage(), isMeta=True)
        feed(price, 'compact', usage(), isCompactSummary=True)
        feed(price, 'no-usage', None)
        for src in ('codex', 'antigravity'):
            price.feed(src, 'synthetic', NOW, {'type': 'assistant', 'message': {
                'id': 'not-really-claude', 'model': 'claude-opus-5-5', 'usage': usage(),
            }})
        actual = price.result(HUMANS)
        self.assertEqual(check(actual)['status'], 'not_observed')
        for src in ('codex', 'antigravity'):
            self.assertEqual(actual['agents'][src], {'status': 'not_supported'})

    def test_validates_exact_schema_totals_and_pricing_model_allowlist(self):
        price = SignalPrice(2026)
        feed(price, 'ok', usage())
        original = price.result(HUMANS)
        mutations = (
            lambda v, a: v.update(as_of='private timestamp'),
            lambda v, a: v.update(version=True),
            lambda v, a: v['agents'].update(codex={'status': 'priced'}),
            lambda v, a: a.update(priced=True),
            lambda v, a: a.update(priced=2),
            lambda v, a: a.update(status='not_observed'),
            lambda v, a: a['models'].update(private={'usd_micros': 1, 'records': 1}),
            lambda v, a: a['models']['claude-opus-5-5'].update(usd_micros=-1),
            lambda v, a: a['models']['claude-opus-5-5'].update(usd_micros=2**52),
            lambda v, a: a['models']['claude-opus-5-5'].update(path='private'),
        )
        for alter in mutations:
            value = copy.deepcopy(original)
            alter(value, value['agents']['claude'])
            with self.assertRaisesRegex(ValueError, 'estimate scope or aggregates'):
                validate_estimate(value)
