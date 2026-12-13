"""Canonical stats consistency marker; not a signature or access control."""
import hashlib
import json

FIELD = 'collector_checksum_v1'

def checksum(stats):
    payload = {key:value for key,value in stats.items() if key != FIELD}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()

def verified_stats(stats, year):
    if stats.get('year') != year:
        raise ValueError('Statistics year mismatch')
    if stats.get('synthetic_demo') is True:
        return stats
    if stats.get(FIELD) != checksum(stats):
        raise ValueError('Run collect.py and pass its original unmodified stats.json (missing or changed checksum)')
    values=stats.get('share_metrics',{})
    common={'prompts':'user_turns','sessions':'sessions_with_user_turns','active_days':'active_days'}
    if any(type(stats.get(key)) is not int or values.get(label)!=stats[key] for label,key in common.items()):
        raise ValueError('Collector totals do not match share metrics')
    return stats


def phrase_digest(rows):
    """Bind the private shortlist without putting any quoted words into stats.json."""
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()


def phrase_candidate(text):
    """A complete short user turn, never a substring, an import or a template."""
    import re
    if len(text)>80 or '\n' in text or '\r' in text:
        return ''
    key=' '.join(text.lower().split()).strip(' .!?')
    if not 2<=len(key.split())<=6 or len(key)>38:
        return ''
    if not re.fullmatch(r"[а-яёa-z]+(?:[-'][а-яёa-z]+)*(?:,? [а-яёa-z]+(?:[-'][а-яёa-z]+)*)+",key):
        return ''
    words=set(key.replace(',','').split())
    if words.intersection({'devkit','system','instructions','assistant','agents','prompt','user','session',
                           'password','secret','token','api','пароль','токен','промпт','сессию','девкит'}):
        return ''
    if words.issubset(set('и в на что это как не по с я ты мы но да к у из за еще ещё там надо так мне тебе '
                          'the and to of a in for is on it this that with you i we but not be my your'.split())):
        return ''
    return key
