"""Private SIGNAL aggregates of exactly the canonical UTC-year prompt cohort."""
from collections import Counter, defaultdict
import json
from math import floor, fsum, isqrt, log2
import calendar
import datetime as dt
import re
try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # Python before 3.9 still supports legacy collection and fixed offsets.
    ZoneInfo = None

from stats_snapshot import FIELD, checksum

UTC = dt.timezone.utc
_MAX_SWITCH_GAP = dt.timedelta(minutes=15)
FAMILIES = ('claude', 'codex', 'antigravity')
FAMILY_ALIASES = {
    'claude': 'claude', 'claude-code': 'claude',
    'codex': 'codex',
    'antigravity': 'antigravity', 'antigravity-cli': 'antigravity', 'antigravity-ide': 'antigravity',
}
_OFFSET = re.compile(r'([+-])([01][0-9]|2[0-3]):([0-5][0-9])\Z')
_REGION = re.compile(
    r'(?:Africa|America|Antarctica|Arctic|Asia|Atlantic|Australia|Brazil|Canada|'
    r'Chile|Etc|Europe|Indian|Mexico|Pacific|US)(?:/[A-Za-z0-9_+-]{1,32}){1,3}\Z'
)


def valid_zone_name(name):
    """Check the persisted label without depending on the rendering host's tzdb."""
    return isinstance(name, str) and (
        name == 'UTC' or _OFFSET.fullmatch(name) is not None or _REGION.fullmatch(name) is not None
    )


def resolve_timezone(name):
    """Explicit named zone with historical rules, or explicit fixed offset (no DST)."""
    if not valid_zone_name(name):
        raise ValueError('Choose UTC, a fixed offset like +05:00, or a region/name IANA zone')
    if name == 'UTC':
        return 'UTC', UTC
    fixed = _OFFSET.fullmatch(name)
    if fixed:
        sign, hh, mm = fixed.groups()
        minutes = (int(hh) * 60 + int(mm)) * (-1 if sign == '-' else 1)
        return 'UTC' if not minutes else name, dt.timezone(dt.timedelta(minutes=minutes))
    error = (
        f'IANA zone {name!r} is unavailable in this Python environment. '
        'Use an available region/name zone, UTC, or choose an explicit fixed offset '
        '(for example +05:00; fixed offsets do not model DST).'
    )
    if ZoneInfo is None:
        raise ValueError(error)
    try:
        return name, ZoneInfo(name)
    except ZoneInfoNotFoundError as e:
        raise ValueError(error) from e


def _labels(hours, basis):
    """A 2×2 editorial classification and observable, source-specific badges."""
    n = sum(hours)
    totals, dates = basis['family_turns'], basis['family_days']
    established = sum(totals[f] >= 10 and dates[f] >= 3 for f in FAMILIES)
    class_id = None
    if n >= 20 and basis['active_local_days'] >= 5 and 5 * sum(totals.values()) >= 4 * n:
        night = 5 * (sum(hours[22:]) + sum(hours[:6])) >= 2 * n
        class_id = ('night-' if night else 'steady-') + ('relay' if established >= 2 else 'station')
    badges = []
    if established >= 2:
        badges.append('cross-agent')
    if established == 3:
        badges.append('triple-stack')
    if basis['quick_family_switches'] >= 5:
        badges.append('quick-relay')
    return class_id, badges


class SignalMetrics:
    """Only receives user timestamps and source IDs from the existing counting branch."""

    def __init__(self, year, timezone_spec):
        if type(year) is not int or not 2 <= year <= 9998:
            raise ValueError('Signal time-zone view supports UTC cohort years 2 to 9998')
        self.year = year
        self.time_zone, self.zone = timezone_spec
        self.hours = [0] * 24
        self.days = [0] * (366 if calendar.isleap(year) else 365)
        self.first_day = dt.date(year, 1, 1)
        self.spill = {'before': 0, 'after': 0}
        self.family_turns = Counter()
        self.family_days = {f: set() for f in FAMILIES}
        self.groups = {}
        # Keys are private, in-memory join handles. Never serialize them.
        self.sessions = defaultdict(list)
        self.native_prompts = defaultdict(list)

    def add(self, source, stamp, sid=None, native=False):
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError('Signal needs an aware timestamp')
        stamp = stamp.astimezone(UTC)
        if stamp.year != self.year:
            raise ValueError('Signal user turn does not belong to the canonical UTC-year cohort')
        if sid is not None:
            self.sessions[source, sid].append(stamp)
            if native:
                self.native_prompts[source, sid].append(stamp)
        local = stamp.astimezone(self.zone)
        day = local.date()
        self.hours[local.hour] += 1
        day_index = (day - self.first_day).days
        if day_index < 0:
            self.spill['before'] += 1
        elif day_index >= len(self.days):
            self.spill['after'] += 1
        else:
            self.days[day_index] += 1

        family = FAMILY_ALIASES.get(source)
        if family:
            self.family_turns[family] += 1
            self.family_days[family].add(day)
        # UTC groups ensure fall-back clock repeats are separate instants.
        # Unknown families and mixed-family ties break the sequence.
        if stamp not in self.groups:
            self.groups[stamp] = family
        elif self.groups[stamp] != family:
            self.groups[stamp] = None

    def result(self, native=None, stats=None):
        switches = 0
        previous = None
        for stamp, family in sorted(self.groups.items()):
            if family is None:
                previous = None
                continue
            if previous and family != previous[1] and stamp - previous[0] <= _MAX_SWITCH_GAP:
                switches += 1
            previous = stamp, family
        basis = {
            'active_local_days': sum(n > 0 for n in self.days) + sum(n > 0 for n in self.spill.values()),
            'family_turns': {f: self.family_turns[f] for f in FAMILIES},
            'family_days': {f: len(self.family_days[f]) for f in FAMILIES},
            'quick_family_switches': switches,
        }
        class_id, badge_ids = _labels(self.hours, basis)
        signal = {
            'version': 1, 'time_zone': self.time_zone,
            'hours': list(self.hours), 'days': list(self.days), 'spill': dict(self.spill),
            'class_id': class_id, 'badge_ids': badge_ids, 'basis': basis,
        }
        # Preserve the previous local-time contract on normalized-only exports.
        if self.native_prompts and native is not None:
            signal['version'] = 2
            views = signal['rpg'] = _observe(self, native)
            signal['class_id'], signal['badge_ids'], views['progress'] = _derive(signal, stats)
        return signal


def verified_signal(stats):
    """Return checksum-bound private aggregates, or None for a legacy snapshot.

    This consistency marker is not a signature. It never authorizes publishing
    the private clock, daily heatmap, or any of the underlying collector data.
    """
    if 'signal' not in stats:
        return None
    if stats.get(FIELD) != checksum(stats):
        raise ValueError('Signal requires the original unmodified stats.json collector checksum')
    s = stats['signal']

    def require(ok):
        if not ok:
            raise ValueError('Signal aggregates do not match the canonical collector snapshot')

    def count(value):
        return type(value) is int and value >= 0

    def fixed_keys(obj, fields):
        return type(obj) is dict and obj.keys() == set(fields)

    year, n = stats.get('year'), stats.get('user_turns')
    require(type(year) is int and 2 <= year <= 9998 and count(n))
    require(type(s) is dict and type(s.get('version')) is int and s['version'] in (1, 2))
    fields = ('version', 'time_zone', 'hours', 'days', 'spill', 'class_id', 'badge_ids', 'basis')
    require(fixed_keys(s, fields + (('rpg',) if s['version'] == 2 else ())))
    require(valid_zone_name(s['time_zone']))
    for counts, length in ((s['hours'], 24), (s['days'], 366 if calendar.isleap(year) else 365)):
        require(type(counts) is list and len(counts) == length and all(map(count, counts)))
    spill = s['spill']
    require(fixed_keys(spill, ('before', 'after')) and all(map(count, spill.values())))
    require(sum(s['hours']) == n == sum(s['days']) + sum(spill.values()))
    days = sum(x > 0 for x in s['days']) + sum(x > 0 for x in spill.values())
    basis = s['basis']
    require(fixed_keys(basis, ('active_local_days', 'family_turns', 'family_days', 'quick_family_switches')))
    require(count(basis['active_local_days']) and basis['active_local_days'] == days)
    sources = stats.get('sources_user_turns')
    require(type(sources) is dict and all(map(count, sources.values())) and sum(sources.values()) == n)
    totals = Counter()
    for source, value in sources.items():
        family = FAMILY_ALIASES.get(source)
        if family:
            totals[family] += value
    family_turns, family_days = basis['family_turns'], basis['family_days']
    require(fixed_keys(family_turns, FAMILIES) and fixed_keys(family_days, FAMILIES))
    for f in FAMILIES:
        require(count(family_turns[f]) and family_turns[f] == totals[f])
        require(count(family_days[f]) and int(totals[f] > 0) <= family_days[f] <= min(days, totals[f]))
    switches = basis['quick_family_switches']
    require(count(switches) and switches <= max(0, sum(totals.values()) - 1))
    require(not switches or sum(totals[f] > 0 for f in FAMILIES) >= 2)
    if s['version'] == 1:
        require((s['class_id'], s['badge_ids']) == _labels(s['hours'], basis))
    else:
        _verify_rpg(s, stats, require, fixed_keys)
    return s


# v2 is additive: only explicit --timezone runs with native foreground prompts.
# Session and tool IDs never cross the boundary into the output snapshot.
def _observe(signal, native):
    agents, daily_tools, session_tools = native.result(signal.native_prompts, signal.zone)
    by_day, by_family = defaultdict(dict), Counter()
    for (src, sid), stamps in signal.sessions.items():
        family = FAMILY_ALIASES.get(src, 'other')
        if (src, sid) in signal.native_prompts:
            by_family[src] += 1
        for stamp in stamps:
            local = stamp.astimezone(signal.zone)
            day = local.date()
            if day.year != signal.year:
                continue
            group = by_day[day]
            item = group.setdefault((src, sid), {
                'time': local.strftime('%H:%M'), 'source': family, 'prompts': 0,
                'tools': session_tools.get((src, sid, day)), '_start': stamp,
            })
            item['prompts'] += 1
            if stamp < item['_start']:
                item['_start'], item['time'] = stamp, local.strftime('%H:%M')

    daily = []
    for j in range(len(signal.days)):
        day = signal.first_day + dt.timedelta(days=j)
        # Missing telemetry stays null. No unobserved bonus is granted.
        daily.append([len(by_day.get(day, {})), daily_tools.get(day)])
    i = _busy_index(daily, signal.days)
    timeline = []
    if i is not None:
        candidates = by_day[signal.first_day + dt.timedelta(days=i)].values()
        busiest = sorted(candidates, key=lambda x: (-(x['tools'] or 0), -x['prompts'], x['_start'], x['source']))[:4]
        for item in sorted(busiest, key=lambda x: (x['_start'], x['source'])):
            timeline.append({k: v for k, v in item.items() if k != '_start'})
    return {'agents': agents, 'daily': daily,
            'native_sessions': {f: by_family[f] for f in FAMILIES},
            'native_turns': {f: sum(len(v) for (src, _), v in signal.native_prompts.items() if src == f)
                             for f in FAMILIES},
            'busiest': {'index': i, 'timeline': timeline},
            'estimate': native.price.result(signal.native_prompts)}


def _busy_index(daily, days):
    return max((i for i, d in enumerate(days) if d),
               key=lambda i: (daily[i][0], days[i], daily[i][1] or 0), default=None)


def streaks(days):
    """First maximal streak, and longest interior run of unobserved dates."""
    run = best = gap = 0
    prev = start = break_start = None
    for i, marked in enumerate(days):
        if not marked:
            run = 0
            continue
        run += 1
        if run > best:
            best, start = run, i - run + 1
        if prev is not None and i - prev - 1 > gap:
            gap, break_start = i - prev - 1, prev + 1
        prev = i
    return dict(streak=best, streak_start=start, longest_break=gap, break_start=break_start)


def day_xp(sessions, tools):
    return min(300, 40 + 20 * log2(1 + sessions) + 5 * log2(1 + (tools or 0))) if sessions else 0


def level_for(xp):
    level = isqrt(xp // 50) + 1
    tiers = ((35, 'Legend', 'LEGENDARY', 5), (20, 'Operator', 'EPIC', 4),
             (10, 'Power User', 'RARE', 3), (5, 'Regular', 'UNCOMMON', 2),
             (1, 'Newcomer', 'COMMON', 1))
    _, title, rarity, stars = next(entry for entry in tiers if level >= entry[0])
    return dict(level=level, xp=xp, prev_xp=50 * (level - 1)**2,
                next_xp=50 * level**2, title=title, rarity=rarity, stars=stars)


def modifier(streak, longest_ms, weekend, n, switches):
    for eligible, name in ((streak >= 14, 'Streak Keeper'), (longest_ms >= 14_400_000, 'Marathoner'),
                           (n >= 10 and 5 * weekend >= 2 * n, 'Weekend Warrior'),
                           (switches >= 5, 'Agency Hopper')):
        if eligible:
            return name
    return None


def combined(agents, field):
    counts = Counter()
    for a in agents.values():
        counts.update(a.get(field, {}))
    return counts


def _input_bound(stats, family):
    # Provider-local, never summed across incompatible bucket definitions.
    fields = {'claude': ('fresh_input', 'cache_read'), 'codex': ('input_including_cache',),
              'antigravity': ('reported_input',)}
    counters = stats.get('coding_metrics', {}).get('usage_by_source', {}).get(family, {})
    values = [counters.get(k, 0) for k in fields[family]]
    return sum(values) if all(type(v) is int and v >= 0 for v in values) else 0


def _derive(s, stats):
    """Everything affecting the level or a public sticker is recomputed on load."""
    views, hours, days, basis = s['rpg'], s['hours'], s['days'], s['basis']
    agents, n = views['agents'], sum(hours)
    def total(field):
        return sum(a.get(field, 0) for a in agents.values())
    def peak(field):
        return max(a.get(field, 0) for a in agents.values())

    # Don't label a missing native tool stream as hands-on.
    observed_n = sum(views['native_turns'][f] for f in FAMILIES if agents[f].get('tools'))
    class_id = None
    if n >= 20 and basis['active_local_days'] >= 5 and 5 * observed_n >= 4 * n:
        night = 2 * sum(hours[20:] + hours[:6]) > n
        delegated = total('tools') >= 4 * n or (total('subagents') >= 10 and total('subagents') * 10 >= n)
        class_id = (('night-architect' if delegated else 'night-tinkerer') if night
                    else ('day-commander' if delegated else 'day-pair'))

    runs, months, weekend = streaks(days), set(), 0
    first = dt.date(stats['year'], 1, 1)
    for i, turns in enumerate(days):
        if turns:
            day = first + dt.timedelta(days=i)
            months.add(day.month)
            if day.weekday() >= 5:
                weekend += turns
    lang = stats.get('language_mix', {})
    categories = combined(agents, 'categories')
    bash = total('bash')
    categories['Shell'] -= bash  # literal Bash, not an alias for PowerShell or other shells
    codes = [
        ('three-am', hours[3] > 0),
        ('night-shift', sum(hours[:5]) >= 10),
        ('early-bird', sum(hours[5:8]) >= 10),
        ('week-streak', runs['streak'] >= 7),
        ('month-streak', runs['streak'] >= 30),
        ('all-year', len(months) == 12),
        ('terminal-native', combined(agents, 'surfaces')['Terminal'] >= 20),
        ('toolsmith', total('tools') >= 1_000),
        ('bash-main', bash > max(categories.values(), default=0)),
        ('model-hopper', len(combined(agents, 'models')) >= 3),
        ('autopilot', peak('autopilot') >= 100),
        ('subagent-army', total('subagents') >= 10),
        ('line-machine', total('added') >= 10_000),
        ('deep-thinker', total('think_ms') >= 36_000_000),
        ('billion-club', any(views['native_sessions'][f] and
                             1_000_000_000 <= agents[f].get('observed_input', 0) <= _input_bound(stats, f)
                             for f in FAMILIES)),
        ('everywhere', len(combined(agents, 'surfaces')) >= 3),
        ('skill-collector', peak('skills') >= 10),
        ('automator', peak('scheduled') >= 3),
        ('bilingual', min(lang.get('ru', 0), lang.get('en', 0)) >= 5),
    ]
    badges = [code for code, earned in codes if earned] + _labels(hours, basis)[1]
    daily = floor(fsum(day_xp(*row) for row in views['daily']) + .5)
    progress = level_for(daily + runs['streak'] * 20 + len(badges) * 100)
    progress.update(runs, base_xp=daily, modifier=modifier(
        runs['streak'], peak('longest_session_ms'), weekend, sum(days), basis['quick_family_switches']))
    return class_id, badges, progress


def _verify_rpg(s, stats, require, fixed_keys):
    from signal_native import CATEGORIES, COMMANDS, EFFORTS, SURFACES, valid_model_id
    from signal_price import validate_estimate

    def count(value):
        return type(value) is int and 0 <= value < 2**53

    def positive(value):
        return count(value) and value > 0

    r = s['rpg']
    require(fixed_keys(r, ('agents', 'daily', 'busiest', 'progress', 'estimate', 'native_sessions', 'native_turns')))
    validate_estimate(r['estimate'])
    for k in ('agents', 'native_sessions', 'native_turns'):
        require(fixed_keys(r[k], FAMILIES))
    require(count(stats.get('sessions_with_user_turns')))
    lang = stats.get('language_mix')
    require(type(lang) is dict and lang.keys() <= {'ru', 'en', 'mixed', 'other'} and
            all(map(count, lang.values())) and sum(lang.values()) == stats['user_turns'])
    maps = {'commands': COMMANDS, 'categories': CATEGORIES,
            'effort': EFFORTS, 'surfaces': SURFACES}
    numbers = set(('tools bash autopilot subagents interrupts compactions plans work_ms '
                   'longest_turn_ms think_ms added removed new_files images skills skill_runs '
                   'plugins scheduled wild_tools wild_ms longest_session_ms observed_input').split())
    agents = r['agents']
    for f, a in agents.items():
        nt, ns = r['native_turns'][f], r['native_sessions'][f]
        require(count(nt) and count(ns) and bool(nt) == bool(ns) and ns <= nt <= s['basis']['family_turns'][f])
        require(type(a) is dict and a.keys() <= numbers.union(maps, ('models',)) and (not a or ns))
        for key, value in a.items():
            if key == 'models':
                require(type(value) is dict and value and all(valid_model_id(k) for k in value) and all(map(positive, value.values())))
            elif key in maps:
                require(type(value) is dict and value and value.keys() <= maps[key] and all(map(positive, value.values())))
            else:
                require(positive(value))
        n = a.get('tools', 0)
        cat = a.get('categories', {})
        require(a.get('observed_input', 0) <= _input_bound(stats, f))
        require(n == sum(cat.values()) and a.get('bash', 0) <= cat.get('Shell', 0))
        require(a.get('autopilot', 0) <= a.get('wild_tools', 0) <= n)
        require(n <= stats['coding_metrics']['events_by_source'].get(f, {}).get('tool_calls', 0))
        require(not a.get('commands') or cat.get('Shell'))
        require(a.get('plugins', 0) <= a.get('skills', 0) <= a.get('skill_runs', 0) <=
                sum(cat.get(k, 0) for k in ('Skill', 'Read', 'Shell')))
        require(a.get('plans', 0) <= ns and all(v <= ns for v in a.get('surfaces', {}).values()))
        require(a.get('scheduled', 0) <= n)
        require(max(a.get('longest_turn_ms', 0), a.get('wild_ms', 0)) <=
                a.get('longest_session_ms', 0) <= a.get('work_ms', 0))
        if f != 'claude':
            require(not {'think_ms', 'plugins', 'scheduled'}.intersection(a))
        if f == 'antigravity':
            require(not {'interrupts', 'compactions', 'plans', 'effort'}.intersection(a))
    require(0 < sum(r['native_sessions'].values()) <= stats['sessions_with_user_turns'])
    days, daily = s['days'], r['daily']
    require(type(daily) is list and len(daily) == len(days))
    for j, pair in enumerate(daily):
        require(type(pair) is list and len(pair) == 2 and count(pair[0]) and
                bool(pair[0]) == bool(days[j]) and pair[0] <= min(days[j], stats['sessions_with_user_turns']))
        require(pair[1] is None or positive(pair[1]))
    # Calls near a year boundary may land outside the local-year calendar.
    require(sum(o[1] or 0 for o in daily) <= sum(a.get('tools', 0) for a in agents.values()))
    busy = r['busiest']
    require(fixed_keys(busy, ('index', 'timeline')))
    i = _busy_index(daily, days)
    require(busy['index'] is None if i is None else count(busy['index']) and busy['index'] == i)
    rows = busy['timeline']
    require(type(rows) is list and len(rows) == (min(4, daily[i][0]) if i is not None else 0))
    for row in rows:
        require(fixed_keys(row, ('source', 'time', 'tools', 'prompts')))
        require(isinstance(row['time'], str) and re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', row['time']))
        require(row['source'] in FAMILIES + ('other',) and positive(row['prompts']))
        require(row['tools'] is None or (positive(row['tools']) and row['source'] in FAMILIES and
                                        row['tools'] <= agents[row['source']].get('tools', 0)))
    if rows:
        require(sum(o['prompts'] for o in rows) <= days[i])
        require(sum(o['tools'] or 0 for o in rows) <= (daily[i][1] or 0))
    expected = _derive(s, stats)
    actual = (s['class_id'], s['badge_ids'], r['progress'])
    # JSON comparison rejects bool masquerading as integer in a resealed RPG object.
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True))
