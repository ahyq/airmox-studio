#!/usr/bin/env python3
"""Rough throughput calculator. It does not predict hardware performance."""
from __future__ import annotations

import argparse


def duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f} seconds"
    if seconds < 3600:
        return f"{seconds / 60:.1f} minutes"
    if seconds < 86400:
        return f"{seconds / 3600:.2f} hours"
    return f"{seconds / 86400:.2f} days"


def main() -> int:
    parser = argparse.ArgumentParser(description="Estimate elapsed time from measured byte-token throughput.")
    parser.add_argument("--tokens", type=int, default=1_000_000_000_000, help="Total byte-token budget")
    parser.add_argument("--tokens-per-second", type=float, nargs="+", default=[100, 1_000, 10_000], help="Measured throughput values")
    args = parser.parse_args()
    if args.tokens <= 0 or any(rate <= 0 for rate in args.tokens_per_second):
        parser.error("tokens and throughput values must be positive")
    print(f"Budget: {args.tokens:,} byte tokens")
    print("These are arithmetic estimates only; measure your own sustained throughput.")
    for rate in args.tokens_per_second:
        print(f"  {rate:,.0f} byte tokens/s -> {duration(args.tokens / rate)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
