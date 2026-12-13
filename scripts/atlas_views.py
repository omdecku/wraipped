"""Editorial faces are generated from measured values, not from author-supplied numbers."""
from datetime import date,timedelta
import re
from decimal import Decimal
from html import escape as E
from signal_metrics import combined, streaks
from signal_price import PRICE_AS_OF, PRICE_SOURCE


def hook(ru):
    return ('Кто кого прокачал за год: ты агентов или они тебя?' if ru else
            'A year with your agents. Who taught whom?')


def form(n, one, few, many):
    return many if 10<n%100<15 else one if n%10==1 else few if n%10 in (2,3,4) else many


def date_label(year, idx, ru):
    d=date(year,1,1)+timedelta(days=idx)
    m=('янв фев мар апр май июн июл авг сен окт ноя дек' if ru else
       'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec').split()[d.month-1]
    return f'{d.day} {m}' if ru else f'{m} {d.day}'


def calendar_copy(signal,year,ru):
    days=signal['days']
    active=[i for i,n in enumerate(days) if n]
    s=streaks(days)
    def span(i,j):
        return date_label(year,i,ru)+((' – '+date_label(year,j,ru)) if i!=j else '')
    def run(key,name):
        return span(s[key],s[key]+s[name]-1)
    n=s['streak'];gap=s['longest_break']
    date_range=span(active[0],active[-1])
    head=(f"{n} {form(n,'день','дня','дней')} подряд." if ru else f'{n} day{"s" if n!=1 else ""} in a row.')
    unit=('Дней с сообщениями' if ru else 'Active dates')
    text=f'{date_range} · {unit}: {len(active)}.'
    if n>=2:
        text+=(' Серия: ' if ru else ' Best run: ')+run('streak_start','streak')+'.'
    note=''
    if gap:
        note=(f"Самая долгая пауза: {gap} {form(gap,'день','дня','дней')}" if ru else
              f'Longest gap: {gap} day{"s" if gap!=1 else ""}')+' ('+run('break_start','longest_break')+').'
    elif len(active)>1:
        note='Между этими датами ни одного пропуска.' if ru else 'No missing dates in between.'
    return head,text,note


def calendar_facts(signal,year,ru):
    """Structured measured facts for the calendar slide header."""
    from signal_cards import _number
    days=signal['days']
    active=[i for i,n in enumerate(days) if n]
    if not active:
        return []
    s=streaks(days)
    def span(i,j):
        return date_label(year,i,ru)+((' – '+date_label(year,j,ru)) if i!=j else '')
    def run(key,name):
        return span(s[key],s[key]+s[name]-1)
    n=s['streak'];gap=s['longest_break']
    items=[
        dict(label=('Период' if ru else 'Period'), value=span(active[0],active[-1]), kind='span'),
        dict(label=('Дней с сообщениями' if ru else 'Active dates'), value=_number(len(active),ru), kind='num'),
    ]
    if n>=2:
        items.append(dict(label=('Серия' if ru else 'Best run'), value=run('streak_start','streak'), kind='span'))
    if gap:
        dur=(f"{gap} {form(gap,'день','дня','дней')}" if ru else f'{gap} day{"s" if gap!=1 else ""}')
        items.append(dict(label=('Самая долгая пауза' if ru else 'Longest gap'),
                          value=dur, detail=run('break_start','longest_break'), kind='accent'))
    elif len(active)>1:
        items.append(dict(label=('Пропуски' if ru else 'Gaps'),
                          value=('Ни одного' if ru else 'None'), kind='accent'))
    return items


def calendar_facts_markup(signal,year,ru):
    items=calendar_facts(signal,year,ru)
    if not items:
        return ''
    cells=[]
    for j,item in enumerate(items):
        kind=item['kind']
        cls=' class="is-accent"' if kind=='accent' else ''
        val=f'<strong>{E(item["value"])}</strong>' if kind in ('num','accent') else f'<span>{E(item["value"])}</span>'
        sub=f'<small>{E(item["detail"])}</small>' if item.get('detail') else ''
        cells.append(f'<div{cls} style="--j:{j}"><dt>{E(item["label"])}</dt><dd>{val}{sub}</dd></div>')
    return f'<dl class="calendar-facts">{"".join(cells)}</dl>'


def money(micros):
    cents=Decimal(micros)/10000
    if not cents:return '$0.00'
    if cents<1:return '< $0.01'
    from decimal import ROUND_HALF_UP
    return '$'+format((cents/100).quantize(Decimal('.01'),rounding=ROUND_HALF_UP),',.2f')


def best_commands(agents):
    # A subcommand is not itself an executable. Do not copy paths, arguments or aliases.
    from collections import Counter
    from signal_native import COMMANDS
    tally=Counter()
    for name,n in combined(agents,'commands').items():
        if name in COMMANDS and name!='other':
            tally[name.split(' ')[0]]+=n
    return sorted(tally.items(),key=lambda row:(-row[1],row[0]))


def presentation(scene,s,year,ru):
    """Single source for headlines, fact rows, HTML and Markdown. Empty if not earned."""
    from signal_cards import _duration, _number, NAMES, ranked
    pick=lambda local,en:local if ru else en
    fmt=lambda n:_number(n,ru)
    day=lambda i:date_label(year,i,ru)
    r=s['rpg'];agents=r['agents'];x=s.get('_atlas',{})
    rows=[];tags=[];foot=''
    def add(label,value,bar=None):rows.append((label,str(value),bar))
    if scene=='busiest':
        idx=r['busiest']['index']
        if idx is None:return
        sessions,calls=r['daily'][idx];total=s['days'][idx]
        hero=fmt(sessions)
        unit=pick(form(sessions,'сессия','сессии','сессий')+' за день','sessions in one day')
        kicker=pick('Самый загруженный день','Busiest day')
        d=date(year,1,1)+timedelta(days=idx)
        weekday='Понедельник Вторник Среда Четверг Пятница Суббота Воскресенье'.split()[d.weekday()]
        months='января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
        month=months[d.month-1]
        title=pick(f'{weekday}, {d.day} {month}.',day(idx)+'.')
        peak=s['days'].index(max(s['days']))
        if idx!=peak and s['days'][peak]>total:
            record=date(year,1,1)+timedelta(days=peak)
            body=pick(f'Больше всего сообщений было {record.day} {months[record.month-1]}: {fmt(s["days"][peak])}.',
                      f'Most prompts came on {day(peak)}: {fmt(s["days"][peak])}.')
        else:
            body=pick('В этот же день был пик сообщений.','Prompts peaked on the same day.')
        add(pick('Сообщения','Prompts'),fmt(total))
        if calls:add(pick('Вызовы инструментов','Tool calls'),fmt(calls))
        foot=pick('Первые сообщения в самых насыщенных сессиях','First prompts in selected busy sessions')
        for t in r['busiest']['timeline']:
            tags.append(t['time']+' '+NAMES[t['source']])
    elif scene=='terminal':
        tools=sum(a.get('tools',0) for a in agents.values());prompts=sum(r['native_turns'].values())
        cmds=best_commands(agents)
        if not tools or not prompts:return
        hero=fmt(tools);unit=pick('вызовов инструментов','tool calls')
        kicker=pick('Твой терминал','Your terminal')
        title=pick('Что на репите?','On repeat.') if cmds else pick('От слов к делу.','From words to tools.')
        ratio=f'{tools/prompts:.1f}'
        calls=(form(int(ratio[:-2]),'вызов','вызова','вызовов') if ratio.endswith('.0') else 'вызова')
        local=ratio.removesuffix('.0').replace('.',',')
        body=pick(f'Промптов: {fmt(prompts)}. В среднем {local} {calls} на промпт.',
                  f'{fmt(prompts)} prompts. {ratio} calls per prompt.')
        for name,n in cmds[:5]:add(name,fmt(n),n)
        if cmds:
            sources=' + '.join(NAMES[k] for k,v in agents.items() if any(c!='other' for c in v.get('commands',{})))
            tags=[pick('Команды: ','Commands: ')+sources]
            foot=pick('Вызовы по категориям: ','Calls by category: ')+', '.join(k+' ×'+fmt(v) for k,v in ranked(combined(agents,'categories'),9))
        else:
            for name,n in ranked(combined(agents,'categories')):add(name,fmt(n),n)
    elif scene=='waiting':
        t=x.get('activity',{})
        if not t.get('union_ms'):return
        hero=_duration(t['union_ms'],ru)
        unit=pick('активности по событиям','of estimated agent activity')
        kicker=pick('Пока ты ждал','While you waited')
        title=pick('Сколько шла работа?','How long did it take?')
        if t['overlap_ms']:
            over=_duration(t['overlap_ms'],ru)
            body=pick(f'Из-за параллельной работы простая сумма дала бы на {over} больше.',
                      f'Overlapping answers would have added {over} to the clock.')
        else:
            body=pick('От сообщения до действий агента.','From a prompt to the work that followed.')
        add(pick('Самый длинный отрезок','Longest stretch'),_duration(t['span_ms'],ru))
        for key in ('claude','codex','antigravity'):
            effort=agents[key].get('effort')
            if not effort:continue
            fast=ranked(effort)
            names=[k for k,n in fast if n==fast[0][1]]
            if len(names)==1:
                add(NAMES[key]+pick(' · топ effort',' · top effort'),names[0]+' ×'+fmt(fast[0][1]))
            else:add(NAMES[key]+pick(' · топ effort',' · top effort'),pick('ничья','tie'))
        foot=pick('Оценка по событиям. Не таймер модели и не личное время ожидания.',
                  'Event-based estimate, not model runtime or a measure of your wait.')
    elif scene=='price':
        receipt=x.get('receipt')
        clause=r['estimate']['agents']['claude'];paid=clause['priced']
        if not receipt and not paid:return
        models={k:v['usd_micros'] for k,v in clause['models'].items()}
        amount=money(sum(models.values())) if paid and sum(models.values()) else '< $0.01'
        count=fmt(paid)+' / '+fmt(paid+clause['excluded'])
        if receipt:
            hero=money(Decimal(receipt['cents'])*10000)
            kicker=pick('Расходы API','API cost report')
            title=pick('По отчёту Anthropic.','Reported by Anthropic.')
            unit=pick('API организации · не подписка','Organization API · not a subscription')
            body=receipt['start']+' – '+receipt['end']+'. '+pick('Это расходы организации, не только этих диалогов.',
                                                              'Organization costs, not just these sessions.')
            add(pick('Дней в отчёте','Days reported'),fmt(receipt['days']))
            if paid:
                add(pick('Отдельно: эквивалент Claude Code','Separate Claude Code equivalent'),amount)
                tags=[count+' · '+PRICE_AS_OF]
            foot=pick('Суммы не складываются.','Never add the amounts.')
        else:
            hero=amount
            kicker=pick('Эквивалент API','API equivalent')
            title=pick('А если по счётчику?','What if it ran on a meter?')
            unit=pick('Claude Code · оценка по прайсу','Claude Code · list price estimate')
            body=pick('Только часть токенов. Это не счёт и не цена подписки.',
                      'Partial token coverage. Not a bill or subscription price.')
            for model,value in ranked(models,4):
                short=re.sub(r'-(\d)-(\d)$',r' \1.\2',model.removeprefix('claude-').capitalize()).replace('-',' ')
                add(short,money(value) if value else '< $0.01',value)
            tags=[pick('Записи: ','Records: ')+count,PRICE_AS_OF]
            foot=pick('Частичная оценка, не счёт и не расходы на подписку. Без Codex и Antigravity.',
                      'Partial list estimate, not a bill or subscription spend. Codex and Antigravity excluded.')
    elif scene=='artifacts':
        observed=x.get('code',{})
        if not observed.get('changes'):return
        hero='+'+fmt(observed['added']);unit='−'+fmt(observed['removed'])
        kicker=pick('Строки кода','Code changes')
        title=pick('Сколько написано?','How much was written?')
        body=pick('Строки в подтверждённых правках Claude Code. Один и тот же файл мог меняться много раз.',
                  'Lines in confirmed Claude Code edits. A file can change more than once.')
        add(pick('Правки кода','Source changes'),fmt(observed['changes']))
        if observed['created']:add(pick('Создания файлов','File creations'),fmt(observed['created']))
        foot=pick('Доступные вызовы Edit и Write: ','Observed Edit and Write calls: ')+fmt(observed['candidates'])
    elif scene=='toolkit':
        skill=x.get('skills',{})
        total=skill.get('confirmed',0)+skill.get('soft',0)
        if not total:return
        soft=skill.get('soft',0)
        hero=fmt(total)
        unit=(pick('вызовов и чтений скиллов','skill calls & reads') if soft else
              pick('подтверждённых запусков','confirmed activations'))
        kicker=pick('Скиллы','Skills')
        title=pick('Кто в основе?','The starting lineup.')
        sources=skill.get('by_source')
        if sources:
            who=' · '.join(NAMES[k] for k in ('claude','codex','antigravity') if sources.get(k))
            body=pick(f'Разных скиллов ({who}): ',f'Distinct skills ({who}): ')+fmt(skill['distinct'])+'.'
        else:
            body=pick('В Claude Code в дело пошли разные скиллы: ','Distinct Claude Code skills: ')+fmt(skill['distinct'])+'.'
        for name,n in ranked(skill['leaders']):add(name,fmt(n),n)
    else:return
    return (kicker,title,body),(hero,unit,rows,tags,foot)


def evidence(s,ru):
    x=s.get('_atlas',{})
    tr=x.get('activity',{})
    intro=('Календарь: от первой до последней местной даты с сообщениями. Серия — последовательные даты с сообщениями; пауза — только пустые даты между двумя активными. Неполные края не считаются паузой. Ничья: более раннее начало. Самый загруженный день определяется по числу разных сессий с сообщениями за местную дату, при равенстве — по сообщениям, затем вызовам, затем по более ранней дате. Сессия может попасть в несколько дней. Для сравнительного пика сообщений берётся первая дата с максимумом. На ленте дня — до четырёх сессий с наибольшим числом вызовов, затем сообщений, по первой реплике дня. Команды: только разрешённые имена из первой строки, без аргументов. Сегменты цепочек учитываются отдельно. Это вызовы, а не доказательство успеха.'
           if ru else 'Calendar: first to last local prompt dates. The longest streak counts consecutive active dates; gaps count only empty dates between active dates. Earliest run wins a tie. Busiest date: most distinct sessions with prompts, then prompts, then tool calls, then earliest date. One session can appear on multiple dates. Prompt peak ties go to the earlier date. The timeline samples up to four sessions by calls, then prompts, showing first prompt time. Commands use only allowlisted first-line executable names. Each chain segment counts separately. Not proof of success.')
    lines=[intro]
    if tr.get('union_ms'):
        lines.append('Активность агентов: от пользовательской реплики к событиям инструмента или ответа и между такими событиями в одной сессии, только положительные отрезки до 10 минут. Через прерывание, новую реплику или длинную паузу отрезок не проводится. Все интервалы объединены на одной шкале; совпадающие мгновения учтены один раз. Внутри могут быть сетевые и инструментальные задержки. Это не время вычислений модели и не измерение ожидания человека. Effort — наиболее частая записанная метка отдельно у каждого агента: у Claude Code на идентификатор ответа, у Codex на контекст хода. Не выводится из текста.'
                     if ru else 'Agent activity is the union across sessions of positive intervals up to 10 minutes from a prompt to observed reply/tool events and between such events. No bridging stops, long gaps or new prompts. May include network and tool latency. Not model runtime or time a person waited. Effort is the most frequent explicit label per source, per response for Claude Code and per turn context for Codex.')
    c=x.get('code',{})
    if c.get('changes'):
        lines.append((f"Код: {c['changes']} наблюдаемых правок из {c['candidates']} вызовов Edit/Write в Claude Code. Только успешный результат с тем же ID, строки +/− в structuredPatch или строки созданного файла. Учитываем исходные расширения из atlas.EXT; не включаем обычные документы, данные, конфигурации и известные каталоги сборки. Убираем одинаковые ID и совпадающие отпечатки пути и правки. Разные правки могут вновь менять те же строки. Это объём наблюдаемых изменений, включая комментарии и пустые строки, а не итоговый код в Git."
                      if ru else f"Code: {c['changes']} confirmed changes from {c['candidates']} Claude Code edit/write calls. Match successful results by ID, count patch +/- lines or lines of created source files, restrict extensions to atlas.EXT, deduplicate identical changes on the same target. Gross activity including comments and whitespace, not net Git growth."))
    sk=x.get('skills',{})
    sk_total=sk.get('confirmed',0)+sk.get('soft',0)
    if sk_total:
        soft=sk.get('soft',0)
        if soft:
            from signal_cards import NAMES
            sources=sk.get('by_source',{})
            who=', '.join(NAMES[k] for k in ('claude','codex','antigravity') if sources.get(k))
            parts=[]
            if sk.get('confirmed'):
                parts.append(f"{sk['confirmed']} подтверждённых вызовов Skill в Claude Code" if ru else
                             f"{sk['confirmed']} confirmed Claude Code Skill calls")
            parts.append(f"{soft} чтений SKILL.md / вызовов ({who})" if ru else
                         f"{soft} SKILL.md reads / skill calls ({who})")
            lines.append((f"Скиллы: {sk_total} ({' + '.join(parts)}). Для мягких чтений исключены сессии, где этот же SKILL.md редактировался. Упоминания в тексте и установки не учитываются."
                          if ru else f"Skills: {sk_total} ({' + '.join(parts)}). Soft SKILL.md reads exclude sessions that edited that same SKILL.md. No text mentions or installs."))
        else:
            tried=s['rpg']['agents']['claude']['skill_runs']
            lines.append((f"Скиллы: {sk['confirmed']} из {tried} вызовов Skill в Claude Code. Идентификатор вызова, метка запуска и допустимое имя должны совпасть. Повторный ответ не добавляет запуск. Упоминания, установки и одни только попытки не учитываются."
                          if ru else f"Skills: {sk['confirmed']} of {tried} Claude Code Skill calls with matching result, activation marker and safe identifier. No mentions, installs or mere attempts."))
    v=s['rpg']['estimate']['agents']['claude']
    if v['priced']:
        lines.append((f"Эквивалент: Claude Code, {v['priced']} записей с тарифом, {v['excluded']} исключено. Стандартные глобальные цены Anthropic на {PRICE_AS_OF}: вход, запись в кэш на 5 минут и 1 час, чтение из кэша, выход. Противоречивые счётчики, неизвестные сроки записи, модели и явно нестандартные режимы исключены. Если режим не указан, применяется обычный прайс для сравнения. Отдельная плата за инструменты, налоги, скидки, подписки, Codex и Antigravity не учтены. Эквивалент не означает оплату. "
                      if ru else f"Claude Code equivalent: {v['priced']} priced, {v['excluded']} excluded. Global Standard rates as of {PRICE_AS_OF}: fresh input, five-minute and hourly cache writes, cache reads and output. Skip conflicts, unknown models, unknown cache splits and explicit nonstandard modes. Missing mode assumes Standard for comparison. No tools, tax, discounts, subscriptions, Codex or Antigravity. Not a payment. ")+PRICE_SOURCE)
    if x.get('receipt'):
        lines.append(('Отчёт API организации: только отдельно проверенный локальный отчёт Anthropic за указанные дни, без Priority Tier. Это не платёж за подписку и не расчёт по сессиям. Не складывать с эквивалентом.'
                      if ru else 'Organization API report: only separately verified Anthropic cost-report days. Excludes Priority Tier. Not subscription payments or session estimates. Never add to the list equivalent.'))
    return '\n\n'.join(lines)


def day_graph(s,year,ru):
    r=s['rpg'];idx=r['busiest']['index'];peak=r['daily'][idx][0]
    active=[j for j,n in enumerate(s['days']) if n]
    # The observed fortnight centred on the record. Empty dates remain empty.
    a=max(active[0],idx-7);b=min(active[-1],idx+7)
    bars=[]
    for j in range(a,b+1):
        n=r['daily'][j][0];stamp=date_label(year,j,ru)
        bars.append(f'<i data-sessions="{n}" title="{stamp}: {n}" style="--v:{n/peak:.4%};--j:{j-a}"'+
                    (' class="record"' if j==idx else '')+'></i>')
    label='Сессии по дням' if ru else 'Sessions by date'
    note=' · '.join(date_label(year,j,ru)+': '+str(r['daily'][j][0]) for j in range(a,b+1))
    return (f'<div class="day-spectrum" role="img" aria-label="{label} · {note}"><div>{"".join(bars)}</div>'
            f'<span>{date_label(year,a,ru)}</span><b>{label}</b><span>{date_label(year,b,ru)}</span></div>')


def marks(scene,s,year,ru):
    if scene=='busiest':return day_graph(s,year,ru)
    if scene=='waiting' and s.get('_atlas'):
        t=s['_atlas']['activity'];u,o=t['union_ms'],t['overlap_ms']
        if u:
            return f'<div class="union-track" aria-hidden="true"><i style="width:{u/(o+u):.4%}"></i></div>'
    if scene=='artifacts' and s.get('_atlas'):
        c=s['_atlas']['code'];a,r=c['added'],c['removed']
        if a+r:
            return f'<div class="diff-track" aria-hidden="true"><i style="width:{a/(a+r):.4%}"></i></div>'
    return ''


def skill_detail(signal,ru):
    from signal_cards import NAMES
    x=signal.get('_atlas',{}).get('skills')
    k=(x.get('confirmed',0)+x.get('soft',0)) if x else 0
    if not k:
        raise ValueError('No verified skill activations for a ranking')
    n=x['distinct'];soft=x.get('soft',0)
    sources=x.get('by_source')
    who=' · '.join(NAMES[s] for s in ('claude','codex','antigravity') if sources.get(s)) if sources else 'Claude Code'
    if soft:
        summary=(f'{who} · {k} вызовов и чтений скиллов. Разных скиллов: {n}.' if ru else
                 f'{who} · {k} skill activations & reads across {n} skills.')
        label=f'{k} {form(k,"вызов","вызова","вызовов")}. Что в топе?' if ru else f'{k} skill calls. Most used?'
    else:
        summary=(f'Claude Code · {k} подтверждённых запусков. Разных скиллов: {n}.' if ru else
                 f'Claude Code · {k} confirmed activations across {n} skills.')
        label=f'{k} {form(k,"запуск","запуска","запусков")}. Что в топе?' if ru else f'{k} activations. Most used?'
    ranking='\n'.join(f'{i}. {name}  ×{count}' for i,(name,count) in enumerate(
        sorted(x['leaders'].items(),key=lambda row:(-row[1],row[0])),1))
    return dict(mode='receipt',label=label,sections=[dict(title=summary,text=ranking)])


def skill_recap(signal,ru):
    from signal_cards import _number, NAMES
    x=signal.get('_atlas',{}).get('skills')
    k=(x.get('confirmed',0)+x.get('soft',0)) if x else 0
    if not k:
        raise ValueError('No verified skill activations for a ranking')
    n=x['distinct'];soft=x.get('soft',0)
    fmt=lambda v:_number(v,ru)
    leaders=sorted(x['leaders'].items(),key=lambda row:(-row[1],row[0]))[:5]
    top=max(1,leaders[0][1]) if leaders else 1
    sources=x.get('by_source')
    who=' · '.join(NAMES[s] for s in ('claude','codex','antigravity') if sources.get(s)) if sources else 'Claude Code'
    if soft:
        meta=(f'{form(k,"вызов","вызова","вызовов")} · {fmt(n)} {form(n,"разный скилл","разных скилла","разных скиллов")} · {who}'
              if ru else f'{"call" if k==1 else "calls"} · {fmt(n)} {"skill" if n==1 else "skills"} · {who}')
    else:
        meta=(f'{form(k,"запуск","запуска","запусков")} · {fmt(n)} {form(n,"разный скилл","разных скилла","разных скиллов")} · Claude Code'
              if ru else f'{"activation" if k==1 else "activations"} · {fmt(n)} {"skill" if n==1 else "skills"} · Claude Code')
    return dict(count=fmt(k),meta=meta,
                rows=[(name,fmt(count),count/top) for name,count in leaders])


def skill_recap_markup(recap):
    if not recap:
        return ''
    items=''.join(
        f'<li style="--j:{j};--fill:{fill:.4f}"><em aria-hidden="true">{j+1}</em>'
        f'<span>{E(name)}</span><b>×{E(count)}</b><i aria-hidden="true"></i></li>'
        for j,(name,count,fill) in enumerate(recap['rows']))
    return (f'<aside class="skill-recap"><p class="skill-recap-head">'
            f'<strong>{E(recap["count"])}</strong><span>{E(recap["meta"])}</span></p>'
            f'<ol class="skill-recap-list">{items}</ol></aside>')


def skill_recap_markdown(recap):
    if not recap:
        return []
    head=f'**{recap["count"]}** · {recap["meta"]}'
    rows='\n'.join(f'{j}. {name}  ×{count}' for j,(name,count,_) in enumerate(recap['rows'],1))
    return [head,rows]


def months(readings,year,peak,ru,slider):
    """The compact heatmap displays real days, not one repeated month-level value."""
    from collections import defaultdict
    active=[i for i,(_,n) in enumerate(readings) if n]
    if not active:return
    day=lambda i:date(year,1,1)+timedelta(days=i)
    if day(active[-1]).month-day(active[0]).month not in (3,4,5):return
    s,e=active[0],active[-1]
    groups=defaultdict(list)
    maximum=readings[peak][1]
    for i in range(s,e+1):
        d=day(i);stamp,n=readings[i]
        q=0 if not n else 1+int(4*(n/maximum)**.5)
        first=''
        if i==s:
            groups[d.month].append('<u aria-hidden="true"></u>'*(day(i-d.day+1).weekday()+d.day-1))
        groups[d.month].append(f'<i data-bin="{n}" data-stamp="{stamp}" title="{stamp}: {n}" class="bin q{q}{" picked" if i==peak else ""}"{first}>{d.day}</i>')
    labels=('Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек' if ru else
            'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec').split()
    tiles=''.join(f'<div class="month-raster" style="--offset:{date(year,m,1).weekday()+1};--order:{j}">'
                  f'<strong>{labels[m-1]}</strong><div>{"".join(cells)}</div></div>'
                  for j,(m,cells) in enumerate(groups.items()))
    return (f'<figure class="signal-visual month-field measure-days" style="--months:{len(groups)}">'
            f'<div class="month-quilt">{tiles}</div>{slider(readings[s:e+1],peak-s,ru)}</figure>')

def code_detail(s,ru):
    """Fold verified source edits into a terminal reveal only when there is no separate chapter."""
    from signal_cards import _number
    c=s['_atlas']['code']
    fmt=lambda n:_number(n,ru)
    pair='+'+fmt(c['added'])+' / −'+fmt(c['removed'])
    label='Сколько строк кода?' if ru else 'How many lines of code?'
    text=(f"Подтверждённых правок: {fmt(c['changes'])}. Это строки, добавленные и удалённые в ходе работы. Один и тот же файл мог меняться несколько раз."
          if ru else f"{fmt(c['changes'])} confirmed edits. Gross lines added and removed. The same file can change more than once.")
    return dict(mode='receipt',label=label,sections=[dict(title='Claude Code · '+pair,text=text)])
