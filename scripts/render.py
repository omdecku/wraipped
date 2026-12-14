#!/usr/bin/env python3
"""Render a portable, offline story; static content works without JavaScript."""
import archetypes as crest
import argparse, html, json, re, base64, sys
from pathlib import Path
from meme_review import verified_meme_count
from edition_art import woff, plate_markup, bind_prints
from stats_snapshot import verified_stats
from layout_flow import bind_comparison, comparison_scene, comparison_markdown, check_pacing, color_direction
from insight_views import SCENES, bind_signal, signal_scene, signal_markdown

E=html.escape

CATALOG=json.loads((Path(__file__).resolve().parents[1]/'assets/memes.json').read_text())

def meme_entry(meme):
    key = meme['template']
    if key == 'signal_spin':
        return {'name': 'Spin Cycle · WRAIPPED', 'url': '', 'mode': 'comic'}
    if key in CATALOG:
        return CATALOG[key]
    match = re.fullmatch(r'imgflip_([1-9][0-9]{0,9})', key)
    name = meme.get('name')
    if not match or not isinstance(name,str) or not 1 <= len(name.strip()) <= 100 or not name.isprintable():
        raise ValueError('Expected a known template or imgflip_ID with a public name')
    return {'name':name, 'url':'https://imgflip.com/memetemplate/'+match[1], 'mode':'reaction'}


def meme_markup(c, meme_dir, online):
    m=c['meme']; key=m['template']; entry=meme_entry(m); mode=entry['mode']; captions=m['captions']; src=''
    if key == 'signal_spin':
        # Fixed, original artwork. No supplied SVG or rendered caption may enter the public canvas.
        art=(Path(__file__).resolve().parents[1]/'assets/images/demo-spin.svg').read_bytes()
        src='data:image/svg+xml;base64,'+base64.b64encode(art).decode('ascii')
    f=meme_dir/(key+'.jpg') if meme_dir and key != 'signal_spin' else None
    if key in CATALOG and (not f or not f.is_file()):
        f=Path(__file__).resolve().parents[1]/'assets/memes'/(key+'.jpg')
    if f and f.is_file():
        raw=f.read_bytes()
        if len(raw)<=5_000_000 and raw.startswith(b'\xff\xd8\xff') and raw.endswith(b'\xff\xd9'):
            src='data:image/jpeg;base64,'+base64.b64encode(raw).decode('ascii')
    if not src and key not in CATALOG:
        raise ValueError(f'Missing or invalid template {key}. Select another verified image or use a text card.')
    if not src and online: src=entry['url']
    caption=''.join(f'<p class="meme-caption cap-{j}">{E(t)}</p>' for j,t in enumerate(captions))
    photo=''
    if src:
        image=f'<img src="{E(src)}" alt="{E(entry["name"])}" referrerpolicy="no-referrer" class="meme-photo">'
        if key=='drake':
            # Present the two reactions side by side, skipping the blank writing area.
            photo=f'<div class="reactions"><span>{image}</span><span aria-hidden="true">{image}</span></div>'
        else:
            photo=image
    return (f'<figure class="meme-frame meme-{mode} template-{key}">{photo}'
            f'<figcaption>{caption}</figcaption></figure>')


def details_markup(c):
    d=c.get('detail')
    if not d: return ''
    mode=d.get('mode','receipt')
    sections=''.join(f'<section class="detail-part" style="--step:{j}"><h2>{E(x["title"])}</h2><p>{E(x["text"])}</p></section>' for j,x in enumerate(d['sections']))
    if c.get('layout')=='cycle' and c.get('metric_id')=='sessions':
        return ''
    if c.get('layout')=='cycle' and mode!='reveal':
        return f'<aside class="inline-detail"><p class="inline-detail-head">{E(d["label"])}</p><div class="detail-content">{sections}</div></aside>'
    return f'<details class="deep-dive dive-{mode}"><summary><span class="dive-icon" aria-hidden="true">{"?" if mode=="reveal" else "↳" if mode=="receipt" else "!"}</span><span>{E(d["label"])}</span><span class="dive-plus" aria-hidden="true">+</span></summary><div class="detail-content">{sections}</div></details>'

def activity_data(stats, year, ru):
    """Only collector aggregates, never prose, paths or private session records."""
    import calendar
    from datetime import date
    from fractions import Fraction
    if stats.get('year') != year or stats.get('time_basis') != 'UTC':
        raise ValueError('Activity requires same-year UTC data')
    start, end = [date.fromisoformat(x[:10]) for x in stats['date_range']]
    months = stats['monthly_user_turns']
    total, active, sessions = [stats[k] for k in ('user_turns', 'active_days', 'sessions_with_user_turns')]
    keys = [f'{year}-{m:02}' for m in range(start.month, end.month + 1)]
    if not (start.year == end.year == year and start <= end and
            all(type(v) is int and v > 0 for v in (total,active,sessions)) and
            sessions <= total and active <= min(total, (end-start).days+1) and
            set(months) <= set(keys) and months.get(keys[0]) and months.get(keys[-1]) and
            all(type(v) is int and v >= 0 for v in months.values()) and sum(months.values()) == total):
        raise ValueError('Inconsistent activity aggregates')
    return activity_presentation(start, end, months, total, active, sessions, ru,
                                 bool(stats.get('synthetic_demo')))


def activity_presentation(start, end, months, total, active, sessions, ru, sample=False):
    """Display layer shared with explicitly pinned, aggregate-only reprints."""
    import calendar
    from fractions import Fraction
    year = start.year
    keys = [f'{year}-{m:02}' for m in range(start.month, end.month + 1)]
    if not (end.year == year and start <= end and sum(months.values())==total and total>0
            and all(type(v) is int and v>=0 for v in months.values())
            and set(months)<=set(keys) and 0<active<=min(total,(end-start).days+1)
            and 0<sessions<=total):
        raise ValueError('Unusable publication totals')
    def decimal(n,d):
        # Round to nearest tenth (half up), including values like 603 / 12.
        q = (20*n+d)//(2*d)
        return str(q//10)+(',' if ru else '.')+str(q%10)
    def num(n):
        return f'{n:,}'.replace(',', '\u202f' if ru else ',')
    labels = ('янв фев мар апр май июн июл авг сен окт ноя дек' if ru else
              'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec').split()
    def stamp(day):
        return f'{day.day} {labels[day.month-1]}' if ru else f'{labels[day.month-1]} {day.day}'
    rows = []
    for m,key in enumerate(keys,start.month):
        first = start.day if m==start.month else 1
        last = end.day if m==end.month else calendar.monthrange(year,m)[1]
        rows.append((labels[m-1],months.get(key,0),last-first+1))
    top = max(rows, key=lambda x:x[1])
    fast = max(rows, key=lambda x:Fraction(x[1],x[2]))
    values = [(name, num(n), decimal(n,d), n/top[1], n*fast[2]/(d*fast[1])) for name,n,d in rows]
    metrics = [(num(sessions), 'сессий' if ru else 'sessions'),
               (num(active), 'активных дней' if ru else 'active days'),
               (decimal(total,active), 'сообщений за активный день' if ru else 'messages per active day')]
    names=('Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь' if ru else
           'January February March April May June July August September October November December').split()
    peak_label=names[labels.index(top[0])]
    return dict(total=num(total), metrics=metrics, values=values, peak_label=peak_label,
                range=f'{stamp(start)} – {stamp(end)} {year}',
                share=f'{top[0].capitalize()} · {decimal(top[1]*100,total)}% '+('всех сообщений' if ru else 'of all messages'),
                modes=['За месяц','В день'] if ru else ['Monthly','Per day'],
                note='Среднее за календарный день в указанном периоде' if ru else 'Average per calendar day in the date range',
                demo=('Демо · Синтетические данные' if ru else 'Demo · Synthetic data') if sample else '')


def peak_markup(a,ru):
    """One volume peak and its own rate, not the independent peak of daily rates."""
    name,n,rate,_,_=max(a['values'],key=lambda x:x[3])
    month=a.get('peak_label',name.capitalize())
    label=('Пик' if ru else 'Peak')+' · '+month
    denominator='в среднем за календарный день' if ru else 'on average per calendar day'
    return (f'<dl class="pulse-peak"><dt>{E(label)}</dt>'
            f'<dd><strong>{E(n)}</strong></dd>'
            f'<dd><b>{E(rate)}</b> <span>{denominator}</span></dd></dl>')


def activity_scene(card, title, body, ru=False):
    a=card['_activity']
    hero=f'<div class="pulse-total" style="--digits:{len(a["total"])}">{a["total"]}</div>'
    facts=''.join(f'<div style="--j:{j}"><dt>{label}</dt><dd>{v}</dd></div>' for j,(v,label) in enumerate(a['metrics']))
    left=f'<div class="copy">{title}{hero}{peak_markup(a,ru)}<dl class="pulse-facts">{facts}</dl></div>'
    controls=''.join(f'<button type="button" aria-pressed="{str(j==0).lower()}">{name}</button>' for j,name in enumerate(a['modes']))
    chart=[]
    for j,(name,n,avg,h,r) in enumerate(a['values']):
        chart.append(f'<li style="--j:{j};--sum:{h:.7f};--rate:{r:.7f}" data-peak="{int(h==1)}{int(r==1)}">'
                     f'<span class="pulse-name">{name}</span><div class="pulse-bar" aria-hidden="true"></div>'
                     f'<b><span>{n}</span><span>{avg}</span></b></li>')
    static_label=' · '.join(a['modes'])
    right=(f'<figure class="pulse-chart" data-mode="0"><figcaption>{a["range"]}<noscript><br>{static_label}</noscript></figcaption>'
           f'<div class="pulse-tools"><div>{controls}</div><span>{a["share"]}</span></div>'
           f'<ol class="pulse-series{" long-series" if len(chart)>6 else ""}" aria-live="polite">{"".join(chart)}</ol>'
           f'<small>{a["demo"]}</small></figure>')
    return left+right


# A closed vocabulary of ten route marks, in chronological order only (first 5 preserved for <=5 eras).
ERA_STATIONS=(
    ('burst','M12 0C13.3 7 17 10.7 24 12C17 13.3 13.3 17 12 24C10.7 17 7 13.3 0 12C7 10.7 10.7 7 12 0Z'),
    ('diamond','M12 0 24 12 12 24 0 12Z'),
    ('orbit','M12 1a11 11 0 1 0 0 22 11 11 0 1 0 0-22M12 7a5 5 0 1 0 0 10 5 5 0 1 0 0-10'),
    ('cross','M8 1H16V8H23V16H16V23H8V16H1V8H8Z'),
    ('pulse','M1 9H6V15H1ZM9 2H15V22H9ZM18 6H23V18H18Z'),
    ('hex','M12 1 22 6.8V17.2L12 23 2 17.2V6.8Z'),
    ('prism','M12 2 23 21H1Z'),
    ('hourglass','M3 2H21L14.2 12 21 22H3L9.8 12Z'),
    ('quad','M2 2H10V10H2ZM14 2H22V10H14ZM2 14H10V22H2ZM14 14H22V22H14Z'),
    ('frame','M12 1 23 12 12 23 1 12ZM12 6.5 6.5 12 12 17.5 17.5 12Z'),
)


def ranking(items, layout):
    if layout=='quiz':
        rows=''.join(f'<li><span>{E(str(it["label"]))}</span><strong>{E(str(it["value"]))}</strong></li>'
                     for it in items)
        return f'<ul class="quiz-options">{rows}</ul>'
    if layout=='eras':
        if 'value' not in items[0]:
            rows=''.join(f'<div style="--i:{i}"><dt>{E(it["period"])}</dt><dd>{E(it["label"]).replace(" · ", "&nbsp;· ")}</dd></div>'
                         for i,it in enumerate(items))
            return f'<dl class="project-calendar">{rows}</dl>'
        rows=[]
        two_rows = len(items) > 6
        cols = (len(items) + 1) // 2 if two_rows else len(items)
        for j,it in enumerate(items,1):
            station,path=ERA_STATIONS[(j-1)%len(ERA_STATIONS)]
            if two_rows:
                row_idx = 1 if j <= cols else 2
                col_idx = j if j <= cols else j - cols
                end_attr = ' data-row-end="1"' if col_idx == cols or j == len(items) else ''
                style = f'--era-row:{row_idx};--era-col:{col_idx};--era-idx:{j}'
            else:
                end_attr = ''
                style = f'--era-col:{j}'
            if ' · ' in it['label']:
                proj_name, proj_meta = it['label'].split(' · ', 1)
                proj_html = f'{E(proj_name)} <span class="era-sessions">{E(proj_meta)}</span>'
            else:
                proj_html = E(it['label'])
            rows.append(f'<li style="{style}" data-station="{station}"{end_attr}><div class="era-heading">'
                        f'<span class="era-period">{E(it["period"])}</span>'
                        f'<strong class="era-project">{proj_html}</strong></div>'
                        '<span class="era-marker" aria-hidden="true">'
                        f'<svg viewBox="0 0 24 24" focusable="false"><path fill-rule="evenodd" d="{path}"/></svg></span>'
                        f'<p class="era-description">{E(it["value"])}</p></li>')
        if two_rows:
            return f'<ol class="era-track" data-era-rows="2" style="--era-count:{len(rows)};--era-cols:{cols}">'+''.join(rows)+'</ol>'
        return f'<ol class="era-track" style="--era-count:{len(rows)}">'+''.join(rows)+'</ol>'
    rows=[]
    counts = layout == 'timeline' and items and all(type(it.get('value')) is int and it['value'] >= 0 for it in items)
    if counts:
        peak=max(it['value'] for it in items)
    for j,it in enumerate(items):
        label=E(str(it['label']))
        if counts:
            n=it['value']
            note=E(str(it.get('period','')))
            mark=' class="peak"' if n and n==peak else ''
            value=f'{n:,}'.replace(',', '\u202f')
            rows.append(f'<li{mark} style="--i:{j};--amount:{n/max(peak,1):.5f}">'
                        f'<span class="rankname">{label}<small>{note}</small></span>'
                        f'<span class="column" aria-hidden="true"></span><span class="rankvalue">{value}</span></li>')
            continue
        if layout=='duel' and '→' in label:
            left,right=label.split('→',1)
            label=f'<span>{left}</span><b>→</b><span>{right}</span>'
        value=E(str(it.get('value','')))
        bar=''
        if isinstance(it.get('weight'),(int,float)):
            width=max(0,min(100,float(it['weight'])))
            bar=f'<div class="rankbar" style="--w:{width:.1f}%"></div>'
        rows.append(f'<li style="--i:{j}"><span class="ordinal">{j+1:02}</span>'
                    f'<div class="rankname">{label}{bar}</div><span class="rankvalue">{value}</span></li>')
    return ('<ol class="ranking counts">' if counts else '<ol class="ranking">')+''.join(rows)+'</ol>'


def artwork(kind, layout, card):
    if card.get('meme'):
        return ''
    if kind=='metric' and layout=='cycle' and card.get('metric_id')=='sessions':
        return 'meadow'
    if kind=='metric':
        if layout=='cycle': return 'cycle'
        return 'monitor' if layout!='zero' and len(str(card.get('metric','')))<=9 else ''
    if kind=='quote':
        return 'phone' if layout=='prompt' else 'door'
    if kind=='rank':
        return {'':'files','timeline':'road','eras':'road','obsessions':'loop','awards':'trophy','meters':'brain'}.get(layout,'')
    if kind=='text':
        if layout=='poster':
            return {'?':'pointer','AI':'paper'}.get(str(card.get('symbol')), 'eye')
        return {'persona':'wizard','forecast':'eye','cycle':'cycle','achievement':'phone'}.get(layout,'')
    return ''


def story_body(card):
    body=card.get('body')
    if card.get('kind')=='text' and card.get('layout')=='obsessions':
        rows=''.join(f'<div><dt>{E(it["label"])}</dt><dd>{E(it["value"])}</dd></div>' for it in card['items'])
        lead=f'<p class="obsession-lead">{E(body)}</p>' if body else ''
        return lead+f'<dl class="obsession-notes">{rows}</dl>'
    if not body:
        return ''
    if card.get('metric_id') in {'one_word_prompts','most_repeated_short_prompt_count'}:
        match=re.search(r'«[^»\n]{1,80}»|“[^”\n]{1,80}”|"[^"\n]{1,80}"',body)
        if match:
            return (f'<p class="body reveal">{E(body[:match.start()])}'
                    f'<strong class="prompt-line">{E(match.group())}</strong>{E(body[match.end():])}</p>')
    return f'<p class="body reveal">{E(body)}</p>'


def slide(c,i,year,n,share=None,meme_dir=None,online=False,monitor=False,ru=False,*,press_total=None):
    k=c['kind']; layout=c.get('layout',''); layout=layout if layout in {'timeline','eras','duel','awards','persona','meme','poster','forecast','tracks','obsessions','achievement','quiz','cycle'} else ''; theme=i%6
    if c.get('layout')=='phrases':
        from copy_templates import phrase_scene
        return phrase_scene(c,i,ru)
    afterglow=c.get('visual')=='afterglow'
    rubric=f'<p class="story-rubric">{E(c["rubric"])}</p>' if c.get('rubric') else ''
    label=E(c['title'])
    if c.get('insights')=='heatmap' and '_signal' in c:
        from metric_captions import calendar_heading
        label=calendar_heading(c['title'],c['_signal'],year,ru)
    headline=f'<h1 class="headline reveal">{label}</h1>'
    title=(f'<h1 class="share-page-title">{E(c["title"])}</h1>' if k=='share' else
           f'<div class="story-heading">{rubric}{headline}</div>' if rubric else headline)
    caption=''
    if press_total is not None:
        from metric_captions import measured_caption
        caption=measured_caption(c,press_total,ru)
    body=caption or story_body(c)
    if '_comparison' in c:
        return comparison_scene(c['_comparison'],i,c['kicker'],title,body,details_markup(c),ru)
    if '_signal' in c:
        return signal_scene(c,year,i,title,body,details_markup(c),ru,hour_marks=bool(caption) and c['insights']=='rhythm')
    if '_activity' in c:
        scene=activity_scene(c,title,body,ru)
        return f'<section class="slide rank layout-activity theme-{theme}" data-index="{i}" aria-label="{E(c["kicker"])}"><div class="scene">{scene}</div></section>'
    if k=='rank' and layout in {'awards','obsessions'} and not c.get('meme'):
        entries=c.get('items',[])
        if layout=='awards' or (any(it.get('value') for it in entries) and not any('weight' in it for it in entries)):
            picture='trophy' if layout=='awards' else 'loop'
            rows=''.join(f'<li style="--i:{j}"><h2>{E(str(it["label"]))}</h2>'
                         f'<p>{E(str(it.get("value","")))}</p></li>' for j,it in enumerate(entries))
            return (f'<section class="slide collection art-{picture} theme-{theme}" data-index="{i}" aria-label="{E(c["kicker"])}">'
                    f'<div class="scene"><div class="copy">{title}{body}<ul>{rows}</ul>{details_markup(c)}</div>'
                    f'{plate_markup(picture)}</div></section>')
    if k=='cover':
        art=f'<div class="cover-art"><b>{year}</b><span>WR<span class="ai-in-word">AI</span>PPED.</span></div>'
    elif c.get('meme'):
        art=meme_markup(c,meme_dir,online)
    elif k=='rank':
        items=c.get('items',[])
        if not c.get('layout') and [it.get('label') for it in items] in (list('АБВ'),list('ABC')) and all(
                type(it.get('value')) is int for it in items):
            layout='quiz'
        if layout=='obsessions' and any(isinstance(it.get('weight'),(int,float)) for it in items):
            layout='meters'
        art=ranking(items,layout)
    elif k=='metric':
        metric=str(c.get("metric",""))
        if afterglow: layout='afterglow'
        elif metric=='0': layout='zero'
        digits=max(3,len(metric))
        value=E(metric)
        if re.fullmatch(r'[0-9]{10,}',metric):
            value=re.sub(r'(?<=[0-9])([0-9]{3})(?=(?:[0-9]{3})*$)',r'<span class="digit-group">\1</span>',metric)
            digits+=1
        art=f'<div class="metric-value" style="--digits:{digits}">{value}</div>'
    elif k=='quote':
        layout='prompt' if c.get('detail') else 'motto'
        art='<span class="glyph" aria-hidden="true">“</span>'
    elif k=='share':
        summary=''.join(f'<p>{E(r["label"])}: <b>{E(r["value"])}</b></p>' for r in (share or {}).get('metrics',[]))
        art=f'<div class="share-visual"><canvas id="shareCanvas" width="1080" height="1350" aria-label="Share card preview"></canvas><div class="share-static">{E((share or {}).get("title",c["title"]))}<br>{year} / AI WRAPPED{summary}<p>{E((share or {}).get("scope","")) if (share or {}).get("sample") else ""}</p></div></div>'
    else:
        symbol=E(str(c.get('symbol') or ''))
        art=f'<span class="glyph" aria-hidden="true">{symbol}</span>' if symbol else ''
    picture='' if afterglow else artwork(k,layout,c)
    if layout=='eras' and 'value' not in c['items'][0]:
        picture=''
        layout='calendar'
    if picture=='monitor' and not monitor:
        picture=''
        layout={'streak_days':'streak','quick_source_switches':'switches','one_word_prompts':'word'}.get(c.get('metric_id'),'number')
    if picture:
        plate=plate_markup(picture)
        if k=='metric' and picture in ('cycle','meadow'):
            hero=f'<div class="cycle-reading"><div class="metric-value" style="--digits:{len(metric)}">{E(metric)}</div></div>'
            title=title.replace(headline,hero+headline)
            art=plate
        elif k=='metric':
            size=min(21,104/max(1,len(metric)))
            art=plate_markup(picture,f'<div class="metric-value" style="font-size:{size:.2f}cqw">{E(metric)}</div>')
        elif k!='rank':
            art=plate
    controls='<div class="share-controls" id="shareControls"></div>' if k=='share' else ''
    density=' long' if len(c['title'])>66 else ''
    if c.get('meme') and layout!='meme':
        density+=' inline-meme'
    copy=f'<div class="copy">{title}{controls}{body}{details_markup(c)}</div>'
    if picture and k=='rank':
        copy=f'<div class="editorial">{plate}{copy}</div>'
    visual=f'<div class="visual">{art}</div>' if art else ''
    scene=f'{copy}{visual}'
    if not visual:
        density+=' prose'
    return f'<section class="slide {k}{density} theme-{theme} layout-{layout or "default"}{(" illustrated art-"+picture) if picture else ""}" data-index="{i}" aria-label="{E(c["kicker"])}"><div class="scene">{scene}</div></section>'

def markdown_story(data):
    """Render the same bound cards and optional details as the offline deck."""
    def plain(value):
        return re.sub(r'([\\`*_\[\]<>#|])', r'\\\1', str(value))

    lines = [f"# WRAIPPED {data['year']}"]
    for i, card in enumerate(data['cards'], 1):
        lines.append(f"## {i:02} · {plain(card['title'])}")
        if card.get('rubric'):
            lines.append('*'+plain(card['rubric'])+'*')
        if card.get('metric') is not None:
            lines.append(f"**{plain(card['metric'])}**")
        if card.get('body'):
            lines.append(plain(card['body']))
        if card['kind'] == 'share' and data.get('share'):
            share = data['share']
            for poster in (share, share.get('moments'), share.get('meme')):
                if not poster:
                    continue
                lines.append('### '+plain(poster['title']))
                if poster.get('subtitle'):
                    lines.append(plain(poster['subtitle']))
                if poster is share.get('meme'):
                    ref=meme_entry(poster)
                    lines.append(f"[{plain(ref['name'])}]({ref['url']})" if ref['url'] else plain(ref['name']))
                else:
                    lines.append('\n'.join(f"- {plain(row['label'])} — **{plain(row['value'])}**" for row in poster.get('metrics',[])))
            if share.get('signal'):
                lines.append('Archetype: **' + plain(share['signal'].get('archetype') or share['signal']['class_name']) + '**')
                lines.append(('Редкость: ' if data.get('language')=='ru' else 'Rarity: ') + share['signal']['rarity'].title())
            if share.get('echo'):
                position=next((j for j,c in enumerate(data['cards'],1)
                               if c.get('meme',{}).get('template')==share['echo']),None)
                ru=data.get('language')=='ru'
                if position is None:
                    label='Комикс выпуска: ' if ru else 'Story comic: '
                else:
                    label=('Графический ремикс мема из главы ' if ru else 'Meme redraw from chapter ')+f'{position:02} · '
                lines.append(label+plain(share['echo']))
            for field in ('scope','caption'):
                if share.get(field):
                    lines.append(plain(share[field]))
        if card.get('_comparison'):
            lines += comparison_markdown(card['_comparison'],data.get('language')=='ru')
        elif card.get('_signal'):
            lines += signal_markdown(card,data['year'],data.get('language')=='ru')
        elif card.get('_activity'):
            a=card['_activity']
            lines += [a['range']+' · **'+a['total']+'**', a['share'],
                      '\n'.join(f'- {v} · {label}' for v,label in a['metrics']),
                      '| | '+' | '.join(a['modes'])+' |\n|---|---:|---:|\n' +
                      '\n'.join(f'| {name} | {n} | {avg} |' for name,n,avg,_,_ in a['values']),a['note']]
            if a['demo']: lines.append(a['demo'])
        elif card.get('layout')=='eras':
            lines.append('\n'.join(f"- **{plain(row['period'])}** — {plain(row['label'])}" +
                                   (f" — {plain(row['value'])}" if 'value' in row else '') for row in card['items']))
        elif card.get('items'):
            lines.append('\n'.join(f"{n}. {plain(row['label'])}{' ('+plain(row['period'])+')' if row.get('period') else ''} — {plain(row.get('value',''))}" for n,row in enumerate(card['items'],1)))
        if card.get('meme'):
            meme = card['meme']
            ref=meme_entry(meme)
            lines.append(f"[{plain(ref['name'])}]({ref['url']})" if ref['url'] else plain(ref['name']))
            lines.append('\n'.join('> '+plain(t) for t in meme['captions']))
        for section in card.get('detail',{}).get('sections',[]):
            lines.extend(['### '+plain(section['title']), plain(section['text'])])
        if card.get('tag'):
            lines.append('*'+plain(card['tag'])+'*')
    lines.extend(['## '+('Источники и ограничения' if data.get('language')=='ru' else 'Sources and limitations'), plain(data['coverage'])])
    return '\n\n'.join(lines)+'\n'


def project_share(share):
    """Separate public schema; never forward editorial extras or the stats snapshot."""
    def fields(obj, names):
        return {key: obj[key] for key in names if key in obj}

    def approval(obj):
        for k in ('title','subtitle','caption','scope','label','archetype'):
            if k not in obj:
                continue
            value = obj[k]
            if not isinstance(value, str) or re.search(
                    r'(?i)(?:[A-Z]:[\\/]|/(?:Users|home)/|[\w.+-]+@[\w.-]+\.[a-z]{2,}|'
                    r'\b(?:sk-[\w-]{12,}|gh[pousr]_[\w]{15,}|Bearer\s+[\w.\-]{12,}|\d{7,12}:[\w-]{30,}))', value):
                raise ValueError('Unsafe public field; review the independent share copy')

    def poster(obj):
        approval(obj)
        for metric in obj.get('metrics', []):
            approval(metric)
        row = fields(obj, ('title', 'subtitle'))
        if 'metrics' in obj:
            row['metrics'] = [fields(r, ('metric_id', 'label', 'value')) for r in obj['metrics']]
        return row

    result = poster(share)
    result.update(fields(share, ('caption', 'sample', 'scope', 'collectibles')))
    if 'signal' in share:
        approval(share['signal'])
        result['signal']=crest.validate_projected(share['signal'])
    if 'echo' in share:
        result['echo']=crest.reviewed_echo(share['echo'])
    if share.get('moments'):
        result['moments'] = poster(share['moments'])
    if share.get('meme'):
        approval(share['meme'])
        result['meme'] = fields(share['meme'], ('template', 'name', 'title', 'subtitle', 'cleared'))
    return result


def player_payload(story, *, comic_first=False):
    # Text lives in static markup. The enhanced player only needs these fields.
    result = {k: story[k] for k in ('year', 'language', 'share') if k in story}
    if 'ui' in story:
        keys = ('next','again','prev','pause','play','menu','close','sources','download','copy',
                'post','share','copied','saved','noShare','caption','fail','sharePageTitle')
        result['ui'] = {k: v for k,v in story['ui'].items() if k in keys and isinstance(v,str)}
    if comic_first:
        result['comicFirst']=True  # Presentation only; never read from editorial JSON.
    if 'meme' in result.get('share',{}):
        result['share'] = dict(result['share'])
        result['share']['meme'] = {k:v for k,v in result['share']['meme'].items() if k != 'name'}
    result['cards'] = []
    for c in story['cards']:
        row = {k: c[k] for k in ('kind', 'kicker', 'title', 'body', 'insights', 'layout',
                                  'metric_id', 'metric', 'rubric', 'visual') if k in c}
        if 'items' in c:
            row['items'] = [{k: entry[k] for k in ('label', 'value') if k in entry}
                            for entry in c['items']]
        if c.get('detail'):
            row['detail'] = {'mode': c['detail'].get('mode', 'receipt')}
        result['cards'].append(row)
    return result


def check_quiz(cards):
    for i, card in enumerate(cards):
        if card.get('layout') != 'quiz':
            continue
        options = card.get('items') or []
        answer = cards[i+1] if i+1 < len(cards) else {}
        if not (card['kind'] == 'rank' and not card.get('meme') and len(options)==3
                and all(isinstance(row, dict) and isinstance(row.get('label'),str)
                        and type(row.get('value')) is int and row['value']>=0 for row in options)
                and len({row['value'] for row in options})==3 and answer.get('metric_id')
                and any(str(row['value'])==answer.get('metric') for row in options)):
            raise ValueError('Quiz requires three distinct counts and the matching bound next metric')


def package_html(template, replacements):
    """Finish a pre-rendered document. Never reads or constructs a stats snapshot."""
    assets=Path(__file__).resolve().parents[1]/'assets'
    for module, filename in (('player','player'), ('signal','insights'), ('studio','studio')):
        replacements[f'__{module.upper()}_CSS__'] = (assets/'styles'/f'{filename}.css').read_text(encoding='utf-8')
        replacements[f'__{module.upper()}_JS__'] = (assets/'js'/f'{filename}.js').read_text(encoding='utf-8')
    # Shared player module: contains only the seven selected wire constructions.
    # No application model, WebGL layer or network assets are required.
    replacements['__PLAYER_JS__']=(assets/'js'/'emblem-motion.js').read_text(encoding='utf-8')+'\n'+replacements['__PLAYER_JS__']
    for family in ('unbounded','golostext'):
        font=woff((assets/'fonts'/f'{family}.ttf').read_bytes())
        replacements[f'__{family.upper()}__']='data:font/woff;base64,'+base64.b64encode(font).decode('ascii')
        replacements[f'__{family.upper()}_LICENSE__']=E((assets/'fonts'/f'{family}-OFL.txt').read_text(encoding='utf-8'))
    for token,name in [('__FIELD__','bg-field'),('__ALT__','bg-alt'),('__GLOW__','bg-cover')]:
        raw=(assets/'images'/f'{name}.jpg').read_bytes()
        replacements[token]='data:image/jpeg;base64,'+base64.b64encode(raw).decode('ascii')
    replacements['__RHYTHM_CSS__']='\n'.join((assets/'styles'/name).read_text(encoding='utf-8') for name in ('layout.css','archetypes.css','metrics.css'))
    bind_prints(replacements,assets)
    return re.sub('|'.join(map(re.escape,replacements)),lambda m:replacements[m.group()],template)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('story',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--stats',type=Path)
    p.add_argument('--memes-dir',type=Path,default=Path(__file__).resolve().parents[1]/'assets/memes')
    p.add_argument('--online-memes',action='store_true',help='Opt in to remote template image requests')
    p.add_argument('--min-internet-memes',type=int,choices=range(25),default=0,
                   help='Minimum number of distinct provenance-checked meme JPEGs in actual story scenes')
    p.add_argument('--serve',action='store_true',
                   help='Serve only these generated HTML bytes on a random 127.0.0.1 port until Ctrl+C')
    a=p.parse_args()
    if a.serve and (a.online_memes or a.output.suffix.lower() != '.html'):
        p.error('--serve requires self-contained offline .html output')
    d=json.loads(a.story.read_text(encoding='utf-8'));year=d['year'];cards=d['cards']
    if any(c.get('layout')=='phrases' for c in cards):
        raise ValueError('Use reviewed phrase_picks, never literal phrase counts')
    if d.get('composition')=='rhythm':
        # Retire the old chapter, not the underlying evidence or other narrative cards.
        cards[:]=[c for c in cards if c.get('layout')!='obsessions' and
                  str(c.get('rubric') or c.get('kicker','')).split(' · ')[0].strip().casefold()
                  not in ('главные одержимости','your obsessions','main obsessions')]
    if not isinstance(year,int) or not 1900<=year<=2100 or not 1<=len(cards)<=24: raise ValueError('Invalid year or cards')
    if not isinstance(d.get('coverage'),str) or not d['coverage'].strip():raise ValueError('Missing coverage')
    for c in cards:
        if c['kind'] not in {'cover','quote','rank','metric','text','share'} or not all(isinstance(c.get(k),str) and c[k].strip() for k in ('title','kicker')):raise ValueError('Invalid card')
        c['kicker']=re.sub(r'^\s*\d{1,2}\s*/\s*','',c['kicker']) or c['title']
        if 'rubric' in c:
            rub=c['rubric']
            if (not isinstance(rub,str) or not 1<=len(rub.strip())<=45 or not rub[0].isalpha()
                    or '\n' in rub or c['kind'] in {'cover','share'}):
                raise ValueError('Rubric must be a short label without a number or icon')
            c['rubric']=rub.strip()
        if c.get('layout')=='cycle' and (c['kind'] not in {'text','metric'} or c.get('meme')
                or c.get('visual') or c.get('insights') or (c['kind']=='metric' and not c.get('metric_id'))):
            raise ValueError('Cycle requires narrative text or a collector-bound metric, not a meme or alternate visual')
        if 'visual' in c and (c['visual']!='afterglow' or c['kind']!='metric' or not c.get('metric_id') or c.get('meme')):
            raise ValueError('Afterglow requires a collector-bound metric')
        named=str(c.get('rubric') or c.get('kicker','')).split(' · ')[0].strip().casefold()
        if named in ('главные одержимости','your obsessions','main obsessions') and c.get('layout')!='obsessions':
            raise ValueError('Use layout:obsessions with short visible examples, not a disclosure')
        if c.get('layout')=='obsessions':
            if c.get('detail'):
                raise ValueError('Obsessions must be readable without expanding details')
            if c['kind']=='text':
                entries=c.get('items')
                if (c.get('meme') or c.get('insights') or not isinstance(entries,list) or not 2<=len(entries)<=3
                    or len(c['title'])>48 or len(c.get('body',''))>105
                    or any(not isinstance(it,dict) or set(it)!={'label','value'}
                           or any(not isinstance(it[k],str) or not it[k].strip() or len(it[k])>limit or '\n' in it[k]
                                  for k,limit in [('label',26),('value',95)]) for it in entries)):
                    raise ValueError('Use one short lead and two or three supported obsession examples')
        if c.get('detail'):
            q=c['detail']
            if q.get('mode') not in {'receipt','reveal','verdict'} or not isinstance(q.get('label'),str) or not 1<=len(q['label'])<=70 or not isinstance(q.get('sections'),list) or not 1<=len(q['sections'])<=5: raise ValueError('Invalid detail')
            for part in q['sections']:
                if not all(isinstance(part.get(k),str) and part[k].strip() for k in ('title','text')) or len(part['title'])>85 or len(part['text'])>850: raise ValueError('Invalid detail section')
        if c.get('meme'):
            m=c['meme']; key=m.get('template'); caps=m.get('captions');
            if key == 'signal_spin' and d.get('edition') != 'SIGNAL RPG / Spin Cycle':
                raise ValueError('Original comic is reserved for the synthetic demo, not an internet meme')
            entry=meme_entry(m)
            if not isinstance(caps,list) or len(caps)!=(2 if entry['mode'] in {'drake','buttons'} else 1) or any(not isinstance(x,str) or not x.strip() or len(x)>180 for x in caps): raise ValueError('Invalid meme')
        if c.get('layout')=='eras':
            entries=c.get('items')
            if (c['kind']!='rank' or not isinstance(entries,list) or not 1<=len(entries)<=12
                    or c.get('meme') or c.get('insights')):
                raise ValueError('Project calendar requires 1–12 monthly rows')
            legacy=any(isinstance(row,dict) and 'value' in row for row in entries)
            if legacy and len(entries)>5:
                raise ValueError('Use monthly rows without descriptions for larger calendars')
            fields=('period','label','value') if legacy else ('period','label')
            for entry in entries:
                if not isinstance(entry,dict) or any(
                    not isinstance(entry.get(k),str) or not entry[k].strip() or '\n' in entry[k]
                    for k in fields
                ):
                    raise ValueError('Incomplete project calendar row')
            if not legacy and len({row['period'].strip().casefold() for row in entries})!=len(entries):
                raise ValueError('Combine projects for the same month')
        if len(c['title'])>180 or len(c.get('body',''))>900 or (c.get('layout')!='eras' and len(c.get('items',[]))>8):raise ValueError('Card too long')
    for card in cards:
        if card['kind']=='share':
            default='Карточки' if d.get('language')=='ru' else 'Share cards'
            card['title']=d.get('ui',{}).get('sharePageTitle',default)
            card['kicker']=card['title']
            card.pop('body',None)
    if sum(c['kind']=='share' for c in cards)>1 or any(c['kind']=='share' for c in cards[:-1]):raise ValueError('Share card must be last')
    share=d.get('share') or {}
    comic_first = 'echo' in share and 'meme' in share
    if any('_meadow' in c for c in cards):
        raise ValueError('Never supply internal artwork fields')
    if 'meme' in share:
        poster=share['meme']
        if not isinstance(poster,dict) or poster.get('cleared') is not True or not all(isinstance(poster.get(k),str) and poster[k].strip() for k in ('title','subtitle','template')):
            raise ValueError('Share meme requires cleared: true and its own title, subtitle and template')
        source=next((c for c in cards if c.get('meme',{}).get('template')==poster['template']),None)
        mime = 'svg+xml' if poster['template']=='signal_spin' else 'jpeg'
        if not source or f'src="data:image/{mime};base64,' not in meme_markup(source,a.memes_dir,False):
            raise ValueError('Share meme requires an embedded story template')
        poster['name']=meme_entry(source['meme'])['name']
    moment=share.get('moments') or {}
    groups=[share,moment]
    if any('stats' in group for group in groups):
        raise ValueError('Use collector-bound share.metrics instead of literal share.stats')
    measured_needed=any(g.get('metrics') for g in groups) or any(c.get('metric_id') or c.get('insights') for c in cards)
    if 'signal' in share or 'collectibles' in share:
        measured_needed = True
    if measured_needed and not a.stats:
        raise ValueError('Measured metrics require --stats from the collector')
    measured=verified_stats(json.loads(a.stats.read_text(encoding='utf-8')),year) if a.stats else None
    if any(c.get('meme', {}).get('template')=='signal_spin' for c in cards):
        if not measured or measured.get('synthetic_demo') is not True:
            raise ValueError('Demo artwork requires a verified synthetic collector snapshot')
    def clean_visible_label(label):
        label=re.sub(r'\s*\(UTC\)|\bUTC\b', '', label)
        return re.sub(r'\s{2,}', ' ', label).strip(' ·')
    if measured_needed:
        values=measured.get('share_metrics',{})
        for group in groups:
            metric_rows=group.get('metrics',[])
            if not metric_rows: continue
            if not 1<=len(metric_rows)<=5: raise ValueError('Use 1–5 share metrics per poster')
            seen=set()
            for row in metric_rows:
                key=row['metric_id']
                if key in seen or key not in values: raise ValueError('Unknown or repeated share metric: '+key)
                seen.add(key)
                if not isinstance(row.get('label'),str) or not 1<=len(row['label'])<=48: raise ValueError('Invalid share metric label')
                if 'value' in row: raise ValueError('Do not supply numerical values in editorial JSON')
                row['label']=clean_visible_label(row['label'])
                if not row['label']: raise ValueError('Empty share metric label')
                row['value']=str(values[key])
        share['sample']=bool(measured.get('synthetic_demo',False))
        share['scope']='DEMO · SYNTHETIC DATA' if share['sample'] else clean_visible_label(share.get('scope', 'Available local sessions'))
        for c in cards:
            if c.get('metric_id'):
                if c['kind']!='metric' or c['metric_id'] not in values or 'metric' in c: raise ValueError('Invalid measured story metric')
                c['metric']=str(values[c['metric_id']])
                if c.get('layout')=='cycle' and not re.fullmatch(r'[0-9]{1,9}',c['metric']):
                    raise ValueError('Cycle requires a one-to-nine digit count')
                if c.get('visual')=='afterglow' and not re.fullmatch(r'[0-9]{1,7}',c['metric']):
                    raise ValueError('Afterglow requires a one-to-seven digit count')
                if share['sample']: c['tag']='ДЕМО · СИНТЕТИЧЕСКИЕ ДАННЫЕ' if d.get('language')=='ru' else share['scope']
    for c in cards:
        if '_activity' in c:
            raise ValueError('Activity must be bound to collector data, not supplied')
        if c.get('insights') in SCENES or c.get('insights')=='comparison':
            continue
        if c.get('insights') is not None:
            if (c['insights']!='activity' or c['kind']!='rank' or c.get('layout')!='timeline'
                    or c.get('meme') or c.get('detail') or not a.stats):
                raise ValueError('Activity requires a plain rank timeline and --stats')
            c['_activity']=activity_data(measured, year, d.get('language')=='ru')
            c.pop('items',None)  # Only measured series appear in the deck, never an editorial approximation.
    bind_comparison(cards, measured)
    bind_signal(d, measured)
    from copy_templates import bind_phrases
    bind_phrases(d,measured,a.stats)
    if len(cards)>20 and not (measured and measured.get('synthetic_demo') is True):
        raise ValueError('At most 20 chapters per personal issue (including cover and Share Studio)')
    if d.get('composition')=='rhythm':
        check_pacing(cards, measured)
        from copy_templates import polish
        polish(cards,d.get('language')=='ru',year)
        if measured and not measured.get('synthetic_demo'):
            from stats_snapshot import FIELD
            d['coverage']+='\n\nCollector snapshot · '+measured[FIELD]
    check_quiz(cards)
    if share:
        share['sample'] = bool(measured and measured.get('synthetic_demo') is True)
        if share['sample']:
            share['scope'] = 'DEMO · SYNTHETIC DATA'
        d['share'] = share = project_share(share)
        if 'echo' not in share:
            # Backward compatibility only. Includes the verified synthetic demo.
            echo=crest.pick_echo([c.get('meme',{}).get('template') for c in cards])
            if echo:share['echo']=echo
    payload=json.dumps(player_payload(d,comic_first=comic_first),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    template=(Path(__file__).resolve().parents[1]/'assets/story.html').read_text(encoding='utf-8')
    lang=d.get('language','en'); lang=lang if re.fullmatch('[a-zA-Z-]{2,12}',lang) else 'en'
    # Reserve the terminal illustration for a single tool-related highlight.
    eligible=[j for j,c in enumerate(cards) if c['kind']=='metric' and 0<len(str(c.get('metric','')))<=9 and str(c['metric'])!='0']
    eligible=[j for j in eligible if cards[j].get('visual')!='afterglow' and cards[j].get('layout')!='cycle']
    monitor=next((j for j in eligible if cards[j].get('metric_id','').endswith('_tool_calls')),eligible[0] if eligible else None)
    # Pass a bound aggregate to the full-edition HTML only, never into public share or JSON.
    press_total=(measured or {}).get('user_turns') if d.get('composition')=='rhythm' else None
    studio_cat = {}
    sig = (share or {}).get('signal')
    if isinstance(sig, dict) and sig.get('rarity'):
        arch_items, shape_thumbs = crest.studio_catalog(sig['rarity'])
        if arch_items:
            studio_cat['archetypes'] = arch_items
        if shape_thumbs:
            studio_cat['shapes'] = shape_thumbs
        arch_stickers = crest.archetype_stickers(measured, year)
        if arch_stickers:
            studio_cat['stickers'] = arch_stickers
    studio_json = json.dumps(studio_cat, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    replacements={'__LANG__':lang,'__YEAR__':str(year),'__COVERAGE__':E(d['coverage']),'__SOURCE_LABEL__':E(d.get('ui',{}).get('sources','Источники и ограничения' if lang=='ru' else 'Sources and limitations')),'__SLIDES__':'\n'.join(color_direction(slide(c,i,year,len(cards),share,a.memes_dir,a.online_memes,i==monitor,lang=='ru',press_total=press_total)) for i,c in enumerate(cards)),'__WRAPPED_DATA__':payload,'__STUDIO_CATALOG__':studio_json}
    if a.min_internet_memes:
        visible = verified_meme_count(replacements['__SLIDES__'], a.memes_dir, CATALOG)
        if visible < a.min_internet_memes:
            raise ValueError(f'Internet meme preflight: {visible} verified embedded images, expected at least {a.min_internet_memes}; see references/MEMES.md')
    replacements['__NOTES__']=''.join(f'<p><b>{j:02}</b> {E(str(c["tag"]))}</p>' for j,c in enumerate(cards,1) if c.get('tag'))
    for j,c in enumerate(cards,1):
        if c.get('meme'):
            ref=meme_entry(c['meme'])
            if not ref['url']:
                replacements['__NOTES__']+=f'<p>{E(ref["name"])} · Original demo artwork</p>'
                continue
            replacements['__NOTES__']+=f'<a href="{E(ref["url"])}" rel="noopener noreferrer" target="_blank">{j:02} · {E(ref["name"])} ↗</a>'
    if d.get('composition')=='rhythm':
        replacements['__SLIDES__']=replacements['__SLIDES__'].replace('layout-rhythm theme-3" data-index=', 'layout-rhythm theme-3" data-copy="dial" data-index=')
    out=package_html(template,replacements)
    content = out.encode('utf-8')
    if len(content)>2_500_000:
        print(f'Offline edition: {len(content):,} bytes exceeds 2.5 MB. No embedded images removed; '
              'review their sizes if needed.', file=sys.stderr)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_bytes(content)
    print(a.output.resolve())
    if a.output.suffix.lower() == '.html':
        companion = a.output.with_suffix('.md')
        companion.write_text(markdown_story(d),encoding='utf-8')
        print(companion.resolve())
    if a.serve:
        from serve_edition import serve
        serve(content)
if __name__=='__main__':main()
