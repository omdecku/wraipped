"""Bound, language-specific copy for the shared full-issue cut. No private prose inputs."""
from signal_cards import NAMES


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
    import atlas_views as av
    if cards and cards[0].get('kind')=='cover':
        # No private facts, numeric collage, story quote or second punchline on the cover.
        if cards[0].get('meme') or cards[0].get('metric_id'):
            raise ValueError('The opening is one line, not a scene or statistic')
        cards[0].clear()
        cards[0].update(kind='cover',kicker=('Начало' if ru else 'Opening'),title=av.hook(ru))
    sessions = cards[1].get('metric') if len(cards)>1 else None
    if sessions and cards[1].get('metric_id')=='sessions':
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
        if not c.pop('_code_detail', False):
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
            use(c, ('Активность','сообщений агентам',f'Пик за месяц: {peak[0]}, {peak[1]}. В среднем за день в этом месяце: {peak[2]}.'),
                ('Activity','messages to agents',f'Busiest month: {peak[0]}. Messages: {peak[1]}.'))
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
