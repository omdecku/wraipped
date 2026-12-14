"""Build the fully fictional, offline SIGNAL edition. No profile discovery."""
import argparse
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from stats_snapshot import FIELD, checksum


def records():
    # Normalized synthetic rows, not snippets from any actual project or archive.
    sources = ('codex', 'claude', 'antigravity')
    zone = dt.timezone(dt.timedelta(hours=5))
    prompts = ['Проверь паузу перед отжимом', 'Сколько осталось до конца стирки?',
               'Не пиши ночью', 'Исправь время уведомления', 'Почему второе сообщение?',
               'Оставь только одну кнопку', 'Убери звук', 'Проверь ещё раз']
    for d in range(346):
        if (d * 31 + d // 8) % 17 < 6 and not 198 <= d <= 215:
            continue
        count = 56 if d == 213 else 3 + (d * 23 + d // 5) % 17
        h = (23, 21, 0, 23, 22, 18, 8, 11, 23, 17, 1, 21, 19, 0, 23, 9)[d % 16]
        start = dt.datetime(2026, 1, 1, h, (d * 7) % 26, tzinfo=zone) + dt.timedelta(days=d)
        for i in range(count):
            stamp = start + dt.timedelta(seconds=i * 97)
            if stamp.astimezone(dt.timezone.utc).year != 2026:
                continue
            src = sources[(d + (i // 8 if d % 4 == 2 else 0)) % 3]
            text = 'Ещё' if (d * 9 + i) % 17 == 0 else prompts[(d + i) % len(prompts)]
            yield dict(role='user', source=src, text=text, timestamp=stamp.isoformat(),
                       session=f'fixture-{d}-{src}')


def sample(work):
    raw = work / 'fiction.jsonl'
    raw.write_text(''.join(json.dumps(x) + '\n' for x in records()), encoding='utf8')
    subprocess.run([sys.executable, '-B', str(ROOT/'scripts/collect.py'),
                    '--no-defaults', '--year', '2026', '--timezone=+05:00',
                    '--export', str(raw), '--out', str(work)], check=True)
    stats = work / 'stats.json'
    data = json.loads(stats.read_text(encoding='utf8'))
    # Never use this fixture-only seal for a personal snapshot.
    data['synthetic_demo'] = True
    data['coverage'] = []
    data[FIELD] = checksum(data)
    stats.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='New or empty destination')
    parser.add_argument('--classic', action='store_true', help='Build the original normalized-only SIGNAL fixture')
    parser.add_argument('--catalog', action='store_true', help='All legacy fixture layouts for browser regression only')
    parser.add_argument('--serve', action='store_true', help='Serve just the demo on loopback until interrupted')
    args = parser.parse_args()
    output = args.out / 'WRAIPPED.html'
    if output.exists() or output.with_suffix('.md').exists():
        parser.error('Choose an empty output directory: refusing to replace an existing edition')
    with tempfile.TemporaryDirectory(prefix='wraipped-fiction-') as name:
        work = Path(name)
        if args.classic:
            data = sample(work)
            filename = 'demo-classic-story.json'
        else:
            from demo_fixture import sample_native
            data = sample_native(work)
            filename = 'demo-catalog.json' if args.catalog else 'demo-full-story.json'
        story_path = ROOT / 'examples' / filename
        story = json.loads(story_path.read_text(encoding='utf8'))
        rows = data['share_metrics']
        if (data['signal']['class_id'] != ('night-relay' if args.classic else 'night-architect') or
                rows['one_word_prompts'] not in [r['value'] for c in story['cards']
                                                if c.get('layout') == 'quiz' for r in c['items']]):
            raise ValueError('Fixture changed; review demo copy and quiz before rendering')
        subprocess.run([sys.executable, '-B', str(ROOT/'scripts/render.py'),
                        str(story_path), str(output),
                        '--stats', str(work/'stats.json')] + (['--serve'] if args.serve else []),
                       check=True)


if __name__ == '__main__':
    main()
