"""Black-box integration of the loopback server and real synthetic render entry point."""
import http.client
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.make_signal_demo import sample


class SignalServeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix='wraipped-server-test-')
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        sample(cls.work)  # Normalized synthetic export + --no-defaults. Never scans a profile.
        cls.html = cls.work / 'WRAIPPED.html'
        executable = getattr(sys, '_base_executable', sys.executable) if sys.platform == 'win32' else sys.executable
        cls.process = subprocess.Popen(
            [executable, '-B', '-u', str(ROOT/'scripts/render.py'),
             str(ROOT/'examples/signal-story.json'), str(cls.html), '--stats',
             str(cls.work/'stats.json'), '--serve'],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding='utf-8', errors='replace', text=True,
        )
        cls.addClassCleanup(cls.stop)
        messages = queue.Queue()
        def copy_output():
            for line in cls.process.stdout:
                messages.put(line.strip())
            messages.put(None)
        threading.Thread(target=copy_output, daemon=True).start()
        used = []
        while len(used) < 20:
            try:
                line = messages.get(timeout=20)
            except queue.Empty:
                raise RuntimeError(f'Server did not print a URL: {used}') from None
            if line is None:
                raise RuntimeError(f'Server exited before printing a URL: {used}, rc={cls.process.poll()}')
            if re.fullmatch(r'http://127\.0\.0\.1:\d+/[^/]+/', line):
                cls.url = urlsplit(line)
                cls.payload = cls.html.read_bytes()
                if not cls.html.with_suffix('.md').is_file():
                    raise RuntimeError('Companion Markdown was not generated')
                return
            used.append(line)
        raise RuntimeError(f'No URL in server output: {used}')

    @classmethod
    def stop(cls):
        if cls.process.poll() is None:
            cls.process.terminate()
            try:
                cls.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.process.kill()
                cls.process.wait(timeout=5)
        cls.process.stdout.close()

    def request(self, method='GET', target=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.url.port, timeout=5)
        self.addCleanup(conn.close)
        conn.request(method, self.url.path if target is None else target, headers=headers or {})
        response = conn.getresponse()
        return response.status, {k.lower(): v for k,v in response.getheaders()}, response.read()

    def test_exact_html_from_render_and_head_has_no_body(self):
        for method in ('GET','HEAD'):
            with self.subTest(method=method):
                status,hdr,body = self.request(method, headers={'Sec-Fetch-Site':'none'})
                self.assertEqual(status,200)
                self.assertTrue(hdr['content-type'].startswith('text/html'))
                self.assertEqual(int(hdr['content-length']),len(self.payload))
                self.assertEqual(body,self.payload if method=='GET' else b'')
                self.assertNotIn('access-control-allow-origin',hdr)
                self.assertNotIn('access-control-allow-credentials',hdr)
        self.assertIn(b'<!doctype html>',self.payload[:40].lower())

    def test_strict_path_and_no_directory_listing_or_source_files(self):
        token = self.url.path
        targets = ('/', '/WRAIPPED.html', '/WRAIPPED.md','/stats.json',
                   token+'WRAIPPED.md',token+'stats.json',token+'fiction.jsonl',
                   token+'../fiction.jsonl',token+'%2e%2e%2fstats.json',
                   token+'%2F',token+'?access=anything',
                   token.rstrip('/'),token.replace('/', '//', 1),
                   'http://'+self.url.netloc+token)
        for target in targets:
            with self.subTest(target=target):
                status,_,body = self.request(target=target)
                self.assertEqual(status,404)
                self.assertNotIn(b'Directory listing',body)
                self.assertNotIn(b'collector_checksum_v1',body)
                self.assertNotIn(b'fixture-0-',body)

    def test_bad_host_and_cross_site_are_rejected(self):
        attempts=(
            {'Host':f'localhost:{self.url.port}'},
            {'Host':f'example.invalid:{self.url.port}'},
            {'Host':'127.0.0.1'},
            {'Sec-Fetch-Site':'cross-site', 'Origin':'https://example.invalid'},
        )
        for h in attempts:
            with self.subTest(headers=h):
                status,hdr,body = self.request(headers=h)
                self.assertIn(status,range(400,500))
                self.assertNotIn('access-control-allow-origin',hdr)
                self.assertNotEqual(body,self.payload)

    def test_only_get_and_head(self):
        for method in ('POST','PUT','PATCH','DELETE','OPTIONS'):
            with self.subTest(method=method):
                status,hdr,body = self.request(method)
                self.assertTrue(status in range(400,500) or status==501)
                self.assertNotIn('access-control-allow-origin',hdr)
                self.assertNotEqual(body,self.payload)


if __name__ == '__main__':
    unittest.main()
