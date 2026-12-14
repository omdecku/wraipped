"""Render private SIGNAL scenes. Only explicitly reviewed projections cross to posters."""
from datetime import date, timedelta
from html import escape as E
from math import cos, sin, pi
from activity_metrics import verified_signal
import archetypes as crest
from copy_templates import mood
import metric_captions as av

from insight_cards import CLASS_NAMES as RPG_CLASSES, RPG_SCENES, available, coverage_notes, rpg_scene, rpg_markdown, streak_note

SCENES = ('rhythm', 'heatmap', 'class') + RPG_SCENES
CLASSES = {
    'steady-station': ('Signal Keeper', 'Хранитель сигнала'),
    'night-station': ('Night Operator', 'Ночной оператор'),
    'steady-relay': ('Relay Architect', 'Диспетчер'),
    'night-relay': ('Midnight Relay', 'Ночной диспетчер'),
}
BADGES = {
    'cross-agent': ('Switchboard', 'Два пульта', '2+'),
    'triple-stack': ('Full trio', 'Вся тройка', '3'),
    'quick-relay': ('Fast relay', 'На лету', '↯'),
}
MONTHS = ('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),
          'янв фев мар апр май июн июл авг сен окт ноя дек'.split())



# Private story views and public projections have different schemas. No raw
# tuple, timeline, command, price, model ID or skill ID enters a poster.
FACT_SCENES = {'wild': 'autopilot', 'midnight': 'rhythm', 'streak': 'heatmap',
               'leverage': 'terminal', 'busiest': 'busiest', 'active': 'heatmap', 'peak': 'rhythm'}


def facts(s, approved):
    """Select at most three independently reviewed highlights, in priority order."""
    r, hours = s['rpg'], s['hours']
    agents, days = r['agents'], s['days']
    picks = []

    def choose(key, earned, label):
        if key in approved and earned and len(picks) < 3:
            picks.append(label)

    wild = max((a.get('wild_tools', 0), a.get('wild_ms', 0)) for a in agents.values())
    nights, streak = sum(hours[:5]), r['progress']['streak']
    tools, n = sum(a.get('tools', 0) for a in agents.values()), sum(hours)
    busy = max(x[0] for x in r['daily'])
    active = sum(d > 0 for d in days)
    choose('wild', wild[0] >= 100 and wild[1] > 0, f'{wild[0]:,} tool calls in one session')
    choose('midnight', nights >= 5, f'{nights:,} prompts between midnight and 5 AM')
    choose('streak', streak >= 5, f'{streak} days in a row')
    choose('leverage', n and tools >= 5 * n, f'{tools/max(n,1):.1f} tool calls per prompt')
    choose('busiest', busy >= 5, f'{busy} sessions on the busiest day')
    choose('active', active >= 30, f'{active} days with prompts')
    choose('peak', n > 0, f'Peak hour: {hours.index(max(hours)):02}:00')
    return picks


def _collectibles(config, signal, elected):
    from activity_metrics import combined
    valid = {'progression', 'tools', 'diff', 'clock', 'year_grid'}
    if (type(config) is not dict or not config or config.keys() - valid - {'facts'} or
            any(config[k] is not True for k in config.keys() & valid)):
        raise ValueError('Only explicit reviewed share.collectibles selectors are allowed')
    selected = config.get('facts', [])
    if (type(selected) is not list or any(type(k) is not str or k not in FACT_SCENES for k in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError('Choose unique allowlisted fact IDs, never literal fact strings or values')
    shown = {c['insights'] for c in elected}
    needed = {FACT_SCENES[k] for k in selected}
    for k, view in (('tools', 'terminal'), ('diff', 'artifacts'), ('clock', 'rhythm'),
                    ('year_grid', 'heatmap'), ('progression', 'class')):
        if config.get(k):
            needed.add(view)
    if not needed <= shown:
        raise ValueError('Introduce the measured collectible in an earlier SIGNAL scene')
    r = signal['rpg']
    p, agents = r['progress'], r['agents']
    result = {}
    if selected:
        chosen = facts(signal, selected)
        if chosen:
            result['facts'] = chosen
    if config.get('progression'):
        # Old documents can opt in, but no rank fields survive the projection.
        result['rarity'] = crest.edition(signal['badge_ids'])['rarity']
    if config.get('tools'):
        groups = combined(agents, 'categories')
        result['tools'] = [{'label': k, 'value': v} for k, v in
                           sorted(groups.items(), key=lambda kv: (-kv[1], kv[0]))[:4]]
    if config.get('diff'):
        code = signal.get('_atlas', {}).get('code', {})
        if code.get('changes'):
            result['added'] = code['added']
            result['removed'] = code['removed']
        else:
            for k in ('added', 'removed'):
                if any(k in a for a in agents.values()):
                    result[k] = sum(a.get(k, 0) for a in agents.values())
    # Explicit, separate opt-ins. Relative texture, no raw counts, dates or time zone.
    def bands(values, scale):
        peak = max(values)
        return [max(1, (scale * v + peak - 1) // peak) if v else 0 for v in values]
    if config.get('clock'):
        result['hour_shape'] = bands(signal['hours'], 9)
    if config.get('year_grid'):
        result['year_shape'] = bands(signal['days'], 4)
        result['streak_start'] = p['streak_start']
        result['streak_length'] = p['streak']
    return result

CLASSES.update(RPG_CLASSES)


def bind_signal(story, stats):
    """Reject editorial arrays, unapproved public selectors and unearned classifications."""
    cards = story['cards']
    elected = [c for c in cards if c.get('insights') in SCENES]
    share = story.get('share') or {}
    approved = 'signal' in share
    if any('_signal' in c or 'signal' in c or '_crest_title' in c for c in cards) or 'signal' in story:
        raise ValueError('Never supply SIGNAL data in story JSON; choose insights by name')
    from extra_metrics import bind
    signal = bind(verified_signal(stats or {}),(stats or {}).get('atlas'),(stats or {}).get('date_range'))
    if any('crest_shape' in c and c.get('insights')!='class' for c in cards):
        raise ValueError('Only the archetype chapter can select a crest_shape')
    if any('_terminal_diff' in c or '_code_detail' in c for c in cards):
        raise ValueError('Terminal edits belong to the renderer, not to editorial JSON')
    if 'atlas' in story or any('_atlas' in c or 'atlas' in c for c in cards):
        raise ValueError('Atlas belongs to the sealed collector, never to editorial JSON')
    if 'collectibles' in share and not approved:
        raise ValueError('Reviewed collectibles also require share.signal.class approval')
    if any('skill_recap' in c or '_skill_recap' in c for c in cards):
        raise ValueError('Use one standalone rank with insights:toolkit, never a narrative attachment')
    # Drop only the optional skills slot, not a narrative card. Never invent a zero.
    slots=[c for c in elected if c['insights']=='toolkit']
    if len(slots)>1 or any(c['kind']!='rank' for c in slots):
        raise ValueError('Use a single dedicated skills rank')
    if slots and (not signal or not available('toolkit',signal)):
        cards.remove(slots[0])
        elected.remove(slots[0])
        if not cards:
            raise ValueError('No verified skills and no other chapter to render')
    if story.get('composition')=='rhythm' and signal and signal.get('_atlas',{}).get('code',{}).get('changes'):
        if not any(c['insights']=='artifacts' for c in elected):
            terminal=next((c for c in elected if c['insights']=='terminal'),None)
            if not terminal or terminal.get('detail'):
                raise ValueError('Keep verified code as artifacts or leave terminal detail free')
            terminal['_terminal_diff']=True
    if not elected and not approved:
        return
    if not signal or not sum(signal['hours']) or stats.get('time_basis') != 'UTC':
        raise ValueError('SIGNAL needs a nonempty verified --stats snapshot collected with --timezone')
    for card in elected:
        if (card['kind'] != 'rank' or any(k in card for k in (
                'items', 'meme', 'metric', 'metric_id', 'layout', 'visual', 'days', 'hours', 'badge_ids', 'class_id'))):
            raise ValueError('Use a plain rank with insights, without data or layout overrides')
        if card['insights'] == 'class' and signal['class_id'] is None:
            raise ValueError('Not enough observations for a SIGNAL class; omit this card')
        if card['insights'] == 'heatmap' and not sum(signal['days']):
            raise ValueError('No verified local dates inside this year; omit the heatmap')
        if card['insights'] in RPG_SCENES and not available(card['insights'], signal):
            raise ValueError('No verified native observations for ' + card['insights'] + '; omit this card')
        if card['insights']=='class':
            crest.apply_copy(card,signal['badge_ids'],story.get('language')=='ru',signal['version']==2)
        elif card['insights']=='toolkit':
            ru=story.get('language')=='ru'
            label,title,body=av.presentation('toolkit',signal,story['year'],ru)[0]
            card.clear()
            card.update(kind='rank', insights='toolkit', kicker=label, rubric=label, title=title, body=body)
        elif card['insights']=='badges':
            ru=story.get('language')=='ru'
            label='Твои бейджи' if ru else 'Your badges'
            card.clear()
            card.update(kind='rank', insights='badges', kicker=label, rubric=label,
                        title='Вся коллекция.' if ru else 'The collection.')
        card['_signal'] = signal
    if approved:
        switch = share['signal']
        if (not isinstance(switch, dict) or not set(switch) <= {'class', 'archetype'}
                or switch.get('class') is not True
                or not any(c['insights'] == 'class' for c in elected) or not share.get('metrics')):
            raise ValueError('Only share.signal.class=true (with optional archetype) is supported; introduce the measured class first')
        projected = crest.edition(signal['badge_ids'],signal['version']==2)
        if 'archetype' in switch:
            name = switch['archetype']
            projected['archetype'] = name
            # This exact public opt-in plus its approved family activates the
            # new model. Old custom names (incl. Model Hopper) remain readable.
            if type(name) is str and name in crest.CURATED:
                local, family, _ = crest.CURATED[name]
                chapter = next(c for c in elected if c['insights'] == 'class')
                if chapter.get('crest_shape') == family and chapter['title'] in (local, name):
                    chapter['_crest_title'] = name
        share['signal'] = projected
        if 'collectibles' in share:
            if signal['version'] != 2 or signal['class_id'] not in RPG_CLASSES:
                raise ValueError('Collectibles require a verified RPG class')
            share['collectibles'] = _collectibles(share['collectibles'], signal, elected)
    if (share and signal['version'] == 2 and any(c['insights'] == 'heatmap' for c in elected)
            and sum(signal['days'])):
        col = share.setdefault('collectibles', {})
        if 'year_shape' not in col:
            peak = max(signal['days'])
            col['year_shape'] = [max(1, (4 * v + peak - 1) // peak) if v else 0 for v in signal['days']]
            p = signal['rpg']['progress']
            col['streak_start'] = p['streak_start']
            col['streak_length'] = p['streak']
    ru = story.get('language') == 'ru'
    zone = signal['time_zone']
    spill = signal['spill']
    coverage = (f'Часы и календарь: {zone}. Сначала отобраны сообщения за год по UTC, затем пересчитано местное время. '
                f'За границей календаря: до года {spill["before"]}, после года {spill["after"]}. '
                'Пустая ячейка означает отсутствие записей, а не обязательно перерыв. При равенстве показан первый пик.'
                if ru else
                f'Clock and calendar: {zone}. Messages selected by UTC year, then converted to local time. '
                f'Outside the calendar: {spill["before"]} before, {spill["after"]} after. '
                'Blank cells mean no records, not time off. Ties display the earliest peak.')
    if signal['version'] == 2:
        coverage += coverage_notes(signal, ru)+'\n\n'+av.evidence(signal, ru)
    elif any(c['insights'] == 'class' for c in elected):
        coverage += (' Класс — игровая интерпретация, не оценка навыков. Порог: от 20 сообщений за 5 и более местных дат, '
                     'от 80% у известных агентов. Ночной: от 40% между 22:00 и 05:59. '
                     'Второй пульт: не меньше 10 сообщений в 3 разные даты у каждого из двух агентов; '
                     'тройка — у всех трёх. «На лету»: от 5 смен агента за интервалы до 15 минут. '
                     'Это смена источника, не обязательно передача задачи.' if ru else
                     ' Class is playful, not a skill score. Minimum: 20 messages, 5 local dates, '
                     '80% known families. Night: at least 40% during 22:00–05:59. '
                     'Relay: at least 10 messages and 3 dates per family for 2+ families; '
                     'trio: all three. Fast relay: 5+ adjacent changes of agent within 15 minutes each, not proof of handoffs.')
    story['coverage'] += '\n\n' + coverage


def _stamp(year, index, ru):
    d = date(year, 1, 1) + timedelta(days=index)
    m = MONTHS[ru][d.month - 1]
    return f'{d.day} {m}' if ru else f'{m} {d.day}'


def _counts(signal, scene, year, ru):
    if scene == 'rhythm':
        return [(f'{i:02}:00', n) for i, n in enumerate(signal['hours'])]
    return [(_stamp(year, i, ru), n) for i, n in enumerate(signal['days'])]


def _range(readings, peak, ru):
    stamp, n = readings[peak]
    label = 'Выбрать отметку' if ru else 'Explore values'
    unit = 'Сообщений' if ru else 'Messages'
    return (f'<div class="signal-reader"><output data-unit="{unit}" aria-live="polite">'
            f'<strong>{stamp}</strong><span>{unit}: <b>{n}</b></span></output>'
            f'<input aria-label="{label}" type="range" min="0" max="{len(readings)-1}" '
            f'value="{peak}" aria-valuetext="{stamp} · {unit}: {n}"></div>')


def _clock(readings, peak, ru):
    maximum = readings[peak][1]
    strokes = []
    for h, (stamp, n) in enumerate(readings):
        a = h * pi / 12
        r = 122 + (76 * n / maximum)
        def point(rad):
            return f'{230+rad*sin(a):.2f} {230-rad*cos(a):.2f}'
        strokes.append(f'<path class="clock-track" d="M{point(122)} L{point(198)}"/>')
        strokes.append(f'<path class="bin{" picked" if h == peak else ""}" data-bin="{n}" data-stamp="{stamp}" pathLength="1" style="--tick:{h}" data-mood="{mood(h,ru)}" '
                       f'd="M{point(122)} L{point(r)}" opacity="{1 if n else 0}"><title>{stamp}: {n}</title></path>')
        if h % 3 == 0:
            x, y = point(218).split()
            strokes.append(f'<text x="{x}" y="{y}">{h:02}</text>')
    unit = 'Час пик' if ru else 'Peak hour'
    graphic = (f'<svg class="signal-dial" viewBox="0 0 460 460" role="img" '
               f'aria-label="{unit}: {readings[peak][0]} · {maximum}">' +
               ''.join(strokes) +
               '<circle cx="230" cy="230" r="96" class="dial-orbit"/>'
               f'<text class="dial-peak" x="230" y="221">{readings[peak][0]}</text>'
               f'<text class="dial-caption" x="230" y="261">{unit}</text></svg>')
    return f'<figure class="signal-visual dial">{graphic}{_range(readings,peak,ru)}</figure>'


def _heatmap(readings, peak, year, ru):
    compact=av.months(readings,year,peak,ru,_range)
    if compact:return compact
    offset = date(year, 1, 1).weekday()
    weeks = (len(readings) + offset + 6) // 7  # includes the rare 54th partial week
    cells, markers = [], []
    maximum = readings[peak][1]
    for i, (stamp, n) in enumerate(readings):
        d = date(year, 1, 1) + timedelta(days=i)
        if d.day == 1:
            markers.append(f'<span style="grid-column:{(i + offset)//7 + 1}">{MONTHS[ru][d.month-1]}</span>')
        level = 0 if not n else 1 + int(4 * (n / maximum) ** .5)
        cells.append(f'<i data-bin="{n}" data-stamp="{stamp}" title="{stamp}: {n}" '
                     f'class="bin q{level}{" picked" if i == peak else ""}"></i>')
    legend = ''.join(f'<i class="q{n}"></i>' for n in range(6))
    low, high, name = ('Нет записей', 'Пик', 'За год') if ru else ('No records', 'Peak', 'Year')
    return (f'<figure class="signal-visual heat" style="--weeks:{weeks};--offset:{offset + 1}">'
            f'<div class="heat-months">{"".join(markers)}</div>'
            f'<div class="heat-grid" role="img" aria-label="{name} · {year}">{"".join(cells)}</div>'
            f'<figcaption>{low}<span aria-hidden="true">{legend}</span>{high} · {maximum}</figcaption>'
            f'{_range(readings,peak,ru)}</figure>')


def signal_scene(card, year, index, title, body, detail, ru, *, hour_marks=False):
    scene, signal = card['insights'], card['_signal']
    if scene in RPG_SCENES:
        if scene=='terminal':
            detail=av.terminal_edits(signal,ru) if card.get('_terminal_diff') else ''
        return rpg_scene(scene, signal, year, index, card['kicker'], title, body, detail, ru)
    if scene == 'class':
        from insight_cards import print_scene
        return print_scene('class', ('','',[],[],''), index, card['kicker'],title,body,'',ru,
                           signal,year,crest_shape=card.get('crest_shape'),
                           archetype=card.get('_crest_title'))
    else:
        readings = _counts(signal, scene, year, ru)
        peak = max(range(len(readings)), key=lambda n: readings[n][1])
        art = (_clock(readings, peak, ru) if scene == 'rhythm' else _heatmap(readings, peak, year, ru))
    if scene=='heatmap':
        facts=av.calendar_facts_markup(signal,year,ru)
        if facts:
            body=facts
        else:
            note=av.calendar_copy(signal,year,ru)[2]
            if note:body+='<p class="signal-observation">'+E(note)+'</p>'
    elif signal['version'] == 2 and scene=='rhythm' and not hour_marks:
        body += '<p class="signal-observation">' + E(streak_note(scene,signal,ru)) + '</p>'
    return (f'<section class="slide signals layout-{scene} theme-{index%6}" data-index="{index}" '
            f'aria-label="{E(card["kicker"])}"><div class="scene"><div class="copy">{title}{body}{detail}</div>{art}</div></section>')


def signal_markdown(card, year, ru):
    scene, signal = card['insights'], card['_signal']
    if scene == 'class' and card.get('_crest_title'):
        # The heading already names the story's selection. Do not append the
        # unrelated badge fallback's name and criteria to a curated portrait.
        tier = crest.portrait(signal['badge_ids'], signal['version'] == 2)[3]
        return [('Редкость: ' + tier[2]) if ru else ('Rarity: ' + tier[1])]
    if scene in RPG_SCENES or scene == 'class' and signal['version'] == 2:
        lines=rpg_markdown(scene, signal, year, ru)
        if scene=='terminal' and card.get('_terminal_diff'):
            lines+=av.terminal_edits(signal,ru,markdown=True)
        return lines
    if scene == 'class':
        name, rarity, _, _=crest.describe(signal['badge_ids'],ru,False)
        return [name+' · '+rarity]
    readings = _counts(signal, scene, year, ru)
    peak, count = max(readings, key=lambda row: row[1])
    summary = ('Пик' if ru else 'Peak') + f': **{peak}** · {count}'
    if scene=='heatmap':
        summary+=' · '+av.calendar_copy(signal,year,ru)[2]
    elif signal['version'] == 2:
        summary += ' · ' + streak_note(scene,signal,ru)
    if scene == 'rhythm':
        return [summary, '\n'.join(' · '.join(f'{stamp} **{n}**' for stamp, n in readings[j:j+4])
                                  + '  ' for j in range(0, 24, 4))]
    # All dates in the same order as the HTML, including dates with zero records.
    rows = []
    for month in range(1,13):
        start = (date(year,month,1)-date(year,1,1)).days
        end = (date(year+(month==12),month%12+1,1)-date(year,1,1)).days
        rows.append(f'- **{MONTHS[ru][month-1]}** · ' + ' '.join(map(str,signal['days'][start:end])))
    return [summary, ('Сообщения по дням с 1-го числа каждого месяца:' if ru else 'Messages by day, starting on the first of each month:'), '\n'.join(rows)]
