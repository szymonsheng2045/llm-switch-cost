"""Check the five inputs against a pinned public Aider leaderboard, optionally offline."""
import argparse
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError
from switch_cost import N, HIGH, MEDIUM, HIGH_USD, MEDIUM_USD

REV = "5dc9490bb35f9729ef2c95d00a19ccd30c26339c"
PATH = "aider/website/_data/polyglot_leaderboard.yml"
RAW = f"https://raw.githubusercontent.com/Aider-AI/aider/{REV}/{PATH}"
API = f"https://api.github.com/repos/Aider-AI/aider/contents/{PATH}?ref={REV}"


def verify(text):
    # Only the two flat records of this pinned snapshot. Never evaluate YAML tags.
    for model, date, passed, cost in [
        ("gpt-5 (high)", "2025-08-23", HIGH, HIGH_USD),
        ("gpt-5 (medium)", "2025-08-25", MEDIUM, MEDIUM_USD),
    ]:
        matches = [s for s in ("\n"+text).split("\n- dirname: ")
                   if f"  model: {model}" in s.splitlines()]
        if len(matches) != 1:
            raise ValueError(f"Expected one entry for {model}")
        fields = dict(line.strip().split(": ", 1) for line in matches[0].splitlines()
                      if line.startswith("  ") and ": " in line)
        expected = {"date": date, "commit_hash": "32faf82", "edit_format": "diff",
                    "test_cases": str(N), "total_tests": str(N), "pass_num_2": str(passed)}
        for key, value in expected.items():
            if fields.get(key) != value:
                raise ValueError(f"{model}: check {key}")
        if Decimal(fields["total_cost"]) != cost:
            raise ValueError(f"{model}: check total_cost")
        print(f"Verified {model} {date}: {passed}/{N}, USD {cost}")


def fetch():
    try:
        with urlopen(RAW, timeout=20) as response:
            return response.read().decode()
    except (URLError, TimeoutError):
        import base64
        import json
        with urlopen(API, timeout=20) as response:
            return base64.b64decode(json.load(response)["content"]).decode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", help="already downloaded leaderboard YAML")
    args = parser.parse_args()
    verify(args.file.read_text(encoding="utf-8") if args.file else fetch())
