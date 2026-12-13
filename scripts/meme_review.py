"""Offline provenance check for the JPEGs actually embedded by WRAIPPED.

Receipts are local integrity records, not signatures or rights clearances.
"""
import base64
import binascii
import json
import re
from hashlib import sha256

ID = re.compile(r'[1-9][0-9]{0,9}')
IMAGE = re.compile(r'https://i\.imgflip\.com/([1-9a-z][0-9a-z]{0,6})\.jpg')
MAX_JPEG_BYTES = 5_000_000
_FIGURE = re.compile(
    r'<figure class="meme-frame meme-(?!comic\b)[a-z]+ template-([a-z0-9_]+)"[^>]*>'
    r'(.*?)</figure>', re.S,
)
_EMBED = re.compile(r'<img src="data:image/jpeg;base64,([A-Za-z0-9+/=]+)"')


def image_url(template_id):
    if not ID.fullmatch(template_id):
        raise ValueError('expected a numeric Imgflip template ID')
    n = int(template_id)
    slug = ''
    while n:
        n, digit = divmod(n, 36)
        slug = '0123456789abcdefghijklmnopqrstuvwxyz'[digit] + slug
    return 'https://i.imgflip.com/' + slug + '.jpg'


def sha256_hex(raw):
    return sha256(raw).hexdigest()


def is_jpeg(raw):
    return (len(raw) <= MAX_JPEG_BYTES and raw.startswith(b'\xff\xd8\xff')
            and raw.endswith(b'\xff\xd9'))


def source_receipt(url, digest):
    return {'format': 'imgflip-jpeg-v1', 'url': url, 'sha256': digest}


def canonical_source(key, catalog):
    if key in catalog:
        url = catalog[key]['url']
    elif key.startswith('imgflip_') and ID.fullmatch(key[8:]):
        url = image_url(key[8:])
    else:
        return None
    match = IMAGE.fullmatch(url)
    if not match:
        return None
    ident = str(int(match[1], 36))
    return (ident, url) if ID.fullmatch(ident) else None


def _receipt_matches(directory, key, expected):
    if directory is not None:
        try:
            with (directory / (key + '.source.json')).open('rb') as f:
                raw = f.read(1025)
            if len(raw) <= 1024:
                return json.loads(raw) == expected
        except (OSError, ValueError, RecursionError):
            pass
    return False


def verified_meme_count(slides, meme_dir, catalog):
    """Count pinned or fetched story images once per canonical ID and byte hash."""
    seen_ids, seen_images = set(), set()
    for figure in _FIGURE.finditer(slides):
        key = figure[1]
        source = canonical_source(key, catalog)
        match = _EMBED.search(slides, figure.start(2), figure.end(2))
        if not source or not match or len(match[1]) > 4 * ((MAX_JPEG_BYTES + 2) // 3):
            continue
        ident, url = source
        if ident in seen_ids:
            continue
        try:
            jpeg = base64.b64decode(match[1], validate=True)
        except binascii.Error:
            continue
        if not is_jpeg(jpeg):
            continue
        digest = sha256_hex(jpeg)
        if digest in seen_images:
            continue
        pinned = catalog.get(key, {}).get('sha256') == digest
        if not pinned and not _receipt_matches(meme_dir, key, source_receipt(url, digest)):
            continue
        seen_ids.add(ident)
        seen_images.add(digest)
    return len(seen_ids)

