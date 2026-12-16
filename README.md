# Online Bookstore testing project

A test engineering project for a small Python application. The application calculates discounts, shipping fees and order totals, and manages stock and the order lifecycle. The tests are derived from the functional requirements in the project brief, not from the implementation.

## Project structure

| Path | Content |
|---|---|
| `bookstore/pricing.py` | Discount, shipping and order total functions |
| `bookstore/orders.py` | Inventory and order lifecycle |
| `tests/test_starter.py` | The 2 supplied starter tests (unchanged) |
| `tests/test_pricing.py` | 38 pricing test cases |
| `tests/test_orders.py` | 22 inventory and order lifecycle test cases |
| `mutation/run_mutants.py` | Controlled mutation experiment (12 mutants) |
| `flaky_demo/` | Order-dependent test demonstration, not part of the final suite |
| `.github/workflows/tests.yml` | GitHub Actions workflow |

## Setup

Python 3.12 is required. Run all commands from this directory.

Windows (PowerShell):

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

If PowerShell blocks the activation script, skip that line and use `.\.venv\Scripts\python.exe` instead of `python` in every command.

Linux or macOS:

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## Run the final tests

    python -m pytest -v

Expected result: 62 passed.

## Measure coverage

    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

Expected result: 50/50 statements and 26/26 branches covered. The command also writes `coverage.xml`.

## Run the mutation experiment

    python mutation/run_mutants.py

The script applies one mutant at a time, runs the starter suite and the expanded suite, and restores the original file after every run. It uses `git diff` to check that the source files are unchanged, so run it inside a Git clone of the repository.

Expected result: the starter suite kills 1 of 12 mutants and the expanded suite kills 12 of 12.

## Run the flaky test demonstration

    python flaky_demo/run_demo.py

The script runs two tests 10 times with a shared store and 10 times with a separate store for each test. Failures in the first part are intentional.

Expected result: 10 of 10 runs have a failure before the repair, and 0 of 10 after the repair.

## Reproduce the original defects

The original code is preserved in commit `ad651f5`. Commit `d1c99f3` adds the new tests to the original code, before any defect was fixed:

    git switch --detach d1c99f3
    python -m pytest -v
    git switch main

Expected result: 4 failed, 58 passed. The three defects are corrected in separate commits:

| Defect | Fix commit |
|---|---|
| D1: 15% premium discount not applied at exactly 10,000 cents | `ee7793a` |
| D2: ordering exactly the available stock is rejected | `061adba` |
| D3: a shipped order can be cancelled | `815a8c0` |

## Continuous integration

GitHub Actions runs the full test suite with coverage on every push and pull request, using Python 3.12 on `ubuntu-latest`. The coverage report is uploaded as an artifact.
