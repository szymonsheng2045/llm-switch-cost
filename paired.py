"""Offline paired LLM evaluation. Report aggregates only. All amounts in USD."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import re
import sys


def amount(value, limit=10_000_000):
    # Bounded inputs keep sums and products exact under default Decimal precision.
    if not re.fullmatch(r'(?:[0-9]{1,8}(?:\.[0-9]{1,12})?|\.[0-9]{1,12})', value):
        raise ValueError("expected unsigned USD with up to 12 decimal places")
    result = Decimal(value)
    if result > limit:
        raise ValueError("amount exceeds limit")
    return result


def flag(value):
    value = value.lower()
    if value in ('1', 'true', 'pass'):
        return True
    if value in ('0', 'false', 'fail'):
        return False
    raise ValueError("expected 0/1, true/false or pass/fail")


def read(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        fields = [s.strip() for s in next(reader, [])]
        required = {'task_id', 'cost', 'passed'}
        if not required.issubset(fields) or len(set(fields)) != len(fields) or '' in fields:
            raise ValueError("expected unique headers including task_id,cost,passed")
        result = {}
        for cells in reader:
            if not cells:
                continue
            try:
                if len(cells) != len(fields):
                    raise ValueError("incomplete or extra fields")
                row = dict(zip(fields, (s.strip() for s in cells)))
                key, group = row['task_id'], row.get('group', '')
                if not key or key in result:
                    raise ValueError("empty or duplicate task ID")
                if len(key) > 128 or len(group) > 100 or re.search(
                        r'[\x00-\x1f\u202a-\u202e\u2066-\u2069]', key + group):
                    raise ValueError("invalid ID or group")
                result[key] = (amount(row['cost']), flag(row['passed']),
                               flag(row.get('critical', '0')), group)
                if len(result) > 100_000:
                    raise ValueError("maximum 100000 tasks")
            except ValueError as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from None
        if not result:
            raise ValueError("empty dataset")
        return result


def compare(left, right, fix, extra):
    if left.keys() != right.keys():
        raise ValueError("task ID sets differ")
    a = b = Decimal(0)
    before = after = regressions = recoveries = blocked = 0
    for key, (cost, ok, critical, group) in left.items():
        price, passed, important, category = right[key]
        if group and category and group != category:
            raise ValueError("inconsistent group for a matched task")
        a += cost
        b += price
        before += not ok
        after += not passed
        regressions += ok and not passed
        recoveries += not ok and passed
        blocked += (critical or important) and not passed
    repair = (after - before) * fix
    investigation = regressions * extra
    return {
        "Paired tasks": len(left), "Current failures": before, "Candidate failures": after,
        "Regressions": regressions, "Recoveries": recoveries, "Critical candidate failures": blocked,
        "Current fees": a, "Candidate fees": b, "Fee savings": a - b,
        "Repair per failure": fix, "Additional triage per regression": extra,
        "Change in repair cost": repair, "Added triage": investigation,
        "Net savings": a - b - repair - investigation,
    }


def render(data):
    lines = ["## Paired LLM evaluation", "", "| Measure | Value |", "| --- | ---: |"]
    for name, value in data.items():
        if isinstance(value, Decimal):
            value = "USD " + format(value, "f")
        lines.append(f"| {name} | {value} |")
    if data['Critical candidate failures']:
        note = "Hold. The candidate failed critical tasks."
    elif data['Net savings'] <= 0:
        note = "No positive savings at these assumptions."
    else:
        note = "Review quality and sample coverage before switching."
    return "\n".join(lines + ["", note, "", "Net savings = fee savings − change in repair cost − added triage."])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current")
    parser.add_argument("candidate")
    parser.add_argument("--fix", required=True, help="cost of each failed task in either run")
    parser.add_argument("--extra", default="0", help="additional cost per pass-to-fail transition")
    parser.add_argument("--guard", action="store_true",
                        help="exit 1 on a critical candidate failure or nonpositive net savings")
    args = parser.parse_args(argv)
    side = 'assumptions'
    try:
        fix, extra = amount(args.fix, 1_000_000), amount(args.extra, 1_000_000)
        side = 'current'
        left = read(args.current)
        side = 'candidate'
        right = read(args.candidate)
        side = 'comparison'
        data = compare(left, right, fix, extra)
    except (OSError, UnicodeError, csv.Error):
        parser.error(f"{side}: cannot read UTF-8 CSV")
    except ValueError as exc:
        parser.error(f"{side}: {exc}")
    print(render(data))
    return int(args.guard and (data['Critical candidate failures'] or data['Net savings'] <= 0))


if __name__ == "__main__":
    sys.exit(main())
