"""Crest: a closed vocabulary of original roles, keyed only by earned evidence.

Neither legacy class axes nor rank fields enter the artwork. The historic collector
still verifies its own schema; projection never changes or re-seals that snapshot.
"""
from html import escape as E
from base64 import b64encode
from pathlib import Path

# Stats-only and legacy fallback: key, simultaneous requirements, names and legend.
ROLES = (
    ('conductor', ('triple-stack','quick-relay','autopilot'),
     ('Agent Final Boss','Босс автопилота'),
     ('Three agents in rotation, fast handoffs, and a 100+ tool solo with your hands off the wheel.',
      'Три агента в деле, переключения за минуты и соло на сто с лишним вызовов без твоей руки на руле.')),
    ('marathon', ('month-streak','night-shift'),
     ('No-Sleep Shipper','Ночной вайбкодер'),
     ('A full month without a miss — plus plenty of "just one more fix" after midnight.',
      'Месяц подряд без пропусков — и регулярно ещё «пять минуточек» после полуночи.')),
    ('foundry', ('autopilot','subagent-army'),
     ('Subagent CEO','CEO субагентов'),
     ('Why type it yourself when a squad of subagents can run a hundred tool calls in one go.',
      'Сам не пишешь, когда можно раздать задачи субагентам и смотреть на сто вызовов подряд.')),
    ('switchboard', ('triple-stack',),
     ('Triple-Stack Enjoyer','Амбассадор трёх окон'),
     ('All three agents in regular rotation — nobody gets a monopoly on your codebase.',
      'Все три агента в постоянной ротации — никому не доверяешь монополию на код.')),
    ('workbench', ('toolsmith','bash-main'),
     ('Terminal Goblin','Терминальный гуру'),
     ('Over a thousand tool calls, and the shell is still carrying the whole run.',
      'Тысяча с лишним вызовов инструментов, и консоль уверенно тащит всю катку.')),
    ('metronome', ('week-streak',),
     ('Locked-In Daily','На ежедневном гринде'),
     ('At least seven straight days without breaking the flow.',
      'Как минимум неделю подряд каждый день начинался или заканчивался в чате с агентом.')),
    ('translator', ('bilingual',),
     ('Two-Keyboard Menace','Амбидекстр раскладок'),
     ('Switching scripts mid-thought — your keyboard layout key earned a vacation.',
      'Русский и английский вперемешку — Alt+Shift в этом году точно заслужил отпуск.')),
    ('relay', ('cross-agent',),
     ('Model Hopper','Прыгун по агентам'),
     ('When one agent stalls, the task is already running in another.',
      'Один агент затупил — через минуту задача уже едет во втором.')),
    # Extend only the old catch-all; existing specific matches keep priority.
    ('automator', ('automator',),
     ('Clockwork Operator','Диспетчер по расписанию'),
     ('Three scheduled routines on one agent. Someone remembered the recurring jobs.',
      'У одного агента нашлись как минимум три расписания. Кажется, кто-то всё-таки научился делегировать рутину.')),
    ('archivist', ('skill-collector',),
     ('Skill Curator','Коллекционер скиллов'),
     ('Ten different skills on one agent. Picking the right one is a skill, too.',
      'У одного агента в ходу уже десять разных скиллов. Выбрать нужный — отдельный скилл.')),
    ('voltage', ('line-machine',),
     ('Diff Dynamo','Молния в диффах'),
     ('Ten thousand added lines in the edit log. That scroll bar had a year.',
      'В правках набралось десять тысяч добавленных строк. У колёсика мыши был тяжёлый год.')),
    ('spark', (), ('Fresh Respawn','Только разогрелся'),
     ('The warm-up is done. Now the real run starts.', 'Первые сессии уже зашли — дальше будет только громче.')),
)
TIERS = (
    ('original','Original','Оригинальная'),
    ('rare','Rare','Редкая'),
    ('epic','Epic','Эпическая'),
    ('legendary','Legendary','Легендарная'),
)
NAMES={r[0]:r[2] for r in ROLES}
# Editorial vocabulary: public EN title -> (RU title, base family, approved
# motif ID). Only these constants may select a model, never a path from
# the story, private wording, or a guessed match based on badge count.
CURATED = {
    'Pixel Nitpicker': ('Охотник за пикселями', 'cursor', 'pixel_nitpicker'),
    'Trust, Then Verify': ('Проверь ещё раз', 'cursor', 'trust_verify'),
    'One-Word Commander': ('Командир одного слова', 'keycap', 'one_word'),
    'Terminal Native': ('Житель терминала', 'keycap', 'terminal_native'),
    'One More Fix': ('Ещё один фикс', 'bolt', 'one_more'),
    'Ship-First Sprinter': ('Сначала в прод', 'bolt', 'ship_first'),
    'Midnight Shipper': ('Ночной билдер', 'nautilus', 'midnight'),
    'Rabbit-Hole Diver': ('В кроличью нору', 'nautilus', 'rabbit_hole'),
    'Agent Orchestrator': ('Дирижёр агентов', 'swarm', 'orchestrator'),
    'Hands-Off Autopilot': ('Руки с руля', 'swarm', 'autopilot'),
    'Model Hopper': ('Прыгун по моделям', 'shuttle', 'model_hopper'),
    'Context Jumper': ('Скакун по проектам', 'shuttle', 'context_jumper'),
    'Structure Purist': ('Архитектор чистоты', 'ligature', 'structure'),
    'Glue-Code Alchemist': ('Алхимик интеграций', 'ligature', 'glue_code'),
    'Daily Grinder': ('Ежедневный ритм', 'ring', 'daily'),
    'Weekend Builder': ('Билдер выходного дня', 'ring', 'weekend'),
    'Bug Detective': ('Дебаг-детектив', 'iris', 'detective'),
    'Routine Automator': ('Убийца рутины', 'iris', 'automate'),
    'Diff Machine': ('Машина диффов', 'folio', 'diff_machine'),
    'Spec-First Thinker': ('Сначала план', 'folio', 'spec_first'),
    'Bilingual Hacker': ('Двуязычный хакер', 'helix', 'bilingual'),
    'Clean-Slate Rewriter': ('Любитель с нуля', 'helix', 'clean_slate'),
    'Skill Collector': ('Коллекционер скиллов', 'gauntlet', 'gauntlet'),
    'Endless Polisher': ('Мастер полировки', 'gauntlet', 'polisher'),
}

# Only these twelve stencils are editorial choices. The old synthetic washer
# remains reachable solely via the validated demo chapter, never user input.
LEGACY_ECHOES = ('buttons', 'puppet', 'drake', 'fine', 'charlie', 'harold')
ECHO_ORDER = LEGACY_ECHOES + ('signal_spin',)
ECHO_IDS = frozenset(LEGACY_ECHOES + (
    'dont_touch', 'three_am', 'refactor', 'new_chat', 'automate', 'mystery_fix',
))


def reviewed_echo(value):
    if type(value) is not str or value not in ECHO_IDS:
        raise ValueError('share.echo must be one approved comic ID from references/ARCHETYPES.md')
    return value


def portrait(codes, native=True):
    ids=set(codes)
    key,_,names,legend=next(r for r in ROLES if set(r[1])<=ids)
    # An incomplete legacy index is not interchangeable with 22 native tests.
    tier=min(3,len(ids)//6) if native else 0
    return key, names, legend, TIERS[tier]


def edition(codes, native=True):
    key, names, _, tier=portrait(codes,native)
    return dict(class_id=key, class_name=names[0], rarity=tier[0])


def validate_projected(value):
    if (type(value) is not dict or not {'class_id','class_name','rarity'} <= set(value)
            or set(value) - {'class_id','class_name','rarity','archetype'}
            or type(value['class_id']) is not str or value['class_id'] not in NAMES
            or value['class_name']!=NAMES[value['class_id']][0]
            or value['rarity'] not in {t[0] for t in TIERS}):
        raise ValueError('Class artwork must use bound public marks only')
    if 'archetype' in value:
        custom=value['archetype']
        if type(custom) is not str or not 2<=len(custom.strip())<=42:
            raise ValueError('Custom public archetype must be a short reviewed title (2-42 chars)')
    return dict(value)


def pick_echo(scenes):
    # Renderer supplies only matched, built-in template keys in reading order.
    return next((k for k in ECHO_ORDER if k in scenes), None)


def notes(ru):
    return ('В персональной истории архетип отражает главную привычку. Без авторского выбора он определяется по открытым значкам. Редкость описывает рисунок этой коллекции, а не место среди людей. Из 22 значков: 0–5 — оригинальная, 6–11 — редкая, 12–17 — эпическая, 18–22 — легендарная. Закрыто означает, что подтверждения нет.'
            if ru else 'The personal archetype captures a recurring habit. Without an editorial choice the badge rules supply a fallback. Print rarity describes this collection, not a population ranking. Of 22 badges: 0–5 original, 6–11 rare, 12–17 epic, 18–22 legendary. Locked means unverified.')


def describe(codes, ru, native=True):
    key,names,legend,tier=portrait(codes,native)
    req=next(r[1] for r in ROLES if r[0]==key)
    return names[ru],tier[2 if ru else 1],legend[ru],req


def apply_copy(card, codes, ru, native=True):
    name, rarity, text, _=describe(codes,ru,native)
    label='Твой архетип' if ru else 'Your archetype'
    generic={'','твой класс','your class','твой архетип','your archetype'}
    custom_title=str(card.get('title') or '').strip()
    custom_body=str(card.get('body') or '').strip()
    if custom_title and custom_title.casefold() not in generic and custom_body:
        card.update(title=custom_title, body=custom_body, kicker=label, rubric=label)
    else:
        card.update(title=name, body=text, kicker=label, rubric=label)
    # Do not keep a historic progression panel under a new front.
    card.pop('detail',None)


# Legacy defaults ONLY. A new author selects an approved crest_shape after
# deciding on a personal archetype; any earned role may use any approved form.
SHAPES = {
    'conductor': 'swarm',       # routing several agents on autopilot
    'marathon': 'nautilus',     # accreting a run, late into the night
    'foundry': 'swarm',         # coordinated delegation to subagents
    'switchboard': 'ligature',  # several workflows interleaved
    'workbench': 'keycap',      # shell / tools
    'metronome': 'ring',        # returning day after day
    'translator': 'helix',      # two alphabets
    'relay': 'shuttle',         # handoff between agents
    'automator': 'iris',        # repeating scheduled cycle
    'archivist': 'folio',       # turning through a collection of skills
    'voltage': 'bolt',          # sustained line production
    'spark': 'cursor',          # first click, a new start
}
# The four existing metal masters keep their historical asset filenames.
METAL = {'keycap':'workbench', 'cursor':'conductor', 'helix':'translator', 'bolt':'voltage', 'gauntlet':'gauntlet'}
KINETIC = frozenset({'nautilus','swarm','ring','ligature','shuttle','iris','folio'})
APPROVED_SHAPES = KINETIC.union(METAL)


def resolve_shape(key, choice=None):
    """No paths, text matching, or public data. Missing/invalid choices retain legacy art."""
    if type(key) is not str or key not in NAMES:
        raise ValueError('Unbound SIGNAL role')
    return choice if type(choice) is str and choice in APPROVED_SHAPES else SHAPES[key]


# The author-facing family remains stable for all existing story JSON.
# A motif resolves to a specific silhouette, NOT a rarity-specific colorway.
# Twelve luminous mechanisms and twelve solid opal-metal miniatures. Names
# on the right are fixed local model IDs, never paths supplied by a story.
WIRE = {
    'rabbit_hole': 'nautilus', 'orchestrator': 'swarm', 'autopilot': 'gyro',
    'model_hopper': 'shuttle', 'context_jumper': 'shift', 'structure': 'cube',
    'glue_code': 'ligature', 'daily': 'ring', 'automate': 'iris',
    'diff_machine': 'ridge', 'spec_first': 'folio', 'polisher': 'bloom',
}
SOLID = {
    'pixel_nitpicker': 'conductor', 'trust_verify': 'trust_verify',
    'one_word': 'one_word', 'terminal_native': 'workbench', 'one_more': 'one_more',
    'ship_first': 'voltage', 'midnight': 'midnight', 'weekend': 'weekend',
    'detective': 'detective', 'bilingual': 'translator', 'clean_slate': 'clean_slate',
    'gauntlet': 'gauntlet',
}
EMBLEMS = Path(__file__).resolve().parents[1] / 'assets' / 'emblems'


def _visual(shape, archetype):
    """Return a trusted (model ID, kinetic) pair. No tier enters art selection."""
    if archetype is None:
        return METAL.get(shape, shape), shape in KINETIC
    if type(archetype) is not str or archetype not in CURATED or CURATED[archetype][1] != shape:
        raise ValueError('Unbound archetype model')
    motif = CURATED[archetype][2]
    return (WIRE[motif], True) if motif in WIRE else (SOLID[motif], False)


def _plate(key, ink, *, shape=None, archetype=None):
    """Original 960 px artwork shared by all four card stocks, even in old JSON."""
    if key not in NAMES or ink not in {tier[0] for tier in TIERS}:
        raise ValueError('Unbound SIGNAL plate')
    model, wire = _visual(resolve_shape(key, shape), archetype)
    # The first metal gallery used this exact rose/opal finish. Pin the master
    # once rather than copying the same file or deriving its name from rarity.
    path = EMBLEMS / ('opal/' + model + '.webp' if wire else model + '-epic.webp')
    raw = path.read_bytes()
    if (raw[:4] != b'RIFF' or raw[8:16] != b'WEBPVP8X'
            or int.from_bytes(raw[4:8], 'little') != len(raw)-8
            or not raw[20] & 16
            or any(int.from_bytes(raw[i:i+3], 'little') != 959 for i in (24,27))):
        raise ValueError('Invalid SIGNAL plate: ' + path.name)
    return 'data:image/webp;base64,' + b64encode(raw).decode('ascii')


def crest_art(codes, ru, native=True, *, shape=None, archetype=None):
    key,_,_,tier=portrait(codes,native)
    return _bound_crest(key,tier[0],ru,shape=shape,archetype=archetype)


def _bound_crest(key,ink,ru,*,shape=None,archetype=None):
    """Draw an already-verified role/ink pair without reclassifying the subject."""
    shape=resolve_shape(key,shape)
    uri=_plate(key,ink,shape=shape,archetype=archetype)
    tier=next(t for t in TIERS if t[0]==ink)
    model, animated = _visual(shape, archetype)
    live = ' data-kinetic' if animated else ''
    if archetype is not None:
        live += f' data-motif="{CURATED[archetype][2]}"'
    motion=(f'<canvas class="crest-motion" data-motion="{model}" width="960" height="960"></canvas>'
            if animated else '')
    count=1+TIERS.index(tier)
    # This one physical print is also the source of every Studio canvas.
    # Flares sit outside the object so the geometry never encodes rank.
    flares=[]
    for j,(x,y) in enumerate(((474,104),(48,304),(418,398),(92,68))[:count]):
        flares.append(f'<path class="crest-flare" transform="translate({x} {y}) scale({1-.16*j:.2f})" d="M0 -36Q0 0 36 0Q0 0 0 36Q0 0 -36 0Q0 0 0 -36"/>')
    label=tier[2 if ru else 1]
    return (f'<figure class="signal-visual crest" data-role="{key}" data-rarity="{ink}">'
            f'<span class="crest-dial" aria-hidden="true" data-shape="{shape}"{live}>'
            f'<img class="crest-object" data-form="{key}" alt="" width="960" height="960" src="{uri}">{motion}'
            '<svg class="crest-glints" viewBox="0 0 520 452">'+''.join(flares)+'</svg></span>'
            f'<figcaption class="crest-mark"><span aria-hidden="true">{"✦"*count}</span>{E(label)}</figcaption></figure>')


def studio_catalog(ink):
    """Fixed public menu; wires are drawn locally, only metal needs a thumbnail."""
    if ink not in {tier[0] for tier in TIERS}:
        return [], {}
    items, shapes = [], {}
    for en, (ru, shape, motif) in CURATED.items():
        model, wire = _visual(shape, en)
        items.append(dict(en=en, ru=ru, shape=shape, art=model, wire=wire))
        if not wire:
            raw = (EMBLEMS / 'studio' / 'opal' / (model + '.webp')).read_bytes()
            shapes[model] = 'data:image/webp;base64,' + b64encode(raw).decode('ascii')
    return items, shapes


ARCHETYPE_STICKER_KEYS = {
    'Pixel Nitpicker': ('images', 'rework_cues', 'follow_ups', 'prompts_per_session'),
    'Trust, Then Verify': ('interrupts', 'rework_cues', 'follow_ups', 'tools_per_prompt'),
    'One-Word Commander': ('one_word', 'avg_words', 'prompts_per_session', 'follow_ups'),
    'Terminal Native': ('bash_calls', 'total_tools', 'tools_per_prompt', 'wild_tools'),
    'One More Fix': ('follow_ups', 'rework_cues', 'longest_session', 'interrupts'),
    'Ship-First Sprinter': ('new_files', 'busiest_day_sessions', 'lines_added', 'busiest_day_prompts'),
    'Midnight Shipper': ('night_prompts', 'peak_hour', 'streak', 'busiest_day_prompts'),
    'Rabbit-Hole Diver': ('longest_session', 'compactions', 'prompts_per_session', 'wild_tools'),
    'Agent Orchestrator': ('subagents', 'sources_count', 'quick_switches', 'total_tools'),
    'Hands-Off Autopilot': ('autopilot', 'wild_tools', 'tools_per_prompt', 'total_tools'),
    'Model Hopper': ('models_count', 'quick_switches', 'sources_count', 'sessions_per_day'),
    'Context Jumper': ('workspaces', 'busiest_day_sessions', 'sessions_per_day', 'quick_switches'),
    'Structure Purist': ('lines_removed', 'lines_added', 'new_files', 'compactions'),
    'Glue-Code Alchemist': ('sources_count', 'new_files', 'total_tools', 'workspaces'),
    'Daily Grinder': ('streak', 'active_pct', 'sessions_per_day', 'busiest_day_prompts'),
    'Weekend Builder': ('weekend_prompts', 'weekend_share', 'streak', 'busiest_day_prompts'),
    'Bug Detective': ('longest_session', 'interrupts', 'tools_per_prompt', 'rework_cues'),
    'Routine Automator': ('scheduled_count', 'skill_runs', 'tools_per_prompt', 'total_tools'),
    'Diff Machine': ('lines_added', 'lines_removed', 'new_files', 'total_tools'),
    'Spec-First Thinker': ('longest_prompt', 'plans', 'avg_words', 'total_words'),
    'Bilingual Hacker': ('total_words', 'avg_words', 'follow_ups', 'longest_prompt'),
    'Clean-Slate Rewriter': ('rework_cues', 'lines_removed', 'new_files', 'interrupts'),
    'Skill Collector': ('skills_count', 'skill_runs', 'badges_earned', 'total_tools'),
    'Endless Polisher': ('follow_ups', 'rework_cues', 'prompts_per_session', 'interrupts'),
}
STICKER_FALLBACK = ('wild_tools', 'streak', 'tools_per_prompt', 'follow_ups', 'busiest_day_prompts', 'peak_hour')


def archetype_stickers(measured, year):
    """Build safe, numeric-only sticker sets (2-3 EN items) per curated archetype."""
    if not isinstance(measured, dict):
        return {}
    from datetime import date, timedelta
    sm = measured.get('share_metrics') or {}
    sig = measured.get('signal') or {}
    rpg = sig.get('rpg') or {}
    agents = rpg.get('agents') or {}
    atlas = measured.get('atlas') or {}
    hours = sig.get('hours') if isinstance(sig.get('hours'), list) and len(sig.get('hours')) == 24 else []
    days = sig.get('days') if isinstance(sig.get('days'), list) else []

    def pos_int(v):
        return v if type(v) is int and v > 0 else 0

    def agent_sum(field):
        return sum(pos_int(a.get(field)) for a in agents.values() if isinstance(a, dict))

    def agent_max(field):
        return max((pos_int(a.get(field)) for a in agents.values() if isinstance(a, dict)), default=0)

    def agent_keys(field):
        keys = set()
        for a in agents.values():
            if isinstance(a, dict) and isinstance(a.get(field), dict):
                keys.update(a[field].keys())
        return len(keys)

    prompts = pos_int(sm.get('prompts'))
    sessions = pos_int(sm.get('sessions'))
    active_days = pos_int(sm.get('active_days')) or sum(1 for d in days if type(d) is int and d > 0)
    days_in_year = 366 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 365

    pool = {}
    if prompts > sessions > 0:
        pool['follow_ups'] = f'{prompts - sessions:,} follow-up messages'
        pool['prompts_per_session'] = f'{prompts / sessions:.1f} prompts / session'
    if sessions > 0 and active_days > 0:
        pool['sessions_per_day'] = f'{sessions / active_days:.1f} sessions / active day'
    streak = pos_int((rpg.get('progress') or {}).get('streak')) or pos_int(sm.get('streak_days'))
    if streak >= 3:
        pool['streak'] = f'{streak} days in a row'
    if active_days >= 10:
        pct = round(100 * active_days / days_in_year)
        if pct >= 1:
            pool['active_pct'] = f'{pct}% of {year}'
    if hours and sum(hours) > 0:
        nights = sum(hours[:5])
        if nights >= 5:
            pool['night_prompts'] = f'{nights:,} prompts after midnight'
        pool['peak_hour'] = f'Peak hour: {hours.index(max(hours)):02}:00'
    if days and len(days) == days_in_year:
        start = date(year, 1, 1)
        wknd = sum(d for i, d in enumerate(days) if type(d) is int and d > 0 and (start + timedelta(days=i)).weekday() >= 5)
        tot_d = sum(d for d in days if type(d) is int and d > 0)
        if wknd >= 10:
            pool['weekend_prompts'] = f'{wknd:,} weekend prompts'
            if tot_d > 0 and round(100 * wknd / tot_d) >= 10:
                pool['weekend_share'] = f'{round(100 * wknd / tot_d)}% on weekends'

    one_word = pos_int(sm.get('one_word_prompts'))
    if one_word >= 5:
        pool['one_word'] = f'{one_word:,} one-word prompts'
    avg_w = sm.get('average_prompt_words')
    if isinstance(avg_w, (int, float)) and avg_w >= 1:
        pool['avg_words'] = f'{avg_w:.1f} words / prompt'
    longest_w = pos_int(sm.get('longest_prompt_words'))
    if longest_w >= 80:
        pool['longest_prompt'] = f'{longest_w:,} words max prompt'
    total_w = pos_int(sm.get('total_prompt_words'))
    if total_w >= 1000:
        pool['total_words'] = f'{total_w:,} prompt words'
    longest_s = pos_int(sm.get('longest_session_prompts'))
    if longest_s >= 15:
        pool['longest_session'] = f'{longest_s:,} prompts in one session'
    rework = pos_int(sm.get('rework_cue_prompts'))
    if rework >= 3:
        pool['rework_cues'] = f'{rework:,} rewrite cues'
    busiest_p = pos_int(sm.get('busiest_day_prompts'))
    if busiest_p >= 20:
        pool['busiest_day_prompts'] = f'{busiest_p:,} prompts on peak day'
    daily = rpg.get('daily') if isinstance(rpg.get('daily'), list) else []
    busiest_s = max((x[0] for x in daily if isinstance(x, list) and x and type(x[0]) is int), default=0)
    if busiest_s >= 5:
        pool['busiest_day_sessions'] = f'{busiest_s} sessions on peak day'
    switches = pos_int(sm.get('quick_source_switches')) or pos_int((sig.get('basis') or {}).get('quick_family_switches'))
    if switches >= 3:
        pool['quick_switches'] = f'{switches:,} quick agent switches'
    sources = pos_int(sm.get('sources_count'))
    if sources >= 2:
        pool['sources_count'] = f'{sources} agents in rotation'

    total_tools = agent_sum('tools')
    if total_tools >= 50:
        pool['total_tools'] = f'{total_tools:,} tool calls'
    if total_tools >= 2 * prompts > 0:
        pool['tools_per_prompt'] = f'{total_tools / prompts:.1f} tool calls / prompt'
    wild = agent_max('wild_tools')
    if wild >= 50:
        pool['wild_tools'] = f'{wild:,} calls in one session'
    autopilot = agent_max('autopilot')
    if autopilot >= 20:
        pool['autopilot'] = f'{autopilot:,} calls on autopilot'
    bash = agent_sum('bash') or sum(
        pos_int((a.get('categories') or {}).get('Shell')) for a in agents.values() if isinstance(a, dict)
    )
    if bash >= 20:
        pool['bash_calls'] = f'{bash:,} shell commands'
    subagents = agent_sum('subagents')
    if subagents >= 5:
        pool['subagents'] = f'{subagents:,} subagent runs'
    interrupts = agent_sum('interrupts')
    if interrupts >= 5:
        pool['interrupts'] = f'{interrupts:,} stopped turns'
    compactions = agent_sum('compactions')
    if compactions >= 3:
        pool['compactions'] = f'{compactions:,} context compactions'
    plans = agent_sum('plans')
    if plans >= 3:
        pool['plans'] = f'{plans:,} plan-mode sessions'
    models_n = agent_keys('models')
    if models_n >= 2:
        pool['models_count'] = f'{models_n} models used'
    skills_n = max(agent_max('skills'), agent_keys('skills'))
    if skills_n >= 2:
        pool['skills_count'] = f'{skills_n} skills used'
    sk_atlas = atlas.get('skills') or {}
    skill_runs = max(agent_sum('skill_runs'), pos_int(sk_atlas.get('confirmed')) + pos_int(sk_atlas.get('soft')))
    if skill_runs >= 5:
        pool['skill_runs'] = f'{skill_runs:,} skill runs'
    sched_n = max(agent_sum('scheduled'), agent_keys('scheduled'))
    if sched_n >= 1:
        pool['scheduled_count'] = f'{sched_n} scheduled routines'
    code = atlas.get('code') or {}
    added = pos_int(code.get('added')) or agent_sum('added')
    removed = pos_int(code.get('removed')) or agent_sum('removed')
    if added >= 100:
        pool['lines_added'] = f'{added:,} lines added'
    if removed >= 100:
        pool['lines_removed'] = f'{removed:,} lines removed'
    new_files = agent_sum('new_files')
    if new_files >= 5:
        pool['new_files'] = f'{new_files:,} new files created'
    workspaces = pos_int(sm.get('claude_working_directories')) + pos_int(sm.get('codex_working_directories'))
    if workspaces >= 3:
        pool['workspaces'] = f'{workspaces} workspaces'
    images = agent_sum('images')
    if images >= 5:
        pool['images'] = f'{images:,} images shared'
    badges = sig.get('badge_ids') if isinstance(sig.get('badge_ids'), list) else []
    if badges:
        pool['badges_earned'] = f'{len(badges)}/22 badges earned'

    if not pool:
        return {}
    result = {}
    for arch, preferred in ARCHETYPE_STICKER_KEYS.items():
        picks = []
        for k in preferred + STICKER_FALLBACK:
            val = pool.get(k)
            if val and val not in picks:
                picks.append(val)
                if len(picks) == 3:
                    break
        if picks:
            result[arch] = picks
    return result
