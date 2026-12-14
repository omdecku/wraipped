"""Static, accessible SIGNAL RPG scenes and their matching Markdown records."""
from datetime import date, timedelta
from html import escape as E

from activity_metrics import FAMILIES, combined
import archetypes as crest
import metric_captions as av
from pricing import PRICE_SOURCE, PRICE_AS_OF


RPG_SCENES = ('busiest', 'terminal', 'autopilot', 'habits', 'waiting',
              'artifacts', 'price', 'toolkit', 'badges')
NAMES = {'claude': 'Claude Code', 'codex': 'Codex', 'antigravity': 'Antigravity', 'other': 'Other'}
CLASS_NAMES = {
    'day-pair': ('Pair Programmer', 'Парный программист'),
    'day-commander': ('Daylight Commander', 'Дневной командир'),
    'night-tinkerer': ('Midnight Tinkerer', 'Ночной мастер'),
    'night-architect': ('Night Shift Architect', 'Ночной архитектор'),
}
# Name / graphic monogram / earned condition. A lock means we have no proof yet.
BADGES = {
    'three-am': ('3AM', '03', 'A prompt between 03:00 and 03:59', 'Сообщение с 03:00 до 03:59'),
    'night-shift': ('Night Shift', '☾', '10 prompts from 00:00 to 04:59', '10 сообщений с 00:00 до 04:59'),
    'early-bird': ('Early Bird', '☀', '10 prompts from 05:00 to 07:59', '10 сообщений с 05:00 до 07:59'),
    'week-streak': ('Week Streak', '7', '7 consecutive days', '7 дней подряд'),
    'month-streak': ('Month Streak', '30', '30 consecutive days', '30 дней подряд'),
    'all-year': ('All Year', '12', 'All 12 months', 'Сообщения во всех 12 месяцах'),
    'terminal-native': ('Terminal Native', '>_', '20 terminal sessions', '20 сессий в терминале'),
    'toolsmith': ('Toolsmith', '1K', '1,000 tool calls', '1 000 вызовов инструментов'),
    'bash-main': ('Bash Main', '$', 'Bash beats each other tool group', 'Bash опередил каждую другую группу вызовов'),
    'model-hopper': ('Model Hopper', '×3', '3 recognized model IDs', '3 распознанные метки моделей'),
    'autopilot': ('Autopilot 100+', '100', '100 calls between two prompts', '100 вызовов между сообщениями'),
    'subagent-army': ('Subagent Army', '▲', '10 observed subagent launches', '10 событий запуска субагентов'),
    'line-machine': ('Line Machine', '10K', '10,000 added lines in edits', '10 000 добавлений строк в правках'),
    'deep-thinker': ('Deep Thinker', '10h', '10 hours from explicit thinking timers', '10 часов по явным таймерам рассуждения'),
    'billion-club': ('Billion Club', '1B', '1B input tokens in one source', '1 млрд входных токенов в одном источнике'),
    'everywhere': ('Everywhere', '◎', '3 observed surfaces', '3 среды запуска'),
    'skill-collector': ('Skill Collector', 'SK', '10 distinct skills in one agent', '10 разных навыков у одного агента'),
    'automator': ('Automator', '◷', '3 observed schedule IDs in one agent', '3 подтверждённых ID расписаний у одного агента'),
    'cross-agent': ('Cross-Agent', '↔', '2 agents, each with 10 prompts across 3 dates', '2 агента: у каждого 10 сообщений в 3 разные даты'),
    'triple-stack': ('Triple Stack', 'III', 'The same threshold for all 3 agents', 'По 10 сообщений в 3 разные даты у всех трёх агентов'),
    'quick-relay': ('Quick Relay', '↯', '5 switches within 15 minutes each', '5 смен агента за интервалы до 15 минут'),
    'bilingual': ('Bilingual Prompter', 'Aa', '5 RU and 5 EN prompts by script heuristic', 'По 5 сообщений на русском и английском по оценке языка'),
}
UNSUPPORTED = {'claude': set(), 'codex': {'think_ms', 'plugins', 'scheduled'},
               'antigravity': {'think_ms', 'plugins', 'scheduled', 'interrupts', 'compactions', 'plans', 'effort'}}


def available(scene, signal):
    if signal['version'] != 2:
        return False
    r = signal['rpg']
    if scene == 'badges':
        return True
    if scene == 'busiest':
        return bool(r['busiest']['timeline'])
    if scene == 'price':
        return bool(r['estimate']['agents']['claude']['priced'] or signal.get('_atlas',{}).get('receipt'))
    if scene == 'waiting':
        return bool(signal.get('_atlas',{}).get('activity',{}).get('union_ms'))
    if scene == 'terminal':
        # A usable Atlas tool total can stand alone, even without a single trusted shell label.
        return (bool(signal.get('_atlas') and sum(r['native_turns'].values())
                     and any(a.get('tools') for a in r['agents'].values()))
                or any(label != 'other' for label in combined(r['agents'], 'commands')))
    if scene == 'artifacts':
        return bool(signal.get('_atlas',{}).get('code',{}).get('changes'))
    if scene == 'toolkit':
        sk = signal.get('_atlas', {}).get('skills', {})
        return bool(sk.get('confirmed', 0) + sk.get('soft', 0))
    if scene == 'habits' and signal['basis']['quick_family_switches']:
        return True
    keys = {'autopilot': ('autopilot',),
            'habits': ('subagents', 'compactions', 'interrupts', 'plans')}[scene]
    return any(k in a for a in r['agents'].values() for k in keys)


def _number(value, ru):
    if value is None:
        return 'Нет данных' if ru else 'Not observed'
    return f'{value:,}'.replace(',', '\u202f' if ru else ',')


def _stamp(year, index, ru):
    day = date(year, 1, 1) + timedelta(days=index)
    month = ('янв фев мар апр май июн июл авг сен окт ноя дек'
             if ru else 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec').split()[day.month - 1]
    return f'{day.day} {month}' if ru else f'{month} {day.day}'


def _duration(value, ru):
    if not value:
        return _number(None, ru)
    minutes = value // 60_000
    if not minutes:
        if value < 1000:
            return '<1 с' if ru else '<1s'
        return f'{value // 1000} с' if ru else f'{value // 1000}s'
    h, m = divmod(minutes, 60)
    if not h:
        seconds = value // 1000 % 60
        return f'{m} мин {seconds:02} с' if ru else f'{m}m {seconds:02}s'
    return f'{h} ч {m:02} мин' if ru else f'{h}h {m:02}m'


def _money(micros):
    cents = (micros + 5_000) // 10_000
    return '$' + f'{cents//100:,}.{cents%100:02}' if micros >= 10_000 else '< $0.01'


def ranked(values, n=5):
    return sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def streak_note(scene, s, ru):
    if scene == 'rhythm':
        n = _number(sum(s['hours'][:5]), ru)
        return f'Сообщений с полуночи до пяти утра: {n}.' if ru else f'{n} prompts from midnight to 5 AM.'
    p = s['rpg']['progress']
    best, gap = p['streak'], p['longest_break']
    note = f'Дней подряд: {best}.' if ru else f'{best} days in a row.'
    if gap:
        note += f' Самый долгий пробел в записях: {gap} дн.' if ru else f' Longest gap with no records: {gap} days.'
    return note


def _agent_rows(s, ru):
    """Private appendix only. Omissions in source adapters are explicit, not zeros."""
    r, rows = s['rpg'], []
    captions = {
        'observed_input': ('reported input in matched sessions', 'вход в сессиях с сообщениями'),
        'tools': ('calls', 'вызовы'), 'autopilot': ('chain', 'цепочка'),
        'commands': ('commands', 'команды'), 'models': ('model IDs', 'метки моделей'),
        'subagents': ('launch cues', 'запуски'), 'interrupts': ('stops', 'остановки'),
        'compactions': ('compactions', 'сжатия'), 'plans': ('plan sessions', 'планирование'),
        'work_ms': ('timed gaps', 'интервалы'), 'longest_turn_ms': ('max turn', 'макс. ход'),
        'think_ms': ('thinking timer', 'таймер рассуждения'), 'effort': ('effort', 'усилие'),
        'added': ('added', 'добавлено'), 'removed': ('removed', 'удалено'),
        'new_files': ('file creations', 'создания файлов'), 'images': ('images', 'картинки'),
        'skills': ('skill IDs', 'навыки'), 'skill_runs': ('skill calls', 'вызовы навыков'),
        'plugins': ('plugin namespaces', 'пространства плагинов'),
        'scheduled': ('schedules', 'расписания'), 'surfaces': ('surfaces', 'среды'),
    }
    for f, a in r['agents'].items():
        seen, missing, unsupported = [], [], []
        for field, names in captions.items():
            label = names[ru]
            if field in UNSUPPORTED[f]:
                unsupported.append(label)
            elif field not in a:
                missing.append(label)
            else:
                value = a[field]
                if field.endswith('_ms'):
                    value = _duration(value, ru)
                elif isinstance(value, dict):
                    if field == 'commands':
                        value = _number(sum(value.values()), ru)
                    else:
                        value = ', '.join(f'{k} ×{v}' for k, v in ranked(value, 12))
                else:
                    value = _number(value, ru)
                seen.append(f'{label}: {value}')
        pricing = r['estimate']['agents'][f]
        if pricing['status'] == 'priced':
            seen.append(f'API: {pricing["priced"]}')
        elif pricing['status'] == 'not_supported':
            unsupported.append('API')
        else:
            missing.append('API')
        title = ('сессии' if ru else 'sessions') + ': ' + _number(r['native_sessions'][f] or None, ru)
        if missing:
            seen.append(('Нет наблюдений: ' if ru else 'Not observed: ') + ', '.join(missing))
        if unsupported:
            seen.append(('Не поддерживается: ' if ru else 'Not supported: ') + ', '.join(unsupported))
        rows.append(f'{NAMES[f]} · {title}. ' + '; '.join(seen) + '.')
    return rows


def coverage_notes(s, ru):
    intro = (
        'SIGNAL RPG. Серии и перерывы только по местным датам этого года с сообщениями. '
        'Одна сессия может участвовать в нескольких датах. В пиковый день показаны первые сообщения '
        'четырёх самых насыщенных сессий по вызовам, затем по числу сообщений. Быстрая смена источника '
        'за ≤15 минут не доказывает передачу задачи. Пустая ячейка не доказывает отдых.\n\n'
        'Класс требует не меньше 20 сообщений за пять или более местных дат и от 80% сообщений '
        'из нативных источников с вызовами. ' + crest.notes(True) + '\n\n' +
        'Вызовы и сигналы запуска не означают успех. Команды: только разрешённые названия из первой строки, '
        'без аргументов; цепочки разделены. Интервалы между записями одного ответа до 10 минут включительно '
        'могут пересекаться в разных сессиях. Это не время работы человека и не точный таймер модели. '
        'Добавления и удаления в подтверждённых правках могут повторяться; это не итоговый код. '
        'Вложения не обязательно скриншоты. Навыки и плагины считаются по меткам в событиях, не по установкам.'
        if ru else
        'SIGNAL RPG. Streaks and breaks use local dates in the target year with prompts. '
        'Sessions may be active on several dates. The peak date lists first prompts for up to four sessions '
        'ranked by tool calls then prompt count. Adjacent source changes within 15 min need not be handoffs. '
        'Empty dates are not proof of time off.\n\n'
        'Class requires at least 20 prompts across 5 dates, 80% in native sources '
        'with observed calls. ' + crest.notes(False) + '\n\n' +
        'Calls and launches do not imply success. Commands are allowlisted names from first-line segments, '
        'never arguments. Recorded intervals up to 10 minutes within a turn may overlap across sessions. Not '
        'human work or exact model runtime. Edited lines can recur; not net code. Images may not be screenshots. '
        'Skills and plugins are seen identifiers, not installations.'
    )
    price = (f'API: Anthropic Standard Global, {PRICE_AS_OF}. Только токены Claude Code с известными моделью, '
             'счётчиками и сроком записи в кеш. Без тарифов подписки, скидок, налогов и платы за инструменты. '
             'Неполная оценка по прайсу, не реальные расходы. ' if ru else
             f'API: Anthropic Standard Global, {PRICE_AS_OF}. Claude Code tokens only with known model, counts and '
             'cache TTL. No subscription terms, discounts, taxes or tool charges. Partial list estimate, not spend. ')
    return '\n\n' + '\n\n'.join([intro, *_agent_rows(s, ru), price + PRICE_SOURCE])


def _chips(groups, count=3):
    return [f'{label} · {value:,}' for label, value in ranked(groups, count)]


def _content(scene, s, year, ru):
    """The HTML and Markdown writers share every value and qualifier."""
    if scene in ('busiest','terminal','waiting','price','toolkit','artifacts'):
        fresh=av.presentation(scene,s,year,ru)
        if fresh:return fresh[1]
        raise ValueError('No verified observation for '+scene)
    r, rows, chips = s['rpg'], [], []
    agents, p = r['agents'], r['progress']
    choose = lambda en, local: local if ru else en
    fmt = lambda n: _number(n, ru)
    def total(field):
        return sum(a.get(field, 0) for a in agents.values()) or None
    def top(field):
        return max(a.get(field, 0) for a in agents.values()) or None
    def row(label, value, weight=None):
        rows.append((label, str(value), weight))
    foot = ''
    if scene == 'autopilot':
        source = max(FAMILIES, key=lambda f: agents[f].get('autopilot', 0))
        hero = fmt(agents[source]['autopilot'])
        unit = NAMES[source] + choose(' · calls between two prompts', ' · вызовов между двумя сообщениями')
        chips = [model for model, _ in ranked(combined(agents, 'models'), 8)]
        wild = top('wild_tools')
        if wild:
            row(choose('Most calls in one session', 'Рекорд целой сессии'), fmt(wild))
        if chips:
            foot = choose('Model IDs seen across the archive', 'Модели из записей за весь год')
    elif scene == 'habits':
        switches = s['basis']['quick_family_switches']
        hero = fmt(switches if sum(bool(n) for n in s['basis']['family_turns'].values()) > 1 else None)
        unit = choose('agent switches within 15 min', 'смен агента за 15 минут или быстрее')
        for field, en, local in [('subagents', 'Subagent launch events', 'Запуски субагентов'),
                                 ('interrupts', 'Stops or aborted turns', 'Прерывания ответов'),
                                 ('compactions', 'Compactions', 'Сжатия контекста'),
                                 ('plans', 'Sessions in plan mode', 'Сессии с планированием')]:
            row(choose(en, local), fmt(total(field)))
        foot = choose('Stops, compactions and plans: Claude Code and Codex only.',
                      'Прерывания, сжатия и планирование: только Claude Code и Codex.')
    elif scene == 'class':
        hero, unit, _, requirements = crest.describe(s['badge_ids'],ru)
        foot = ('Основание: ' if ru else 'Earned through: ') + ' + '.join(BADGES[k][0] for k in requirements) if requirements else ''
    else:
        hero = f'{len(s["badge_ids"])}/{len(BADGES)}'
        unit = choose('Badges earned', 'Открытые бейджи')
        for code, (label, _, en, local) in BADGES.items():
            earned = code in s['badge_ids']
            row(('✓ ' if earned else '○ ') + label, choose(en, local), int(earned))
        locked = [v[0] for k, v in BADGES.items() if k not in s['badge_ids']]
        foot = (choose('Still locked: ', 'Пока закрыты: ') + ' · '.join(locked[:3]) +
                (f' +{len(locked)-3}' if len(locked) > 3 else '')) if locked else choose('Full set!', 'Вся коллекция!')
    return hero, unit, rows, chips, foot


def rpg_markdown(scene, signal, year, ru):
    hero, unit, rows, chips, foot = _content(scene, signal, year, ru)
    return [x for x in (f'**{hero}** · {unit}',
                        '\n'.join(f'- {label}: **{value}**' for label, value, _ in rows),
                        ' · '.join(chips), foot) if x]


def _wall(hero, unit, rows, foot, ru):
    cells = []
    for i, (code, (label, icon, _, _)) in enumerate(BADGES.items()):
        _, condition, unlocked = rows[i]
        status = (('Открыт' if ru else 'Earned') if unlocked else ('Закрыт' if ru else 'Locked'))
        desc = f'{label} · {status}: {condition}'
        cells.append(f'<li style="--j:{i}"><button type="button" class="rpg-medal" data-badge="{code}" '
                     f'data-unlocked="{unlocked}" aria-label="{E(desc)}" title="{E(desc)}">'
                     f'<span aria-hidden="true">{E(icon)}</span><b>{E(label)}</b></button></li>')
    tip = E(next((f'{label[2:]} · {condition}' for label,condition,earned in rows if earned),''))
    return (f'<figure class="signal-visual rpg-wall"><figcaption><strong>{hero}</strong> {unit}</figcaption>'
            f'<ul class="rpg-board">{"".join(cells)}</ul><output aria-live="polite">{tip}</output>'
            '<noscript><ol>' +
            ''.join(f'<li>{E(k)}: {E(v)}</li>' for k, v, _ in rows) + '</ol></noscript></figure>')


def rpg_scene(scene, s, year, index, kicker, title, body, detail, ru):
    content = _content(scene, s, year, ru)
    return print_scene(scene, content, index, kicker, title, body, detail, ru, s, year)


def print_scene(scene, content, index, kicker, title, body, detail, ru, s=None, year=None, *, crest_shape=None, archetype=None):
    """Pure presentation layer used after binding. No data-reading or classification."""
    hero, unit, rows, chips, foot = content
    tone = ''
    if scene == 'class':
        marks=s['badge_ids']
        skin=crest.edition(marks, s.get('version',2)==2)
        tone=f' data-class="{skin["class_id"]}" data-rarity="{skin["rarity"]}"'
        art=crest.crest_art(marks,ru,s.get('version',2)==2,shape=crest_shape,archetype=archetype)
    elif scene == 'toolkit' and s:
        recap=av.skill_recap(s,ru)
        art=av.skill_board(recap,ru)
        body=''
    elif scene == 'badges':
        art = _wall(hero, unit, rows, foot, ru)
    else:
        weights = [w for _, _, w in rows if w]
        peak = max(weights) if weights else 1
        items = []
        for j, (label, value, w) in enumerate(rows):
            bar = f'<i style="--fill:{w/peak:.5f}" aria-hidden="true"></i>' if w else ''
            items.append(f'<li style="--j:{j}"><span>{E(label)}</span><b>{E(value)}</b>{bar}</li>')
        tags = ''.join(f'<span>{E(chip)}</span>' for chip in chips)
        chips_html = f'<div class="rpg-chips">{tags}</div>' if tags else ''
        # Method notes stay in Markdown and Sources, never as a caption under the number.
        bottom = '' if scene in ('autopilot','busiest') else chips_html
        graph=av.marks(scene,s,year,ru) if year else ''
        art = (f'<figure class="signal-visual rpg-print"><figcaption><strong style="--n:{max(2,len(hero))}">{E(hero)}</strong>'
               f'<span style="--n:{max(2,len(unit))}">{E(unit)}</span></figcaption>'
               f'{graph}<ol>{"".join(items)}</ol>{bottom}</figure>')
    if scene=='busiest' and s and year:
        record=av.prompt_peak(s,year,ru)
        if record:
            body=''
            art+=av.prompt_peak_markup(record,ru)
    theme = 0 if scene in ('class','badges') else index%6
    return (f'<section class="slide signals rpg layout-{scene} theme-{theme}" data-index="{index}"{tone} '
            f'aria-label="{E(kicker)}"><div class="scene"><div class="copy">{title}{body}{detail}</div>{art}</div></section>')
