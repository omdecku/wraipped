"""Discover public templates and cache selected blank JPEGs. Never reads session data."""
import argparse
import json
import urllib.request
from pathlib import Path

if __package__:
    from .meme_review import ID, IMAGE, MAX_JPEG_BYTES, image_url, is_jpeg, sha256_hex, source_receipt
else:
    from meme_review import ID, IMAGE, MAX_JPEG_BYTES, image_url, is_jpeg, sha256_hex, source_receipt

ROOT = Path(__file__).resolve().parents[1]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, limit, content_type):
    request = urllib.request.Request(url, headers={'User-Agent':'PersonalWrapped/1.0'})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=10) as response:
        if response.headers.get_content_type() != content_type:
            raise ValueError('unexpected content type')
        raw = response.read(limit+1)
        if len(raw) > limit:
            raise ValueError('response too large')
        return raw


def discover():
    data = json.loads(fetch('https://api.imgflip.com/get_memes', 1_000_000, 'application/json'))
    for item in data['data']['memes']:
        key = str(item['id'])
        if ID.fullmatch(key) and image_url(key) == item.get('url'):
            print(json.dumps([key, str(item['name'])[:100], item.get('width'), item.get('height')], ensure_ascii=True))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--only', nargs='+')
    mode.add_argument('--discover', action='store_true')
    mode.add_argument('--ids', nargs='+')
    args = parser.parse_args()
    if args.discover:
        discover()
        return
    if args.ids:
        if not args.out or len(args.ids)>12 or not all(ID.fullmatch(x) for x in args.ids):
            parser.error('use --out with up to 12 numeric template IDs')
        targets = {'imgflip_'+key:image_url(key) for key in args.ids}
    else:
        cat = json.loads((ROOT/'assets/memes.json').read_text(encoding='utf-8'))
        targets = {k:v['url'] for k,v in cat.items() if not args.only or k in args.only}
    out = args.out or ROOT/'assets/memes'
    out.mkdir(parents=True, exist_ok=True)
    successes = 0
    for key,url in targets.items():
        try:
            if not IMAGE.fullmatch(url):
                raise ValueError('unsupported image URL')
            raw = fetch(url, MAX_JPEG_BYTES, 'image/jpeg')
            if not is_jpeg(raw):
                raise ValueError('invalid JPEG')
            (out/(key+'.jpg')).write_bytes(raw)
            receipt = source_receipt(url, sha256_hex(raw))
            (out/(key+'.source.json')).write_text(json.dumps(receipt)+'\n', encoding='utf8')
            print(key,'OK (public source recorded; inspect the image before use)')
            successes += 1
        except (OSError,ValueError) as exc:
            print(key,'FAILED',exc)
    if not successes:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
