"""Controlled mutation experiment for the bookstore package.

Applies one single-change mutant at a time to the corrected code, runs the
starter suite and the expanded suite against it, records the outcome and the
killing tests, and restores the original file after every run.

Usage (from the repository root, with the virtual environment active):

    python mutation/run_mutants.py

The source files must be unchanged (git diff clean) and every test must pass
before the experiment starts. Mutants are never committed: each file is
restored byte for byte in a finally block, and the script verifies at the end
that the working tree is clean again.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT_SECONDS = 60

SUITES = {
    "starter": ["tests/test_starter.py"],
    "expanded": ["tests"],
}

# (id, file, line, original expression, mutated expression, operator)
MUTANTS = [
    ("M1", "bookstore/pricing.py", 2, "subtotal < 0", "subtotal <= 0", "Relational"),
    ("M2", "bookstore/pricing.py", 4, "subtotal >= 10000", "subtotal > 10000", "Relational"),
    ("M3", "bookstore/pricing.py", 4, "premium and subtotal", "premium or subtotal", "Boolean"),
    ("M4", "bookstore/pricing.py", 9, "return 5", "return 0", "Constant"),
    ("M5", "bookstore/pricing.py", 16, "subtotal >= 15000", "subtotal > 15000", "Relational"),
    ("M6", "bookstore/pricing.py", 19, "return 500", "return 1000", "Constant"),
    ("M7", "bookstore/pricing.py", 26, "// 100", "/ 100", "Arithmetic"),
    ("M8", "bookstore/pricing.py", 27, "subtotal - discount", "subtotal + discount", "Arithmetic"),
    ("M9", "bookstore/orders.py", 14, "quantity > self.stock[sku]", "quantity >= self.stock[sku]", "Relational"),
    ("M10", "bookstore/orders.py", 17, "self.stock[sku] -= quantity", "self.stock[sku] += quantity", "Arithmetic"),
    ("M11", "bookstore/orders.py", 24, "order['status'] != 'PLACED'", "order['status'] == 'PLACED'", "Relational"),
    ("M12", "bookstore/orders.py", 32, "+= order['quantity']", "-= order['quantity']", "Arithmetic"),
]


def clear_bytecode():
    """Remove cached bytecode so a mutant is never hidden by a stale .pyc."""
    shutil.rmtree(ROOT / "bookstore" / "__pycache__", ignore_errors=True)


def run_suite(paths):
    """Run pytest on the given paths; return (outcome, failing test ids)."""
    clear_bytecode()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=no", "-rfE",
           "-p", "no:cacheprovider", *paths]
    try:
        result = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True,
                                text=True, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return "timeout", []
    failing = [line.split(" ", 1)[1].split(" - ")[0]
               for line in result.stdout.splitlines()
               if line.startswith(("FAILED ", "ERROR "))]
    if result.returncode == 0:
        return "survived", []
    if result.returncode == 1:
        return "killed", failing
    # 2 = interrupted (e.g. collection or syntax error), others = usage errors
    return "invalid", failing


def apply_mutant(path, line_no, original, mutated):
    """Replace `original` with `mutated` on exactly one line; return old bytes."""
    old_bytes = path.read_bytes()
    lines = old_bytes.decode("utf-8").splitlines(keepends=True)
    target = lines[line_no - 1]
    if target.count(original) != 1:
        raise SystemExit(f"{path.name}:{line_no}: expected '{original}' once, "
                         f"found line: {target.strip()!r}")
    lines[line_no - 1] = target.replace(original, mutated)
    path.write_bytes("".join(lines).encode("utf-8"))
    return old_bytes


def git_source_is_clean():
    result = subprocess.run(["git", "diff", "--quiet", "--", "bookstore"],
                            cwd=ROOT)
    return result.returncode == 0


def main():
    if not git_source_is_clean():
        raise SystemExit("bookstore/ has uncommitted changes; "
                         "commit or restore them before the experiment.")

    for name, paths in SUITES.items():
        outcome, failing = run_suite(paths)
        if outcome != "survived":
            raise SystemExit(f"Baseline is not passing for the {name} suite: "
                             f"{outcome} {failing}")
    print("Baseline: corrected code, both suites pass.\n")

    rows = []
    for mid, file, line_no, original, mutated, operator in MUTANTS:
        path = ROOT / file
        old_bytes = apply_mutant(path, line_no, original, mutated)
        try:
            results = {name: run_suite(paths) for name, paths in SUITES.items()}
        finally:
            path.write_bytes(old_bytes)
            clear_bytecode()
        rows.append((mid, file, line_no, original, mutated, operator, results))
        print(f"{mid}: starter={results['starter'][0]}, "
              f"expanded={results['expanded'][0]}")

    if not git_source_is_clean():
        raise SystemExit("Source was not restored correctly; check git diff.")

    print("\n| ID | File:line | Original | Mutant | Operator "
          "| Starter suite | Expanded suite | Killing tests (expanded) |")
    print("|---|---|---|---|---|---|---|---|")
    for mid, file, line_no, original, mutated, operator, results in rows:
        killers = ", ".join(f"`{t.split('::', 1)[1]}`"
                            for t in results["expanded"][1]) or "-"
        print(f"| {mid} | {file}:{line_no} | `{original}` | `{mutated}` "
              f"| {operator} | {results['starter'][0]} "
              f"| {results['expanded'][0]} | {killers} |")

    print("\nKilling tests (starter suite):")
    for mid, *_, results in rows:
        killers = ", ".join(results["starter"][1]) or "-"
        print(f"- {mid}: {killers}")

    print("\nMutation score = killed / (killed + survived) x 100 "
          "(invalid and timeout excluded, equivalent mutants are classified "
          "by hand and excluded after justification)")
    for name in SUITES:
        outcomes = [results[name][0] for *_, results in rows]
        killed = outcomes.count("killed")
        survived = outcomes.count("survived")
        other = len(outcomes) - killed - survived
        score = 100 * killed / (killed + survived) if killed + survived else 0
        print(f"- {name}: killed {killed}, survived {survived}, "
              f"invalid/timeout {other}, score {killed}/{killed + survived} "
              f"= {score:.1f}%")

    print("\nSource restored; git diff for bookstore/ is clean.")


if __name__ == "__main__":
    main()
