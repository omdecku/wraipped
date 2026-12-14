"""Meme provenance regression tests; never use private stories or live network."""
import base64
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import fetch_memes as downloader
from scripts.meme_review import image_url, sha256_hex, source_receipt, verified_meme_count

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
CATALOG = json.loads((ASSETS / 'memes.json').read_text(encoding='utf8'))


def picture(key, raw, *, mode='reaction', mime='jpeg'):
    data = base64.b64encode(raw).decode('ascii')
    return (f'<figure class="meme-frame meme-{mode} template-{key}">'
            f'<img src="data:image/{mime};base64,{data}" alt="Verified in fixture">'
            '<figcaption>Test caption</figcaption></figure>')


@unittest.skipUnless((ASSETS/'memes/puppet.jpg').exists(), 'optional local meme JPEGs omitted in public repo')
class MemeReviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.puppet = (ASSETS/'memes/puppet.jpg').read_bytes()
        self.charlie = (ASSETS/'memes/charlie.jpg').read_bytes()

    def count(self, html):
        return verified_meme_count(html, self.work, CATALOG)

    def test_pins_work_offline_even_without_cache(self):
        body = ''.join(picture(key, (ASSETS/'memes'/f'{key}.jpg').read_bytes(), mode=row['mode'])
                       for key, row in CATALOG.items() if 'sha256' in row)
        self.assertEqual(self.count(body), 4)

    def test_no_svg_optical_art_or_network_placeholder_count(self):
        comic = picture('signal_spin', (ASSETS/'images'/'demo-spin.svg').read_bytes(), mime='svg+xml', mode='comic')
        photo = picture('charlie', (ASSETS/'images'/'bg-field.jpg').read_bytes())
        missing = '<figure class="meme-frame meme-reaction template-fine">' \
                  '<img src="https://i.imgflip.com/wxica.jpg"></figure>'
        standalone = picture('charlie', self.charlie).split('>', 1)[1]
        self.assertEqual(self.count(comic + photo + missing + standalone), 0)

    def fetch(self, ident, raw):
        argv = ['fetch_memes.py', '--ids', ident, '--out', str(self.work)]
        with patch.object(downloader, 'fetch', return_value=raw) as request:
            with patch('sys.argv', argv), contextlib.redirect_stdout(io.StringIO()):
                downloader.main()
        request.assert_called_once_with(image_url(ident), 5_000_000, 'image/jpeg')
        key = 'imgflip_' + ident
        return key, self.work/(key+'.source.json')

    def test_fetch_binds_only_exact_bytes_and_expected_url(self):
        ident = '90258762'
        key, record = self.fetch(ident, self.charlie)
        self.assertEqual((self.work/(key+'.jpg')).read_bytes(), self.charlie)
        expected = source_receipt(image_url(ident), sha256_hex(self.charlie))
        self.assertEqual(json.loads(record.read_text(encoding='utf8')), expected)
        self.assertEqual(self.count(picture(key, self.charlie)), 1)
        self.assertEqual(self.count(picture(key, self.puppet)), 0)
        record.write_text(json.dumps({**expected, 'url': 'https://other.invalid/img.jpg'}), encoding='utf8')
        self.assertEqual(self.count(picture(key, self.charlie)), 0)
        for bad in ('{"format":', '[0]', ' '*1025):
            record.write_text(bad, encoding='utf8')
            self.assertEqual(self.count(picture(key, self.charlie)), 0)

    def test_dedup_byte_identical_and_alias(self):
        # Same known image under distinct ID (mocked network) cannot add a slot.
        key, _ = self.fetch('193910737', self.puppet)
        body = picture('puppet', self.puppet)
        self.assertEqual(self.count(body + picture(key, self.puppet)), 1)
        # Re-encode under the very same Imgflip ID; same ID means one template.
        # Add a legal JPEG comment segment as an in-memory re-encoding stand-in.
        changed = self.puppet[:2] + b'\xff\xfe\x00\x03x' + self.puppet[2:]
        key, _ = self.fetch('148909805', changed)
        self.assertNotEqual(sha256_hex(self.puppet), sha256_hex(changed))
        self.assertEqual(self.count(body + picture(key, changed)), 1)
        self.assertEqual(self.count(body + picture('charlie', self.charlie)), 2)

    def test_untracked_external_jpeg_does_not_count(self):
        key = 'imgflip_90258762'
        (self.work/(key+'.jpg')).write_bytes(self.charlie)
        self.assertEqual(self.count(picture(key, self.charlie)), 0)

