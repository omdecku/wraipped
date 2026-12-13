"""Regression checks for the public package; only synthetic fixtures are used."""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples"
STORY = json.loads((DEMO / "demo.json").read_text(encoding="utf-8"))
STATS = json.loads((DEMO / "demo-stats.json").read_text(encoding="utf-8"))


class PublicExample(unittest.TestCase):
    def test_stats_rebuild_without_local_profiles(self):
        subprocess.run(
            [sys.executable, "-B", str(DEMO / "make_demo_stats.py"), "--check"],
            check=True, capture_output=True,
        )
        self.assertIs(STATS["synthetic_demo"], True)
        self.assertEqual(STATS["profile_search_dirs"], [])
        self.assertEqual([x["root"] for x in STATS["coverage"]], ["synthetic.jsonl"])
        self.assertEqual(STATS["dominant_language"], "en")

    def test_timeline_and_phrases_match_the_fixture(self):
        spec = importlib.util.spec_from_file_location("demo_builder", DEMO / "make_demo_stats.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        users = [r for r in builder.records() if r["role"] == "user"]
        cards = STORY["cards"]
        periods = next(c["items"] for c in cards if c.get("layout") == "eras")
        for period in periods:
            sessions = {r["session"] for r in users if r["project"] == period["label"]}
            self.assertIn(f"· {len(sessions)} sessions", period["period"])
        messages = Counter(r["text"] for r in users)
        self.assertEqual(messages.most_common(1)[0][0], "Run it offline.")
        self.assertEqual(messages["Again."], STATS["share_metrics"]["one_word_prompts"])
        for item in next(c["items"] for c in cards if c.get("layout") == "tracks"):
            self.assertIn(item["label"].strip("“”"), messages)

    def test_poster_values_appear_earlier(self):
        cards = STORY["cards"]
        self.assertEqual(cards[-1]["kind"], "share")
        seen = {c["metric_id"] for c in cards[:-1] if "metric_id" in c}
        if any(c.get("insights") == "activity" for c in cards[:-1]):
            seen.update(("prompts", "sessions", "active_days"))
        share = STORY["share"]
        for page in [share, share["moments"]]:
            for row in page["metrics"]:
                self.assertEqual(set(row), {"label", "metric_id"})
                self.assertIn(row["metric_id"], seen)
        self.assertIn("synthetic", share["caption"].lower())
        self.assertNotIn("pigeon", json.dumps(share).lower())

    def test_offline_render_pair_from_another_working_directory(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            html = folder / "result" / "WRAIPPED.html"
            subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts" / "render.py"),
                 str(DEMO / "demo.json"), str(html), "--stats", str(DEMO / "demo-stats.json")],
                cwd=work, check=True, capture_output=True,
            )
            md = html.with_suffix(".md").read_text(encoding="utf-8")
            page = html.read_text(encoding="utf-8")
            self.assertEqual(len(list(html.parent.iterdir())), 2)
            self.assertEqual(page.count('<section class="slide '), len(STORY["cards"]))
            self.assertIn('lang="en"', page)
            self.assertNotRegex(page, r'(?:src=|url\()[\'"]?https?://')
            self.assertNotIn(str(ROOT), page)
            for i, card in enumerate(STORY["cards"], 1):
                self.assertIn(f'## {i:02} · {card["title"]}', md)
            for doc in (md, page):
                self.assertIn("DEMO · SYNTHETIC DATA", doc)
                self.assertIn("That’s a pigeon.", doc)
                self.assertIn("The pigeon moved.", doc)
