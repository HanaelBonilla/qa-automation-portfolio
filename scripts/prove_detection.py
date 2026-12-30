"""Plant known bugs, one per run, and check that the expected tests fail.

Each run uses its own temporary copy, so the working tree is never modified.
"""

import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Set

ROOT = Path(__file__).resolve().parent.parent
PARALLEL_RUNS = 3


@dataclass(frozen=True)
class Bug:
    description: str
    file: str
    original: str
    broken: str
    expected_failures: Set[str]


BUGS = [
    Bug(
        "Discount is not applied at exactly 100.00",
        "demo_app/pricing.py",
        "subtotal_cents >= DISCOUNT_THRESHOLD_CENTS",
        "subtotal_cents > DISCOUNT_THRESHOLD_CENTS",
        {
            "test_order_totals[exactly-at-threshold]",
            "test_data_check_finds_no_violations[order_pricing]",
        },
    ),
    Bug(
        "Half cents are truncated instead of rounded up",
        "demo_app/pricing.py",
        "(amount_cents * percent + 50) // 100",
        "(amount_cents * percent) // 100",
        {
            "test_order_totals[half-cent-of-tax-rounds-up]",
            "test_data_check_finds_no_violations[order_pricing]",
        },
    ),
    Bug(
        "Sales report ignores refunds in the net amount",
        "demo_app/service.py",
        "gross, refunds, gross - refunds",
        "gross, refunds, gross",
        {
            "test_data_check_finds_no_violations[daily_sales_vs_payments]",
            "test_report_shows_sales_net_of_refunds[chromium]",
        },
    ),
    Bug(
        "Refund limit ignores earlier refunds",
        "demo_app/service.py",
        "if amount_cents > remaining:",
        'if amount_cents > order["paid_cents"]:',
        {"test_refunds_cannot_exceed_what_is_left"},
    ),
    Bug(
        "Order page shows the subtotal as the total",
        "demo_app/static/order.js",
        "show(field, money(order[`${field}_cents`]));",
        'show(field, money(order[field === "total" ? "subtotal_cents" : `${field}_cents`]));',
        {"test_customer_creates_and_pays_an_order[chromium]"},
    ),
]


def failing_tests(directory: Path, bug: Optional[Bug] = None) -> Set[str]:
    """Copy the project, plant the bug if there is one, and return the tests that fail."""
    project = directory / "project"
    ignored = shutil.ignore_patterns(".venv", ".git", "reports", "test-results", "*.db")
    shutil.copytree(ROOT, project, ignore=ignored)
    if bug:
        target = project / bug.file
        source = target.read_text()
        if source.count(bug.original) != 1:
            raise RuntimeError(f"Update the bug definition: {bug.description}")
        target.write_text(source.replace(bug.original, bug.broken))

    results = project / "results.xml"
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-n", "2", "--tracing=off", f"--junitxml={results}"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    # 0 is "all passed" and 1 is "some tests failed"; anything else is a broken run.
    if run.returncode not in (0, 1):
        raise RuntimeError(run.stdout + run.stderr)
    return {
        case.get("name")
        for case in ET.parse(results).iter("testcase")
        if case.find("failure") is not None or case.find("error") is not None
    }


def main() -> int:
    missed = False
    with tempfile.TemporaryDirectory() as root, ThreadPoolExecutor(PARALLEL_RUNS) as pool:
        baseline, *runs = [
            pool.submit(failing_tests, Path(root) / str(number), bug)
            for number, bug in enumerate([None, *BUGS])
        ]
        if failures := baseline.result():
            print(f"The suite must pass without planted bugs. Failing: {sorted(failures)}")
            return 1
        print("Baseline: all tests pass\n")

        for bug, run in zip(BUGS, runs):
            failures = run.result()
            caught = bug.expected_failures <= failures
            missed = missed or not caught
            print(f"{'CAUGHT' if caught else 'MISSED'}: {bug.description}")
            for name in sorted(failures | bug.expected_failures):
                print(f"  {'failed' if name in failures else 'DID NOT FAIL'}: {name}")
    return int(missed)


if __name__ == "__main__":
    sys.exit(main())
