"""Crest: a closed vocabulary of original roles, keyed only by earned evidence.

Neither legacy class axes nor rank fields enter the artwork. The historic collector
still verifies its own schema; projection never changes or re-seals that snapshot.
"""
from html import escape as E
from math import cos, sin, pi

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


def crest_art(codes, ru, native=True):
    key,names,_,tier=portrait(codes,native)
    ring=next(i for i,v in enumerate(TIERS) if tier==v)
    seed=next(i for i,r in enumerate(ROLES) if r[0]==key)
    shapes=[]
    # Interleaved nested loops, a separate phase per role. One ink pass per orbit.
    for j in range(48):
        t=j*pi/24
        x=260+100*cos(t); y=230+83*sin(t)
        shapes.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{91+8*cos(3*t):.1f}" ry="43" transform="rotate({(j*(11.25+seed*3.75))%360:.2f} {x:.1f} {y:.1f})" style="--step:{j}"/>')
    for j in range(1+ring):
        x,y=((410,105),(120,313),(350,385),(95,99))[j]
        shapes.append(f'<path class="crest-flare" transform="translate({x} {y}) scale({1-.16*j:.2f})" d="M0 -46Q0 0 46 0Q0 0 0 46Q0 0 -46 0Q0 0 0 -46"/>')
    label=tier[2 if ru else 1]
    return (f'<figure class="signal-visual crest" data-role="{key}" data-rarity="{tier[0]}">'
            '<svg class="crest-dial" viewBox="0 0 520 452" aria-hidden="true">'
            '<defs><linearGradient id="pass-ink" x1="0%" y1="0%" x2="95%" y2="100%">'
            '<stop stop-color="var(--hot)"/><stop offset=".37" stop-color="var(--glint)"/>'
            '<stop offset=".68" stop-color="var(--accent)"/><stop offset="1" stop-color="var(--hot)"/>'
            '</linearGradient></defs>'+''.join(shapes)+'</svg>'
            f'<figcaption class="crest-mark"><span aria-hidden="true">{"✦"*(1+ring)}</span>{E(label)}</figcaption></figure>')
