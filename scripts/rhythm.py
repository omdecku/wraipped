"""Editorial routing and source comparison. No access to logs or private prose."""
from collections import Counter
from html import escape as E

from signal_cards import NAMES
from signal_metrics import FAMILY_ALIASES, FAMILIES, verified_signal


def family_counts(sources, total):
    """Collapse aliases, never render a user-supplied source name."""
    if (type(sources) is not dict or type(total) is not int or total < 0
            or any(type(n) is not int or n < 0 for n in sources.values())
            or sum(sources.values()) != total):
        raise ValueError('Inconsistent comparison totals')
    turns = Counter()
    for source, n in sources.items():
        key = FAMILY_ALIASES.get(source)
        if key and n:
            turns[key] += n
    return dict(turns)


def rows_for(turns, sessions=None):
    """The denominator is the named, recognized families, not unrelated exports."""
    ordered = [f for f in FAMILIES if turns.get(f)]
    if len(ordered) < 2:
        return []
    ordered.sort(key=lambda f: -turns[f])
    cohort = sum(turns[f] for f in ordered)
    session_ok = all(type((sessions or {}).get(f)) is int and
                     0 < sessions[f] <= turns[f] for f in ordered)
    return [(f, turns[f], cohort, sessions[f] if session_ok else None) for f in ordered]


def comparison(stats):
    turns = family_counts(stats.get('sources_user_turns'), stats.get('user_turns'))
    signal = verified_signal(stats) if stats.get('signal') else {}
    rpg = (signal or {}).get('rpg', {})
    # A normalized export may name a native family without carrying native sessions.
    complete = all(rpg.get('native_turns', {}).get(f) == n for f, n in turns.items())
    return rows_for(turns, rpg.get('native_sessions') if complete else None)


def bind_comparison(cards, stats):
    for card in cards:
        if '_comparison' in card:
            raise ValueError('Cannot supply comparison data')
        if card.get('insights') != 'comparison':
            continue
        if card.get('kind') != 'rank' or set(card) - {
                'kind','kicker','rubric','title','body','detail','insights','tag'}:
            raise ValueError('Use comparison by name only, without supplied values')
        rows = comparison(stats)
        if not rows:
            raise ValueError('Comparison needs at least two observed coding agents; omit the scene')
        card['_comparison'] = rows


def reading(rows, ru):
    num = lambda n: f'{n:,}'.replace(',', '\u202f' if ru else ',')
    prompt_label, ses_label = ('сообщ.', 'сессий') if ru else ('prompts', 'sessions')
    unit = 'Твои сообщения этим агентам' if ru else 'Your messages to these agents'
    data = []
    for family, n, total, sessions in rows:
        rounded = (2000*n + total)//(2*total)
        pct = f'{rounded//10}.{rounded%10}%'
        if rounded == 0:
            pct = '<0.1%'
        elif rounded == 1000 and n < total:
            pct = '>99.9%'
        info = f'{num(n)} {prompt_label}'
        if sessions is not None:
            info += f' · {ses_label}: {num(sessions)}'
        data.append((family, pct.replace('.', ',') if ru else pct, info, n/total))
    return f'{unit} · {num(rows[0][2])}', data


def comparison_markdown(rows, ru):
    unit, data = reading(rows, ru)
    return [unit, '\n'.join(f'- **{NAMES[f]}** · {pct} · {info}' for f,pct,info,_ in data)]


def comparison_scene(rows, i, kicker, title, body, details, ru):
    unit, data = reading(rows, ru)
    # A single proportional waveform + clearly printed values, not three arbitrary scores.
    ribbon, lines = [], []
    for j,(f,pct,info,ratio) in enumerate(data):
        ribbon.append(f'<i class="voice-{f}" style="flex:{ratio:.12f}"></i>')
        lines.append(f'<li class="voice-{f}" style="--j:{j}"><h2>{NAMES[f]}</h2>'
                     f'<strong>{E(pct)}</strong><span>{E(info)}</span></li>')
    return (f'<section class="slide signals layout-comparison theme-0" data-index="{i}" '
            f'aria-label="{E(kicker)}"><div class="scene"><div class="copy">{title}{body}{details}</div>'
            f'<figure class="signal-visual mix"><figcaption>{unit}</figcaption>'
            f'<div class="mix-wave" aria-hidden="true">{"".join(ribbon)}</div>'
            f'<ol>{"".join(lines)}</ol></figure></div></section>')


def check_pacing(cards, stats):
    """Explicit full-issue mode. Short/private/custom and legacy fixtures stay renderable."""
    if len(cards) > 20:
        raise ValueError('Rhythm edition: at most 20 chapters including cover and share')
    if any(c.get('layout')=='awards' or any(str(c.get(k,'')).strip().casefold() in
           {'награды','awards','твои награды','your awards'} for k in ('rubric','kicker','title')) for c in cards):
        raise ValueError('Keep earned badges only; remove the separate awards page')
    seen = [c.get('insights') for c in cards]
    if stats and stats.get('sessions_with_user_turns'):
        if (len(cards)<4 or cards[0].get('kind')!='cover'
                or cards[1].get('kind')!='metric' or cards[1].get('layout')!='cycle'
                or cards[1].get('metric_id')!='sessions' or cards[2].get('kind')!='rank'
                or cards[2].get('layout')!='timeline' or seen[2]!='activity'
                or seen.count('activity')!=1 or cards[-1].get('kind')!='share'):
            raise ValueError('Full cut: cover, measured sessions, one activity timeline, then story and studio')
        if len(cards)>4 and (seen[3] or cards[3].get('metric_id')):
            raise ValueError('Give the opening numbers a narrative payoff on chapter four')
        if 'rhythm' in seen and 'heatmap' in seen and seen.index('heatmap') < seen.index('rhythm'):
            raise ValueError('Clock before calendar')
        if 'comparison' in seen and 'autopilot' in seen and seen.index('comparison')>seen.index('autopilot'):
            raise ValueError('Source split before the longest chain')
    signal = verified_signal(stats) if stats and stats.get('signal') else None
    if signal and sum(signal['hours']):
        for name in ('rhythm', 'heatmap'):
            if name == 'heatmap' and not sum(signal['days']):
                continue
            if seen.count(name) != 1:
                raise ValueError('Rhythm edition needs one verified ' + name)
    if stats and stats.get('user_turns') and bool(comparison(stats)) != (seen.count('comparison') == 1):
        raise ValueError('Use one comparison only with two or more coding agents')
    if seen.count('comparison') > 1:
        raise ValueError('One source comparison per issue')
    if signal and stats.get('atlas') is not None:
        from atlas import bind
        from signal_cards import available
        source=bind(signal,stats['atlas'],stats.get('date_range'))
        for key in ('busiest','terminal','waiting','price'):
            if available(key,source)!=(seen.count(key)==1) or seen.count(key)>1:
                raise ValueError('Show exactly one earned Atlas page: '+key)
        if available('artifacts',source) and not ('artifacts' in seen or 'terminal' in seen):
            raise ValueError('Keep source changes as artifacts or attached to the terminal')
        if seen.count('artifacts')>1:
            raise ValueError('One source-code page per cut')
        skills=seen.count('toolkit')+sum(c.get('skill_recap') is True for c in cards)
        if skills!=int(available('toolkit',source)):
            raise ValueError('Show confirmed activations once, as toolkit or skill_recap')
    if signal and signal.get('version')==2 and 'class' in seen:
        if seen.count('class') != 1 or seen.count('badges') != 1 or seen.index('class') < seen.index('badges'):
            raise ValueError('Put one standalone badge gallery before the class reveal')
    run = 0
    for card in cards:
        # A question and answer are one reveal, not two consecutive data pages.
        # A collection and a character reveal are interludes, not count cards.
        measured = (card.get('insights') not in (None,'badges','class')) or card.get('metric_id')
        run = run + 1 if measured else 0
        if run > 2:
            raise ValueError('Break up consecutive measurements with a scene, choice or reaction')


def color_direction(markup):
    """Match the live chrome to the paper. Chart/illustration palettes never depend on index."""
    inks = {'activity':2, 'rhythm':3, 'heatmap':4, 'terminal':1, 'autopilot':2, 'habits':5,
            'waiting':0, 'price':3, 'artifacts':5, 'busiest':2, 'toolkit':4, 'comparison':0, 'cycle':1}
    import re
    head, sep, body = markup.partition('>')
    layout = re.search(r'\blayout-([a-z]+)',head)
    if layout and layout[1] in inks:
        head = re.sub(r'\btheme-\d+', 'theme-'+str(inks[layout[1]]), head)
    subject = re.search(r'\bart-([a-z]+)',head)
    if subject and subject[1] != 'cycle' and 'data-print=' not in head:
        head += f' data-print="{subject[1]}"'
    return head+sep+body
