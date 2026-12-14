"""Bound, language-specific copy for the shared full-issue cut. No private prose inputs."""
from insight_cards import NAMES


def mood(hour, ru):
    """Short non-biographical lines. These are scene copy, not quotations or diagnoses."""
    for cutoff, local, en in [
        (5, 'На кухне слышно часы.', 'You can hear the kitchen clock.'),
        (8, 'Кофе ещё думает.', 'Coffee is still loading.'),
        (12, 'До обеда успеем.', 'Plenty of time before lunch.'),
        (15, 'Обед. Ещё одну минуту.', 'Lunch. Just one more minute.'),
        (18, 'Второе дыхание.', 'A second wind.'),
        (21, 'День продлён.', 'A little more daylight.'),
        (24, 'Ещё пять минут.', 'Five more minutes.'),
    ]:
        if hour < cutoff:
            return local if ru else en


def polish(cards, ru, year=None):
    """Run after all binders and before either publication. Never trust writer-supplied values."""
    def n(v):
        return f'{v:,}'.replace(',', '\u202f' if ru else ',')
    def use(card, local, en):
        cue, title, body = local if ru else en
        for key in ('rubric', 'kicker'):
            card[key] = cue
        card.update(title=title, body=body)
    def form(num,a,b,c):
        if 11<=num%100<=14:return c
        return a if num%10==1 else b if num%10 in (2,3,4) else c
    import metric_captions as av
    if cards and cards[0].get('kind')=='cover':
        # No private facts, numeric collage, story quote or second punchline on the cover.
        if cards[0].get('meme') or cards[0].get('metric_id'):
            raise ValueError('The opening is one line, not a scene or statistic')
        cards[0].clear()
        cards[0].update(kind='cover',kicker=('Начало' if ru else 'Opening'),title=av.hook(ru))
    sessions = cards[1].get('metric') if len(cards)>1 else None
    if sessions and cards[1].get('metric_id')=='sessions':
        cards[1].pop('detail',None)
        count=int(sessions)
        total=int(''.join(i for i in cards[2]['_activity']['total'] if i.isdigit()))
        value=f'{total/count:.1f}'
        use(cards[1], ('Сессии', form(count,'сессия','сессии','сессий')+' с агентами',
                         'Сообщений за разговор в среднем: '+value.replace('.',',')+'.'),
            ('Sessions', 'session with agents' if count == 1 else 'sessions with agents', f'{value} messages per conversation on average.'))
    for c in cards:
        scene=c.get('insights')
        if not scene:
            continue
        c.pop('detail', None)
        if scene=='heatmap' and year:
            head,text,_=av.calendar_copy(c['_signal'],year,ru)
            use(c,('Календарь',head,text),('Calendar',head,text))
            continue
        if scene in ('terminal','waiting','busiest','price','artifacts','toolkit') and year:
            result=av.presentation(scene,c['_signal'],year,ru)
            if result:
                use(c,result[0],result[0])
                continue
        if scene=='activity':
            a=c['_activity']
            peak=max(a['values'],key=lambda x:x[3])
            # Use explicit abbreviated month and unit even for a partial range.
            use(c, ('Активность','Сообщения агентам',f'Пик за месяц: {peak[0]}, {peak[1]}. В среднем за календарный день в этом месяце: {peak[2]}.'),
                ('Activity','Messages to agents',f'Busiest month: {peak[0]}. Messages: {peak[1]}. Average per calendar day that month: {peak[2]}.'))
        elif scene=='comparison':
            rows=c['_comparison']
            first, second = rows[:2]
            label=NAMES[first[0]]
            lead=first[1]-second[1]
            use(c, ('Твои агенты','Куда уходили сообщения?',
                    (f'Разница между {label} и {NAMES[second[0]]}: {n(lead)} '+form(lead,'сообщение','сообщения','сообщений')+'.' if lead else 'Первое место пришлось делить.')),
                ('Your agents','Where did the messages go?',
                    (f'{label} had {n(lead)} more than the runner-up.' if lead else 'A tie for first.')))
        elif scene=='rhythm':
            series=c['_signal']['hours']
            hour=series.index(max(series))
            use(c, ('Твой ритм',mood(hour,True),f'Пик в {hour:02}:00. За этот час: {n(series[hour])} '+form(series[hour],'сообщение','сообщения','сообщений')+'.'),
                ('Your rhythm',mood(hour,False),f'The busiest hour started at {hour:02}:00, with {n(series[hour])} messages.'))
        elif scene=='heatmap':
            series=c['_signal']['days']
            active=sum(v>0 for v in series)
            use(c, ('Календарь','День за днём.',f'Дней с сообщениями: {n(active)}. Больше всего за день: {n(max(series))}.'),
                ('Calendar','Day by day.',f'Days with messages: {n(active)}. Most in a day: {n(max(series))}.'))
        elif scene in SCENES:
            use(c,*SCENES[scene])


SCENES={
    'autopilot':(('Рекорд автопилота','Пока в чате тихо.','Сколько раз агент успел вызвать инструменты между двумя сообщениями?'),
                 ('Autopilot record','While the chat went quiet.','How many tool calls fit between two messages?')),
    'terminal':(('Твой терминал','Клавиши на повторе.','Какие команды звучали чаще других?'),
                ('Your terminal','Keys on repeat.','Which commands came up the most?')),
    'waiting':(('Пока ты ждал','Сколько там ещё?','Длинные ответы заслуживают антракта.'),
               ('While you waited','Are we there yet?','Some answers deserve an intermission.')),
    'habits':(('Твои привычки','И снова по кругу.','Как часто менялся ход разговора?'),
              ('Your habits','Pass it on.','Switches, stops and second attempts.')),
    'price':(('Стоимость','А если по счётчику?','Сколько стоили бы эти токены по открытым ценам?'),
             ('List price','What if it ran on a meter?','What would these tokens cost at list prices?')),
    'busiest':(('Самый плотный день','Все собрались.','Когда началось больше всего разговоров?'),
               ('Busiest day','One packed day.','When did the most conversations start?')),
    'artifacts':(('Правки','Что изменилось?','Файлы, строки и картинки за год.'),
                 ('Edits','What changed?','Files, lines and images this year.')),
    'toolkit':(('Инструменты','Что было под рукой?','Какие инструменты побывали в деле?'),
               ('Toolkit','Within reach.','Which tools showed up?')),
}


def phrase_card(rows,picks,stats,ru):
    """Use a reviewed subset. Keep exact counts, never merge near variants."""
    import re
    from datetime import date
    from insight_cards import _number
    from stats_snapshot import phrase_candidate
    if not isinstance(picks,list) or not 1<=len(picks)<=6 or any(
            type(j) is not int or not 1<=j<=len(rows) for j in picks) or len(set(picks))!=len(picks):
        raise ValueError('Choose up to six distinct 1-based phrase rows')
    count=stats['user_turns']
    items=[]
    seen=[]
    for j in picks:
        row=rows[j-1]
        text,n=row['text'],row['count']
        if not isinstance(text,str) or not text or phrase_candidate(text)!=text or type(n) is not int or not 2<=n<=count:
            raise ValueError('Invalid phrase candidate')
        words=set(re.findall(r'[а-яёa-z]+',text))
        if any(words<=prior or prior<=words for prior in seen):
            raise ValueError('Choose distinct phrases, not variants of one hit')
        seen.append(words)
        items.append(dict(label=text[0].upper()+text[1:],value=n))
    if sum(it['value'] for it in items)>count:
        raise ValueError('Phrase counts exceed the observation window')
    items.sort(key=lambda it:-it['value'])
    start,end=[date.fromisoformat(d[:10]) for d in stats['date_range']]
    if start>end or start.year!=stats['year'] or end.year!=stats['year']:
        raise ValueError('Invalid phrase window')
    unit=_number(count,ru)
    if ru:
        scope=f"{start:%d.%m}–{end:%d.%m.%Y} · {unit} сообщений"
        label='Коронные фразы'
    else:
        scope=f"{start:%Y-%m-%d} – {end:%Y-%m-%d} · {unit} messages"
        label='On repeat'
    return dict(kind='rank',layout='phrases',kicker=label,rubric=label,title=items[0]['label'],items=items,body=scope)


def bind_phrases(story,stats,stats_path):
    """Never infer counts from editorial quotes. Private selections reference sealed rows only."""
    from stats_snapshot import phrase_digest
    import json
    picks=story.get('phrase_picks')
    if picks is None or picks==[]:
        return
    cards=story['cards']
    if story.get('composition')!='rhythm' or not stats_path or not stats or not stats.get('phrase_digest_v1'):
        raise ValueError('Use a current full-cut snapshot with reviewed phrase evidence')
    if any(c.get('metric_id')=='most_repeated_short_prompt_count' or c.get('layout')=='phrases' for c in cards):
        raise ValueError('Only one phrase ranking per issue')
    path=stats_path.with_name('phrase-candidates.json')
    if not path.is_file():
        raise ValueError('No private phrase shortlist. Omit phrase_picks.')
    rows=json.loads(path.read_text('utf8'))
    if type(rows) is not list or phrase_digest(rows)!=stats['phrase_digest_v1']:
        raise ValueError('Phrase shortlist does not match the stats snapshot')
    cards.insert(len(cards)-1,phrase_card(rows,picks,stats,story.get('language')=='ru'))


def phrase_scene(card,index,ru):
    from html import escape as E
    from insight_cards import _number
    from metric_captions import form
    first,*rest=card['items']
    n=first['value']
    unit=form(n,'раз','раза','раз') if ru else 'times'
    note='Избранные реплики целиком, без учёта регистра и знаков в конце.' if ru else 'Selected whole messages, ignoring case and final punctuation.'
    q1,q2=('«','»') if ru else ('“','”')
    lead=f'{q1}{E(first["label"])}{q2}'
    lines=''.join(f'<li><span>{E(x["label"])}</span><b>×{_number(x["value"],ru)}</b></li>' for x in rest)
    board=f'<ol start="2" class="phrase-list">{lines}</ol>' if lines else ''
    label=E(card['kicker'])
    return (f'<section class="slide rank layout-phrases theme-0" data-index="{index}" aria-label="{label}">'
            f'<div class="scene"><div class="copy"><div class="story-heading"><p class="story-rubric">{label}</p>'
            f'<h1 class="headline">{lead}</h1></div><p class="phrase-count"><strong>{_number(n,ru)}</strong> {unit}</p></div>'
            f'{board}<footer class="phrase-scope"><b>{E(card["body"])}</b><span>{note}</span></footer></div></section>')
