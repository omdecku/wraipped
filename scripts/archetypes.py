"""Crest: a closed vocabulary of original roles, keyed only by earned evidence.

Neither legacy class axes nor rank fields enter the artwork. The historic collector
still verifies its own schema; projection never changes or re-seals that snapshot.
"""
from html import escape as E
from base64 import b64encode
from pathlib import Path

# Key, simultaneous requirements, EN/RU name and the private legend.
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
# Template IDs only. No private strings, URLs or photos. The same choice drives
# the English redraw in all three ratios and the source credit in Markdown.
ECHO_ORDER=('buttons','puppet','drake','fine','charlie','harold','signal_spin')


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
    return ('Архетип выбирается по первому совпадению набора открытых значков. Редкость описывает рисунок этой коллекции, а не место среди людей. Из 22 значков: 0–5 — оригинальная, 6–11 — редкая, 12–17 — эпическая, 18–22 — легендарная. Закрыто означает, что подтверждения нет.'
            if ru else 'The first matching set of earned badges selects an archetype. Print rarity describes this collection, not a population ranking. Of 22 badges: 0–5 original, 6–11 rare, 12–17 epic, 18–22 legendary. Locked means unverified.')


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
METAL = {'keycap':'workbench', 'cursor':'conductor', 'helix':'translator', 'bolt':'voltage'}
KINETIC = frozenset({'nautilus','swarm','ring','ligature','shuttle','iris','folio'})
APPROVED_SHAPES = KINETIC.union(METAL)


def resolve_shape(key, choice=None):
    """No paths, text matching, or public data. Missing/invalid choices retain legacy art."""
    if type(key) is not str or key not in NAMES:
        raise ValueError('Unbound SIGNAL role')
    return choice if type(choice) is str and choice in APPROVED_SHAPES else SHAPES[key]


def _plate(key, ink, *, shape=None):
    """Only trusted, transparent 960 px depth prints, no story-provided paths."""
    if key not in NAMES or ink not in {tier[0] for tier in TIERS}:
        raise ValueError('Unbound SIGNAL plate')
    shape=resolve_shape(key,shape)
    stem=METAL.get(shape,shape)
    path = Path(__file__).resolve().parents[1] / 'assets' / 'emblems' / f'{stem}-{ink}.webp'
    raw = path.read_bytes()
    if (raw[:4] != b'RIFF' or raw[8:16] != b'WEBPVP8X'
            or int.from_bytes(raw[4:8], 'little') != len(raw)-8
            or not raw[20] & 16
            or any(int.from_bytes(raw[i:i+3], 'little') != 959 for i in (24,27))):
        raise ValueError('Invalid SIGNAL plate: ' + path.name)
    return 'data:image/webp;base64,' + b64encode(raw).decode('ascii')


def crest_art(codes, ru, native=True, *, shape=None):
    key,_,_,tier=portrait(codes,native)
    return _bound_crest(key,tier[0],ru,shape=shape)


def _bound_crest(key,ink,ru,*,shape=None):
    """Draw an already-verified role/ink pair without reclassifying the subject."""
    shape=resolve_shape(key,shape)
    uri=_plate(key,ink,shape=shape)
    tier=next(t for t in TIERS if t[0]==ink)
    animated=shape in KINETIC
    live=' data-kinetic' if animated else ''
    motion=(f'<canvas class="crest-motion" data-motion="{shape}" width="960" height="960"></canvas>'
            if animated else '')
    count=1+TIERS.index(tier)
    # This one physical print is also the source of every Studio canvas.
    # Flares sit outside the object so the geometry never encodes rank.
    flares=[]
    for j,(x,y) in enumerate(((454,115),(65,300),(390,390),(115,77))[:count]):
        flares.append(f'<path class="crest-flare" transform="translate({x} {y}) scale({1-.16*j:.2f})" d="M0 -36Q0 0 36 0Q0 0 0 36Q0 0 -36 0Q0 0 0 -36"/>')
    label=tier[2 if ru else 1]
    return (f'<figure class="signal-visual crest" data-role="{key}" data-rarity="{ink}">'
            f'<span class="crest-dial" aria-hidden="true" data-shape="{shape}"{live}>'
            f'<img class="crest-object" data-form="{key}" alt="" width="960" height="960" src="{uri}">{motion}'
            '<svg class="crest-glints" viewBox="0 0 520 452">'+''.join(flares)+'</svg></span>'
            f'<figcaption class="crest-mark"><span aria-hidden="true">{"✦"*count}</span>{E(label)}</figcaption></figure>')
