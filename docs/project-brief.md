# Operational command validation

## Goal and scope

Two maintenance fixes protect local operational data: validate cleanup retention
before deletion, and require distinct source and target files for backups and
restores. Valid positive retention and distinct-file copies keep their behavior.

## Cleanup retention

Before the cleanup fix, `learningloop cleanup --days -1` computed a future cutoff and could
delete current messages and events; `--days 0` silently used the configured
default. Direct `Database.cleanup(0)` could delete current records as well.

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

## Backup and restore path validation

Before the path fix, backup creation and confirmed restore accepted the same
database as source and target. This could block on SQLite locks rather than
create a usable backup. Reject identical paths, normalized relative aliases and existing
hard links before opening SQLite connections. A different destination must
continue to round-trip data and pass the integrity check.

Regression checks replace SQLite connection opening with a failure sentinel
for invalid paths so the old implementation fails without hanging. The input
file's bytes must remain unchanged, and existing distinct-file round trips
must still pass. No user database is backed up or restored.

## Backup verification results

On 2026-12-05 the initial path regressions reproduced six failures and two
passing missing-source cases before the fix. After the change, all 10 backup
tests passed, including the existing distinct-file round trip and confirmation
requirement. The complete offline suite passed: 77 tests in 24.30 seconds.
Ruff and diff checks passed; one inherited Starlette/httpx warning remains.
