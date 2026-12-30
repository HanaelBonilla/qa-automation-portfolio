# QA automation portfolio

[![Tests](https://github.com/HanaelBonilla/qa-automation-portfolio/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/HanaelBonilla/qa-automation-portfolio/actions/workflows/tests.yml)

A test automation framework in Python, Pytest and Playwright that checks a small orders and
payments application at three layers: user interface, API and data. It aims to catch **wrong
numbers**, not only broken screens.

This is a personal demo project. The application under test lives in this repository, all data
is made up, and no third-party site is involved.

## Quick start

You need Python 3.9 or later and `make`, on macOS or Linux.

```bash
make setup
make test
```

`make setup` creates a virtual environment in `.venv` and downloads Playwright's Chromium.
On Linux, Chromium may also need system libraries:
`sudo .venv/bin/python -m playwright install-deps chromium`.

| Command | What it does |
| --- | --- |
| `make test` | Runs the whole suite in parallel and writes the HTML report |
| `make test ARGS="-m api"` | Runs one layer: `api`, `ui` or `data` |
| `make test ARGS="--headed" WORKERS=1` | Shows the browser while the tests run |
| `make lint` | Checks style, formatting and the GitHub Actions workflow |
| `make prove` | Plants known bugs in temporary copies and checks that the suite catches them |
| `make run` | Starts the demo app on <http://127.0.0.1:8000> (API docs at `/docs`) |
| `make perf` | Runs the optional k6 smoke test; needs [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/) and `make run` in another terminal |

## What is covered

| Layer | Examples |
| --- | --- |
| **API** (`tests/api`) | Discount and tax boundaries, rounding of half cents, stock under concurrent orders, idempotent payment retries, declined cards, refund limits, invalid input |
| **UI** (`tests/ui`) | Create and pay for an order, retry after a declined card, partial refund, out-of-stock and server errors, sales report |
| **Data** (`tests/data`) | SQL checks that recalculate line totals, order totals, stock and daily sales from the source rows |
| **Performance** (`perf`) | Light load with thresholds for errors, response time and correct totals |

## Architecture

```text
demo_app/      Application under test: FastAPI, SQLite and plain HTML/JavaScript
framework/     Reusable test code: server control, API client, page objects, SQL checks
data_checks/   One SQL file per data rule; it returns the rows that break the rule
tests/         Tests only, grouped by layer: api, ui, data
perf/          k6 smoke test
scripts/       Proof that the suite detects defects
```

```mermaid
flowchart LR
    ui[UI tests] --> pages[Page objects] --> app[Demo app]
    api[API tests] --> client[API client] --> app
    data[Data tests] --> checks[SQL checks] --> db[(SQLite)]
    app --> db
```

## Design decisions

**Business rules are tested through the API, and journeys through the UI.** API tests are faster
and point closer to the cause, so they cover the rule combinations. UI tests cover what only a
browser can show: that the pages work and display the right values.

**Expected amounts are worked out by hand.** Reusing the application's pricing code in the tests
would repeat its bugs. The SQL checks are a second, independent version of the same rules.

**Data checks return the offending rows.** An empty result means the check passes; a failure
shows exactly which rows are wrong. The same pattern works in a data warehouse.

**The checks are tested too.** Each SQL check has a planted error that it must detect, and
`make prove` breaks the application itself in several ways. For example, when the sales report
ignores refunds, every page still loads, but the data and report tests fail.

**Tests are isolated.** Each parallel worker starts its own application, on its own port and
database, and every test begins with freshly seeded data. Tests can run in any order.

**Flakiness is prevented, not hidden.** There are no fixed waits in the tests and no automatic
retries. UI tests use Playwright's waiting assertions, and tests that depend on dates set them
explicitly.

**Money is stored as integer cents.** This avoids floating-point errors, and rounding happens in
one place.

**Dependencies are pinned.** `requirements.txt` lists the direct ones and `constraints.txt` fixes
every version, so local and CI runs install the same packages.

## Reading the results

Open `reports/report.html` after a run for the result, duration and error of each test.

When a UI test fails, `test-results/` contains a screenshot and a Playwright trace. The trace
replays the test step by step, with page snapshots, network calls and console output:

```bash
.venv/bin/python -m playwright show-trace test-results/<test-folder>/trace.zip
```

## Continuous integration

The [workflow](.github/workflows/tests.yml) runs lint and tests on Python 3.9 and 3.13 for every
pull request and every push to `main`. It uploads the HTML report on every run, and the traces
and screenshots when a job fails. The k6 smoke test is a separate, optional job in manual runs.

## Limits

- UI tests run in Chromium only.
- SQLite keeps the setup simple, but it does not behave like a production database under heavy
  concurrent writes.
- The k6 script is a smoke test, not a capacity test.
- Payments are simulated with test tokens; there is no payment provider.
