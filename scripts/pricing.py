"""Offline token-only valuation from unambiguous Claude API-shaped observations.

Counterfactual first-party global Standard list price on PRICE_AS_OF, not a
historical bill, actual subscription spend, quota use, tools/taxes or an
estimate for the unobserved part of the archive. No API/network calls.
"""
from collections import Counter, defaultdict
from datetime import timezone
from hashlib import sha256

PRICE_SOURCE = 'https://platform.claude.com/docs/en/about-claude/pricing'
PRICE_AS_OF = '2026-12-13'
# Anthropic's official pricing/caching and model lifecycle were checked on the date above.
# Values in milli-USD per million tokens, ordered fresh / 5m / 1h / read / output.
# Equivalently, each value is a number of nano-USD per token.
RATES = {
    'claude-fable-5-2':        (8000, 10000, 16000, 200, 40000),
    'claude-mythos-5-2':       (8000, 10000, 16000, 200, 40000),
    'claude-fable-5-1':       (10000, 12500, 20000, 250, 50000),
    'claude-mythos-5-1':      (10000, 12500, 20000, 250, 50000),
    'claude-fable-5':         (10000, 12500, 20000,1000, 50000),
    'claude-mythos-5':        (10000, 12500, 20000,1000, 50000),
    'claude-opus-5-5':         (4000,  5000,  8000, 200, 20000),
    'claude-sonnet-5-5':       (2000,  2500,  4000, 100, 10000),
    'claude-opus-5':           (5000,  6250, 10000, 500, 25000),
    'claude-opus-4-8':         (5000,  6250, 10000, 500, 25000),
    'claude-opus-4-7':         (5000,  6250, 10000, 500, 25000),
    'claude-opus-4-6':         (5000,  6250, 10000, 500, 25000),
    'claude-sonnet-5':         (2000,  2500,  4000, 200, 10000),
    'claude-sonnet-4-6':       (3000,  3750,  6000, 300, 15000),
    'claude-opus-4-5-20251101':(5000,  6250, 10000, 500, 25000),
    'claude-haiku-4-5-20251001':(1000, 1250,  2000, 100,  5000),
    'claude-haiku-5-5':        ( 100,   125,   200,  10,   500),
}
_ALIASES = {'claude-opus-4-5': 'claude-opus-4-5-20251101',
            'claude-haiku-4-5': 'claude-haiku-4-5-20251001'}
_HAIKU_LONG = (500, 625, 1000, 50, 2500)
_CACHE_KEYS = {'ephemeral_5m_input_tokens', 'ephemeral_1h_input_tokens'}
_BASE_KEYS = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')
_AGENTS = {'claude', 'codex', 'antigravity'}
_MAX_INTEGER = 2**53 - 1
# No supported observation can exceed these generous schema bounds. They are
# not an assumed context limit used in valuation. Haiku's rate band is below.
_BUCKET_LIMIT = 10_000_000


def count(value):
    return type(value) is int and 0 <= value <= _MAX_INTEGER


def buckets(usage):
    """Require explicit counters. A zero total is proof that both write buckets are zero."""
    fields = [usage.get(k) for k in _BASE_KEYS]
    if not all(count(n) and n <= _BUCKET_LIMIT for n in fields):
        return None
    fresh, writes, reads, output = fields
    split = usage.get('cache_creation')
    if split is None and writes == 0:
        five = hour = 0
    elif isinstance(split, dict) and set(split) == _CACHE_KEYS:
        five, hour = split['ephemeral_5m_input_tokens'], split['ephemeral_1h_input_tokens']
        if not (count(five) and count(hour) and five + hour == writes):
            return None
    else:
        return None
    return fresh, five, hour, reads, output


def _observation(message, use, row):
    model = message.get('model')
    if not isinstance(model, str):
        return None
    model = _ALIASES.get(model, model)
    if model not in RATES:
        return None
    # Mode/geography fields may be absent from an old transcript; this is a
    # standard-price *reference valuation*. Skip any contrary explicit marker.
    for obj in (row, message, use):
        for field, expected in (('speed', 'standard'), ('inference_geo', 'global'),
                                ('service_tier', 'standard')):
            if obj.get(field) not in (None, expected):
                return None
    # Unknown semantics of an aggregate spanning several billing iterations:
    # in particular cannot determine a per-iteration prompt length tier.
    iterations = use.get('iterations')
    if iterations is not None and (not isinstance(iterations, list) or len(iterations) > 1):
        return None
    vals = buckets(use)
    return (model, vals) if vals and any(vals) else None


class SignalPrice:
    """Track only pricing scalars and opaque IDs, not payloads or assistant content."""

    def __init__(self, year, *, allow_sidechain=False):
        self.year = year
        self.allow_sidechain = allow_sidechain
        self._by_session = defaultdict(dict)

    def feed(self, src, sid, stamp, row, _payload=None):
        skip_flags = ('isMeta', 'isCompactSummary') if self.allow_sidechain else ('isMeta', 'isSidechain', 'isCompactSummary')
        if (src != 'claude' or not stamp or stamp.tzinfo is None or
                stamp.astimezone(timezone.utc).year != self.year or
                row.get('type') != 'assistant' or any(row.get(k) for k in skip_flags)):
            return
        message = row.get('message')
        if not isinstance(message, dict) or message.get('role', 'assistant') != 'assistant':
            return
        mid, use = message.get('id'), message.get('usage')
        if not isinstance(mid, str) or not 1 <= len(mid) <= 256:
            return  # Can't count an undeduplicable row as a distinct observation.
        if not isinstance(use, dict) or not any(k in use for k in _BASE_KEYS):
            return
        key = sha256(mid.encode('utf-8', 'surrogatepass')).digest()
        observations = self._by_session[sid]
        v = _observation(message, use, row)
        observations[key] = _combine(observations[key], v) if key in observations else v

    def result(self, prompts):
        seen = {}
        # Only foreground sessions with canonical human prompts. Native IDs
        # can repeat in mirrored sessions; dedupe by provider message ID globally.
        for sid, observations in self._by_session.items():
            if not prompts.get(('claude', sid)):
                continue
            for key, v in observations.items():
                seen[key] = _combine(seen[key], v) if key in seen else v
        totals, observations = Counter(), Counter()
        excluded = 0
        for obs in seen.values():
            if obs is None:
                excluded += 1
                continue
            model, vals = obs
            rates = (_HAIKU_LONG if model == 'claude-haiku-5-5' and sum(vals[:4]) > 100_000
                     else RATES[model])
            totals[model] += sum(n*r for n, r in zip(vals, rates))
            observations[model] += 1
        models = {k: {'usd_micros': (totals[k] + 500)//1000, 'records': observations[k]}
                  for k in sorted(observations)}
        priced = sum(observations.values())
        return {'version': 1, 'as_of': PRICE_AS_OF, 'agents': {
            'claude': {'status': 'priced' if priced else 'unpriceable' if excluded else 'not_observed',
                       'priced': priced, 'excluded': excluded, 'models': models},
            # Native Codex cumulative counters do not establish all current
            # cache-write buckets per model call; Antigravity planner counters
            # do not establish cache semantics and billable output/think scope.
            'codex': {'status': 'not_supported'},
            'antigravity': {'status': 'not_supported'},
        }}


def _combine(a, b):
    # Repeated Claude content-block records can report cumulative output. Use
    # the highest observed output only if identity and all input buckets agree.
    if a is None or b is None or a[0] != b[0] or a[1][:-1] != b[1][:-1]:
        return None
    return max(a, b, key=lambda x:x[1][-1])


def validate_estimate(value):
    """Reject arbitrary model IDs and fields, even in a resealed malformed input."""
    def exact(obj, keys):
        return type(obj) is dict and obj.keys() == set(keys)
    def require(ok):
        if not ok:
            raise ValueError('Invalid SIGNAL API estimate scope or aggregates')
    require(exact(value, ('version', 'as_of', 'agents')))
    require(type(value['version']) is int and value['version'] == 1 and value['as_of'] == PRICE_AS_OF)
    agents = value['agents']
    require(exact(agents, _AGENTS))
    require(all(agents[k] == {'status': 'not_supported'} for k in ('codex', 'antigravity')))
    a = agents['claude']
    require(exact(a, ('status', 'priced', 'excluded', 'models')))
    require(count(a['priced']) and count(a['excluded']) and count(a['priced'] + a['excluded']))
    models = a['models']
    require(type(models) is dict and models.keys() <= RATES.keys())
    for model, line in models.items():
        require(exact(line, ('usd_micros', 'records')))
        require(count(line['records']) and line['records'] > 0 and count(line['usd_micros']))
        max_rate = sum(_HAIKU_LONG if model == 'claude-haiku-5-5' else RATES[model])
        require(line['usd_micros'] <= (_BUCKET_LIMIT * max_rate * line['records'] + 500)//1000)
    require(sum(line['records'] for line in models.values()) == a['priced'])
    expect = 'priced' if a['priced'] else 'unpriceable' if a['excluded'] else 'not_observed'
    require(a['status'] == expect)
    return value
