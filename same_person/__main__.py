"""Command line: python -m same_person demo, or python -m same_person file.csv, or python -m same_person page"""

import argparse
import csv
import sys
import time
from pathlib import Path

from .demo import make
from .match import FIELDS, Record, resolve
from .page import write
from .score import exact_match_baseline, pairwise


def demo():
    records, owner = make()
    began = time.perf_counter()
    result = resolve(records)
    seconds = time.perf_counter() - began
    n = len(records)
    print(f"{n:,} made-up records, {len(set(owner)):,} real people")
    print(f"Compared {len(result.scores):,} pairs instead of {n * (n - 1) // 2:,}, in {seconds:.1f}s\n")
    print(f"{'':<24}{'precision':>10}{'recall':>9}{'F1':>7}")
    for name, people in (("Exact name + birthday", exact_match_baseline(records)), ("This matcher", result.people)):
        s = pairwise(people, owner)
        print(f"{name:<24}{s['precision']:>10.1%}{s['recall']:>9.1%}{s['f1']:>7.2f}")
    print("\nWhat one field is worth, in powers of two (learned without labels)")
    print(f"{'':<8}{'same':>8}{'close':>8}{'different':>11}")
    for i, field in enumerate(FIELDS):
        points = [result.matcher.evidence([v if k == i else None for k in range(len(FIELDS))])[field] for v in (2, 1, 0)]
        print(f"{field:<8}{points[0]:>+8.1f}{points[1]:>+8.1f}{points[2]:>+11.1f}")


def run(path: str, threshold: float):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    missing = {"id", *FIELDS} - set(rows[0] if rows else {"id", *FIELDS})
    if missing:
        sys.exit(f"The file needs these columns: {', '.join(sorted(missing))}")
    records = [Record(r["id"], *(r[f].strip() for f in FIELDS)) for r in rows]
    result = resolve(records, threshold)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["person", "id", *FIELDS])
    for n, group in enumerate(sorted(result.people, key=lambda g: (-len(g), g[0])), 1):
        for i in group:
            out.writerow([n, records[i].id, *(getattr(records[i], f) for f in FIELDS)])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="same_person", description=__doc__)
    parser.add_argument("source", help='"demo", "page", or a CSV with columns id, first, last, birth, phone, email, city')
    parser.add_argument("--threshold", type=float, default=0.9, help="how sure to be before joining two records")
    parser.add_argument("--html", type=Path, default=Path("docs/index.html"), help="with page: where to write it")
    args = parser.parse_args(argv)
    if args.source == "demo":
        demo()
    elif args.source == "page":
        write(args.html)
        print(f"Page saved to {args.html}")
    else:
        run(args.source, args.threshold)


if __name__ == "__main__":
    main()
