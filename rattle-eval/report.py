#!/usr/bin/env python3
"""Aggregate classify.rb output into per-class metrics.

Usage: report.py RESULTS.tsv [--split dev|heldout] [--by-source]
"""
import argparse
import collections
import sys

EXPECTED = {
    "rattle": "Rattle",
    "rust": "nil",
    "react": "nil",
    "minirt": "nil",
    "shell": "Shell",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results")
    parser.add_argument("--split")
    parser.add_argument("--by-source", action="store_true")
    args = parser.parse_args()

    rows = []
    with open(args.results) as handle:
        next(handle)
        for line in handle:
            rid, cls, split, actual, source = line.rstrip("\n").split("\t")
            if args.split and split != args.split:
                continue
            rows.append((cls, split, actual, source))

    grouped = collections.defaultdict(collections.Counter)
    for cls, split, actual, source in rows:
        key = (cls, split, source) if args.by_source else (cls, split)
        grouped[key][actual] += 1

    print(f"{'class':8s} {'split':8s} {'source':18s} {'n':>5s} {'expected':>8s} {'hit':>5s} {'recall':>7s} {'other':>6s}")
    for key in sorted(grouped):
        cls, split = key[0], key[1]
        source = key[2] if args.by_source else "-"
        counter = grouped[key]
        total = sum(counter.values())
        expected = EXPECTED.get(cls)
        if expected is None:
            print(f"{cls:8s} {split:8s} {source:18s} {total:5d} {'n/a':>8s} {'-':>5s} {'-':>7s} {str(dict(counter)):>6s}")
            continue
        hit = counter.get(expected, 0)
        print(f"{cls:8s} {split:8s} {source:18s} {total:5d} {expected:>8s} {hit:5d} {100.0*hit/total:6.2f}% {total-hit:6d}")

    if not args.by_source:
        for cls in ("rust", "react", "minirt"):
            fp = sum(c.get("Rattle", 0) for k, c in grouped.items() if k[0] == cls)
            n = sum(sum(c.values()) for k, c in grouped.items() if k[0] == cls)
            if n:
                print(f"{cls} false positives: {fp}/{n} ({100.0*fp/n:.2f}%)")
        extra = [(k, c) for k, c in grouped.items() if k[0] == "edge"]
        for k, c in extra:
            for actual, n in sorted(c.items()):
                print(f"edge {actual}: {n}")


if __name__ == "__main__":
    sys.exit(main())
