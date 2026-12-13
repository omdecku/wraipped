"""Rebuild or check the fictional example without discovering any real logs."""
import argparse
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
YEAR = 2026
CASES = json.loads((EXAMPLES / "projects.json").read_text(encoding="utf-8"))


def records():
    """One season of a fictional observatory. All dates and dialogue are invented."""
    start = dt.datetime(YEAR, 1, 1, 8, tzinfo=dt.timezone.utc)
    for day in range(68):
        when = start + dt.timedelta(days=day)
        case = CASES[when.month - 1]
        opening = case["scene"] if when.day == 1 else []
        count = 128 if day == 23 else 17 + day % 13
        for i in range(count):
            source = "claude" if day % 4 == 0 else "codex"
            if day != 23 and i % 11 == 10:
                source = "codex" if source == "claude" else "claude"
            row = {
                "source": source, "project": case["project"],
                "session": f"demo-{day}-{source}",
                "timestamp": (when + dt.timedelta(minutes=i * 3)).isoformat(),
                "role": "user",
            }
            if i < len(opening):
                user, reply = opening[i]
            else:
                reply = ""
                if i % 7 == 0:
                    user = "Try again with the window closed."
                elif i % 9 == 0:
                    user = "Again."
                elif i % 4 == 0:
                    user = "Run it offline."
                else:
                    user = case["prompts"][(day + i) % len(case["prompts"])]
            yield dict(row, text=user)
            if reply:
                yield dict(row, role="assistant", text=reply)


def collect(directory):
    temp = Path(directory)
    log = temp / "synthetic.jsonl"
    log.write_text("".join(json.dumps(r) + "\n" for r in records()), encoding="utf-8")
    subprocess.run([
        sys.executable, "-B", str(ROOT / "scripts" / "collect.py"),
        "--no-defaults", "--year", str(YEAR), "--export", str(log),
        "--out", str(temp),
    ], check=True, stdout=subprocess.DEVNULL)
    stats = json.loads((temp / "stats.json").read_text(encoding="utf-8"))
    # Fixtures only: never copy a machine path or issue a seal for altered data.
    # A real run passes the entire, unmodified collector result to render.py.
    stats.pop("collector_checksum_v1")
    assert stats["profile_search_dirs"] == []
    assert len(stats["coverage"]) == 1 and stats["files_parsed"] == 1
    stats["coverage"][0]["root"] = "synthetic.jsonl"
    stats["synthetic_demo"] = True
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without changing the fixture")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        result = collect(work)
    destination = EXAMPLES / "demo-stats.json"
    if args.check:
        if result != json.loads(destination.read_text(encoding="utf-8")):
            raise SystemExit("Synthetic stats changed. Review before rebuilding the example.")
    else:
        destination.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Synthetic data:", result["user_turns"], "messages in",
          result["sessions_with_user_turns"], "sessions. No personal logs read.")


if __name__ == "__main__":
    main()
