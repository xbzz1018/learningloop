# Operational command validation

## Goal and scope

Keep cleanup from deleting current history because of an invalid retention
interval. This change validates CLI input, configured retention and direct
database callers while preserving valid positive retention behavior.

## Cleanup retention

`learningloop cleanup --days -1` currently computes a future cutoff and can
delete current messages and events; `--days 0` silently uses the configured
default. Direct `Database.cleanup(0)` can delete current records as well.

Require a positive whole number in the CLI, configured default and database
cleanup boundary. Invalid CLI values must exit before opening a database.
Valid explicit values and the default 90-day retention keep their behavior.
Regression tests must retain both messages and events after rejected calls,
and demonstrate that a valid cutoff only removes expired records.

## Verification

Use Python 3.12, synthetic session records and temporary SQLite files. Never
load the local `.env`, access the real `data/` directory, call model providers,
execute actual cleanup on user records or restore a real database.

For each fix: reproduce with focused regressions, apply the smallest change,
run the relevant tests, complete the offline suite and Ruff, then publish and
wait for required GitHub checks before merging. Existing provider diagnostics
PR #7 keeps its separate live-provider acceptance status.

## Cleanup verification results

On 2026-12-05 the initial regression reproduced six failures and one passing
positive-cutoff case before the fix. After the fix and expanded invalid-input
coverage, all 69 offline tests passed, including 11 cleanup regressions. Ruff
and diff checks passed. One inherited Starlette/httpx warning remains.
