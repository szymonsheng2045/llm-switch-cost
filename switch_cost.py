"""Bound hidden regressions and calculate model-switch savings in USD."""
import argparse
import csv
from decimal import Decimal as D, InvalidOperation
import sys

# Published aggregates, not predictions. See verify_source.py for provenance.
N, HIGH, MEDIUM = 225, 198, 195
HIGH_USD, MEDIUM_USD = D("29.0829"), D("17.6930")


def pairings(n, old, new):
    """Yield every possible (regressed, recovered, both pass, both fail)."""
    if not (n > 0 and 0 <= old <= n and 0 <= new <= n):
        raise ValueError("Pass counts must be between zero and the task count")
    for loss in range(max(0, old - new), min(old, n - new) + 1):
        kept = old - loss
        yield loss, new - kept, kept, n - new - loss


def savings(old_usd, new_usd, loss, gain, fix, extra):
    """Apply one fix to every failure, plus incremental triage for new failures."""
    return old_usd - new_usd - (loss - gain) * fix - loss * extra


def amount(text):
    try:
        x = D(text)
        if x.is_finite() and 0 <= x <= D("1e12") and x.as_tuple().exponent >= -8:
            return x
    except InvalidOperation:
        pass
    raise argparse.ArgumentTypeError("Use a nonnegative USD amount up to 1e12 with at most 8 decimal places")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fix", type=amount, default=D("5"), help="USD per failed task in either run")
    p.add_argument("--extra", type=amount, default=D("0"), help="extra triage USD per newly failed task")
    p.add_argument("--csv", action="store_true", help="write the full sensitivity table to stdout")
    p.add_argument("--runs", nargs=5, metavar=("N", "OLD_PASS", "NEW_PASS", "OLD_USD", "NEW_USD"),
                   help="override the five archived totals, on identical tasks")
    args = p.parse_args()
    if args.runs:
        try:
            n, old, new = map(int, args.runs[:3])
            if not (1 <= n <= 1_000_000 and 0 <= old <= n and 0 <= new <= n):
                p.error("Expected 1 to 1000000 tasks and valid pass counts")
            a, b = map(amount, args.runs[3:])
        except (ValueError, argparse.ArgumentTypeError) as error:
            p.error(str(error))
    else:
        n, old, new, a, b = N, HIGH, MEDIUM, HIGH_USD, MEDIUM_USD
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["regressed", "recovered", "both_pass", "both_fail",
                         "fix_usd", "extra_per_regression_usd", "savings_usd"])
        for loss, gain, kept, missed in pairings(n, old, new):
            net = savings(a, b, loss, gain, args.fix, args.extra)
            writer.writerow([loss, gain, kept, missed, args.fix, args.extra, format(net, "f")])
        return
    low, high = max(0, old - new), min(old, n - new)
    print(f"Passed: {old}/{n} -> {new}/{n}")
    print(f"New failures: {low} to {high} | Recoveries: {low+new-old} to {high+new-old}")
    print(f"Run savings: USD {a-b:.4f}")
    base = a - b - (old - new) * args.fix
    print(f"Savings after fixes and triage: USD {base-high*args.extra:.4f} to {base-low*args.extra:.4f}")
    if old != new and args.extra == 0 and (a-b)/(old-new) >= 0:
        print(f"Break-even cost per fix: USD {(a-b)/(old-new):.6f}")
    print("Positive saves money. Negative costs more. Pairings are possibilities, not observations.")


if __name__ == "__main__":
    main()
