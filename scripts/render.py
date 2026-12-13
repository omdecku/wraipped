#!/usr/bin/env python3
"""Render a portable, offline story; static content works without JavaScript."""
import argparse, html, json, re, base64
from pathlib import Path
from stats_snapshot import verified_stats

E=html.escape

CATALOG=json.loads((Path(__file__).resolve().parents[1]/'assets/memes.json').read_text())

def meme_entry(meme):
    key = meme['template']
    if key in CATALOG:
        return CATALOG[key]
    match = re.fullmatch(r'imgflip_([1-9][0-9]{0,9})', key)
    name = meme.get('name')
    if not match or not isinstance(name,str) or not 1 <= len(name.strip()) <= 100 or not name.isprintable():
        raise ValueError('Expected a known template or imgflip_ID with a public name')
    return {'name':name, 'url':'https://imgflip.com/memetemplate/'+match[1], 'mode':'reaction'}


def meme_markup(c, meme_dir, online):
    m=c['meme']; key=m['template']; entry=meme_entry(m); mode=entry['mode']; captions=m['captions']; src=''
    f=meme_dir/(key+'.jpg') if meme_dir else None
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
    return dict(total=num(total), metrics=metrics, values=values,
                range=f'{stamp(start)} – {stamp(end)} {year}',
                share=f'{top[0].capitalize()} · {decimal(top[1]*100,total)}% '+('всех сообщений' if ru else 'of all messages'),
                modes=['За месяц','В день'] if ru else ['Monthly','Per day'],
                note='Среднее за календарный день в указанном периоде' if ru else 'Average per calendar day in the date range',
                demo=('Демо · Синтетические данные' if ru else 'Demo · Synthetic data') if stats.get('synthetic_demo') else '')


def activity_scene(card, title, body):
    a=card['_activity']
    hero=f'<div class="pulse-total" style="--digits:{len(a["total"])}">{a["total"]}</div>'
    facts=''.join(f'<div style="--j:{j}"><dt>{label}</dt><dd>{v}</dd></div>' for j,(v,label) in enumerate(a['metrics']))
    left=f'<div class="copy">{hero}{title}{body}<dl class="pulse-facts">{facts}</dl></div>'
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
           f'<p class="pulse-note">{a["note"]}</p><small>{a["demo"]}</small></figure>')
    return left+right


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
        for j,it in enumerate(items,1):
            rows.append(f'<li style="--era-col:{j}"><div class="era-heading">'
                        f'<span class="era-period">{E(it["period"])}</span>'
                        f'<strong class="era-project">{E(it["label"])}</strong></div>'
                        f'<span class="era-marker" aria-hidden="true"></span>'
                        f'<p class="era-description">{E(it["value"])}</p></li>')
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
    if kind=='metric':
        return 'monitor' if layout!='zero' and len(str(card.get('metric','')))<=9 else ''
    if kind=='quote':
        return 'phone' if layout=='prompt' else 'door'
    if kind=='rank':
        return {'':'files','timeline':'road','eras':'road','obsessions':'loop','awards':'trophy','meters':'brain'}.get(layout,'')
    if kind=='text':
        if layout=='poster':
            return {'?':'pointer','AI':'paper'}.get(str(card.get('symbol')), 'eye')
        return {'persona':'wizard','forecast':'eye'}.get(layout,'')
    return ''


def story_body(card):
    body=card.get('body')
    if not body:
        return ''
    if card.get('metric_id') in {'one_word_prompts','most_repeated_short_prompt_count'}:
        match=re.search(r'«[^»\n]{1,80}»|“[^”\n]{1,80}”|"[^"\n]{1,80}"',body)
        if match:
            return (f'<p class="body reveal">{E(body[:match.start()])}'
                    f'<strong class="prompt-line">{E(match.group())}</strong>{E(body[match.end():])}</p>')
    return f'<p class="body reveal">{E(body)}</p>'


def slide(c,i,year,n,share=None,meme_dir=None,online=False,monitor=False):
    k=c['kind']; layout=c.get('layout',''); layout=layout if layout in {'timeline','eras','duel','awards','persona','meme','poster','forecast','tracks','obsessions','achievement'} else ''; theme=i%6
    afterglow=c.get('visual')=='afterglow'
    rubric=f'<p class="story-rubric">{E(c["rubric"])}</p>' if c.get('rubric') else ''
    headline=f'<h1 class="headline reveal">{E(c["title"])}</h1>'
    title=(f'<h1 class="share-page-title">{E(c["title"])}</h1>' if k=='share' else
           f'<div class="story-heading">{rubric}{headline}</div>' if rubric else headline)
    body=story_body(c)
    if '_activity' in c:
        scene=activity_scene(c,title,body)
        return f'<section class="slide rank layout-activity theme-{theme}" data-index="{i}" aria-label="{E(c["kicker"])}"><div class="scene">{scene}</div></section>'
    if k=='rank' and layout in {'awards','obsessions'} and not c.get('meme'):
        entries=c.get('items',[])
        if layout=='awards' or (any(it.get('value') for it in entries) and not any('weight' in it for it in entries)):
            picture='trophy' if layout=='awards' else 'loop'
            rows=''.join(f'<li style="--i:{j}"><h2>{E(str(it["label"]))}</h2>'
                         f'<p>{E(str(it.get("value","")))}</p></li>' for j,it in enumerate(entries))
            return (f'<section class="slide collection art-{picture} theme-{theme}" data-index="{i}" aria-label="{E(c["kicker"])}">'
                    f'<div class="scene"><div class="copy">{title}{body}<ul>{rows}</ul>{details_markup(c)}</div>'
                    '<div class="plate" aria-hidden="true"></div></div></section>')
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
        plate='<div class="plate" aria-hidden="true"></div>'
        if k=='metric':
            size=min(23,100/max(1,len(metric)))
            art=f'<div class="plate"><div class="metric-value" style="font-size:{size:.2f}cqw">{E(metric)}</div></div>'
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
                    lines.append(f"[{plain(ref['name'])}]({ref['url']})")
                else:
                    lines.append('\n'.join(f"- {plain(row['label'])} — **{plain(row['value'])}**" for row in poster.get('metrics',[])))
            for field in ('scope','caption'):
                if share.get(field):
                    lines.append(plain(share[field]))
        if card.get('_activity'):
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
            lines.append(f"[{plain(ref['name'])}]({ref['url']})")
            lines.append('\n'.join('> '+plain(t) for t in meme['captions']))
        for section in card.get('detail',{}).get('sections',[]):
            lines.extend(['### '+plain(section['title']), plain(section['text'])])
        if card.get('tag'):
            lines.append('*'+plain(card['tag'])+'*')
    lines.extend(['## '+('Источники и ограничения' if data.get('language')=='ru' else 'Sources and limitations'), plain(data['coverage'])])
    return '\n\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser();p.add_argument('story',type=Path);p.add_argument('output',type=Path);p.add_argument('--stats',type=Path);p.add_argument('--memes-dir',type=Path,default=Path(__file__).resolve().parents[1]/'assets/memes');p.add_argument('--online-memes',action='store_true',help='Opt in to remote template image requests');a=p.parse_args()
    d=json.loads(a.story.read_text(encoding='utf-8'));year=d['year'];cards=d['cards']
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
        if 'visual' in c and (c['visual']!='afterglow' or c['kind']!='metric' or not c.get('metric_id') or c.get('meme')):
            raise ValueError('Afterglow requires a collector-bound metric')
        if c.get('detail'):
            q=c['detail']
            if q.get('mode') not in {'receipt','reveal','verdict'} or not isinstance(q.get('label'),str) or not 1<=len(q['label'])<=70 or not isinstance(q.get('sections'),list) or not 1<=len(q['sections'])<=5: raise ValueError('Invalid detail')
            for part in q['sections']:
                if not all(isinstance(part.get(k),str) and part[k].strip() for k in ('title','text')) or len(part['title'])>85 or len(part['text'])>850: raise ValueError('Invalid detail section')
        if c.get('meme'):
            m=c['meme']; key=m.get('template'); caps=m.get('captions');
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
    if 'meme' in share:
        poster=share['meme']
        if not isinstance(poster,dict) or not all(isinstance(poster.get(k),str) and poster[k].strip() for k in ('title','subtitle','template')):
            raise ValueError('Share meme requires its own title, subtitle and template')
        source=next((c for c in cards if c.get('meme',{}).get('template')==poster['template']),None)
        if not source or 'src="data:image/jpeg;base64,' not in meme_markup(source,a.memes_dir,False):
            raise ValueError('Share meme requires an embedded story template')
        poster['name']=meme_entry(source['meme'])['name']
    moment=share.get('moments') or {}
    groups=[share,moment]
    if any('stats' in group for group in groups):
        raise ValueError('Use collector-bound share.metrics instead of literal share.stats')
    measured_needed=any(g.get('metrics') for g in groups) or any(c.get('metric_id') or c.get('insights') for c in cards)
    if measured_needed and not a.stats:
        raise ValueError('Measured metrics require --stats from the collector')
    measured=verified_stats(json.loads(a.stats.read_text(encoding='utf-8')),year) if a.stats else None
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
                if c.get('visual')=='afterglow' and not re.fullmatch(r'[0-9]{1,7}',c['metric']):
                    raise ValueError('Afterglow requires a one-to-seven digit count')
                if share['sample']: c['tag']='ДЕМО · СИНТЕТИЧЕСКИЕ ДАННЫЕ' if d.get('language')=='ru' else share['scope']
    for c in cards:
        if '_activity' in c:
            raise ValueError('Activity must be bound to collector data, not supplied')
        if c.get('insights') is not None:
            if (c['insights']!='activity' or c['kind']!='rank' or c.get('layout')!='timeline'
                    or c.get('meme') or c.get('detail') or not a.stats):
                raise ValueError('Activity requires a plain rank timeline and --stats')
            c['_activity']=activity_data(measured, year, d.get('language')=='ru')
            c.pop('items',None)  # Only measured series appear in the deck, never an editorial approximation.
    payload=json.dumps(d,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    template=(Path(__file__).resolve().parents[1]/'assets/story.html').read_text(encoding='utf-8')
    lang=d.get('language','en'); lang=lang if re.fullmatch('[a-zA-Z-]{2,12}',lang) else 'en'
    # Reserve the terminal illustration for a single tool-related highlight.
    eligible=[j for j,c in enumerate(cards) if c['kind']=='metric' and 0<len(str(c.get('metric','')))<=9 and str(c['metric'])!='0']
    eligible=[j for j in eligible if cards[j].get('visual')!='afterglow']
    monitor=next((j for j in eligible if cards[j].get('metric_id','').endswith('_tool_calls')),eligible[0] if eligible else None)
    replacements={'__LANG__':lang,'__YEAR__':str(year),'__COVERAGE__':E(d['coverage']),'__SOURCE_LABEL__':E(d.get('ui',{}).get('sources','Источники и ограничения' if lang=='ru' else 'Sources and limitations')),'__SLIDES__':'\n'.join(slide(c,i,year,len(cards),share,a.memes_dir,a.online_memes,i==monitor) for i,c in enumerate(cards)),'__WRAPPED_DATA__':payload}
    assets=Path(__file__).resolve().parents[1]/'assets'
    for family in ('unbounded','tiny5','golostext'):
        font=(assets/f'{family}.ttf').read_bytes()
        replacements[f'__{family.upper()}__']='data:font/ttf;base64,'+base64.b64encode(font).decode('ascii')
        replacements[f'__{family.upper()}_LICENSE__']=E((assets/f'{family}-OFL.txt').read_text(encoding='utf-8'))
    replacements['__TERMINAL__']='data:image/png;base64,'+base64.b64encode((assets/'terminal.png').read_bytes()).decode('ascii')
    for token,name in [('__FIELD__','signal-field'),('__ALT__','signal-alt'),('__GLOW__','signal-cover'),('__ARCHIVE__','archive'),('__OBJECTS__','objects'),('__TERRAIN__','terrain')]:
        raw=(assets/f'{name}.jpg').read_bytes()
        replacements[token]='data:image/jpeg;base64,'+base64.b64encode(raw).decode('ascii')
    replacements['__NOTES__']=''.join(f'<p><b>{j:02}</b> {E(str(c["tag"]))}</p>' for j,c in enumerate(cards,1) if c.get('tag'))
    for j,c in enumerate(cards,1):
        if c.get('meme'):
            ref=meme_entry(c['meme'])
            replacements['__NOTES__']+=f'<a href="{E(ref["url"])}" rel="noopener noreferrer" target="_blank">{j:02} · {E(ref["name"])} ↗</a>'
    out=re.sub('|'.join(map(re.escape,replacements)),lambda m:replacements[m.group()],template)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(out,encoding='utf-8');print(a.output.resolve())
    if a.output.suffix.lower() == '.html':
        companion = a.output.with_suffix('.md')
        companion.write_text(markdown_story(d),encoding='utf-8')
        print(companion.resolve())
if __name__=='__main__':main()
