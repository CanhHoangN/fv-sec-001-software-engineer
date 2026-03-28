#!/usr/bin/env python3
"""
Ad Performance Aggregator — FV-SEC001
CLI entry point.

Usage:
    python aggregator.py --input input/ad_data.csv --output results/
"""
import argparse
import os
import sys
import time
import tracemalloc

from src import processor, writer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate ad campaign performance data from a CSV file."
    )
    parser.add_argument("--input",  required=True, help="Path to input CSV file")
    parser.add_argument("--output", required=True, help="Directory for output CSV files")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: '{args.input}'", file=sys.stderr)
        sys.exit(1)

    tracemalloc.start()
    start = time.time()

    try:
        print(f"Processing: {args.input}")
        top_ctr_df, top_cpa_df = processor.run(args.input)

        writer.write_csv(top_ctr_df, args.output, "top10_ctr.csv")
        writer.write_csv(top_cpa_df, args.output, "top10_cpa.csv")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        tracemalloc.stop()
        sys.exit(1)

    elapsed = time.time() - start
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"Done in {elapsed:.2f}s | Peak memory: {peak_bytes / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
