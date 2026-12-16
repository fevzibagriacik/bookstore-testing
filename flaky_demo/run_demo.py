"""Run the flaky demo 10 times before and 10 times after the repair.

Usage (from the project root): python flaky_demo/run_demo.py

Every run is a new pytest process. The test order is shuffled with a fixed
seed, so the experiment is reproducible and both versions get the same orders.
"""
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ["test_buy_all_stock", "test_buy_one_book"]
RUNS = 10
SEED = 2026


def run_once(file_name, order):
    """Run the tests in the given order and return [(test, outcome), ...]."""
    node_ids = [f"flaky_demo/{file_name}::{test}" for test in order]
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", *node_ids],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    outcomes = re.findall(r"::(\w+) (PASSED|FAILED)", result.stdout)
    if [test for test, _ in outcomes] != order:
        raise RuntimeError("unexpected pytest output:\n" + result.stdout + result.stderr)
    return outcomes


def run_series(title, file_name, orders):
    print(f"{title} ({file_name})\n")
    print("| Run | First test | Second test |")
    print("|---|---|---|")
    failed_runs = 0
    failures = dict.fromkeys(TESTS, 0)
    for number, order in enumerate(orders, start=1):
        outcomes = run_once(file_name, order)
        cells = " | ".join(f"`{test}`: {outcome}" for test, outcome in outcomes)
        print(f"| {number} | {cells} |")
        for test, outcome in outcomes:
            failures[test] += outcome == "FAILED"
        failed_runs += any(outcome == "FAILED" for _, outcome in outcomes)
    print(f"\nRuns with a failure: {failed_runs}/{len(orders)}")
    for test in TESTS:
        print(f"{test}: passed {len(orders) - failures[test]}, failed {failures[test]}")
    print()


def main():
    rng = random.Random(SEED)
    orders = [rng.sample(TESTS, k=len(TESTS)) for _ in range(RUNS)]
    print(f"Seed: {SEED}\n")
    run_series("Before the repair: shared store", "flaky_before.py", orders)
    run_series("After the repair: one store per test", "flaky_after.py", orders)


if __name__ == "__main__":
    main()
