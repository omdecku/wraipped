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
