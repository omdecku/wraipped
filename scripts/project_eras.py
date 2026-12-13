"""Rank reviewed projects by distinct user sessions before writing any copy."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def project_eras(rows, groups):
    months = defaultdict(lambda: defaultdict(set))
    prompts = Counter()
    for row in rows:
        month = row['month']
        name = groups.get(row['project'])
        if not name:
            continue
        sessions = set(row['session_ids'])
        if not sessions or len(sessions) != row['sessions']:
            raise ValueError('Inconsistent project session inventory')
        months[month][name].update(sessions)
        prompts[month, name] += row['prompts']

    periods = []
    for month, projects in sorted(months.items()):
        peak = max(map(len, projects.values()))
        tied = [name for name, ids in projects.items() if len(ids) == peak]
        leaders = sorted(tied, key=lambda n: (-prompts[month, n], n.casefold(), n))[:3]
        # Merge adjacent solo wins only. Equal month totals can hide different
        # cross-month overlaps, so tied months stay separate.
        if (periods and len(leaders) == 1 and periods[-1]['leaders'] == leaders
                and int(month[5:]) == int(periods[-1]['end'][5:]) + 1):
            periods[-1]['end'] = month
            periods[-1]['ids'].update(projects[leaders[0]])
        else:
            periods.append(dict(start=month, end=month, leaders=leaders,
                                ids=set(projects[leaders[0]])))
    return [dict(start=p['start'], end=p['end'], projects=p['leaders'],
                 sessions_per_project=len(p['ids'])) for p in periods]


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    rows = json.loads((folder/'project-months.json').read_text(encoding='utf8'))
    review = json.loads((folder/'evidence-map.json').read_text(encoding='utf8'))
    print(json.dumps(project_eras(rows, review['calendar']['groups']), indent=2))
